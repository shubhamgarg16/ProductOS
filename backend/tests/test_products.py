"""Product folders, context and refresh, against a stand-in for Metabase."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

import pytest

from app import products, sync
from app.agents import base
from app.analysis import metrics
from app.config import get_settings

EVENTS = "user_id,event_date,event_name\na,2026-01-01,create\nb,2026-01-02,create\n"


@pytest.fixture
def slug(api, workspace):
    return next(w["slug"] for w in api.get("/api/workspaces").json() if w["id"] == workspace)


def ctx(wid):
    return base.Context("x", wid, "uploaded", "live", "q")


def active(api, wid):
    return {d["kind"]: d for d in api.get(f"/api/workspaces/{wid}/datasets").json() if d["active"]}


def test_folder_is_the_source(api, workspace, slug):
    f = products.folder(slug)
    (f / "data" / "events.csv").write_text(EVENTS)
    (f / "data" / "notes.csv").write_text("a\n1\n")
    (f / "context.md").write_text("# Renamed\n\nAn app for tests.\n")
    r = api.post(f"/api/workspaces/{workspace}/reload").json()
    assert len(r["problems"]) == 1 and "notes.csv" in r["problems"][0]
    first = active(api, workspace)["events"]
    api.post(f"/api/workspaces/{workspace}/reload")
    assert active(api, workspace)["events"]["id"] == first["id"]  # unchanged files are not loaded twice
    w = next(w for w in api.get("/api/workspaces").json() if w["id"] == workspace)
    assert (w["name"], w["description"]) == ("Renamed", "An app for tests.")
    (f / "data" / "events.csv").write_text("nonsense\n1\n")
    assert "last good version" in " ".join(api.post(f"/api/workspaces/{workspace}/reload").json()["problems"])
    assert active(api, workspace)["events"]["id"] == first["id"]
    (f / "data" / "events.csv").unlink()
    api.post(f"/api/workspaces/{workspace}/reload")
    assert "events" not in active(api, workspace)


def test_upload_is_saved_in_the_folder(api, workspace, slug, upload):
    d = upload(workspace, "who,what\na,Too slow\n", kind="feedback", mapping={"text": "what", "user": "who"}).json()
    path = products.folder(slug) / "data" / "feedback.csv"
    assert "Too slow" in path.read_text()
    products.load(slug)
    assert active(api, workspace)["feedback"]["id"] == d["id"]
    api.delete(f"/api/datasets/{d['id']}")
    assert not path.exists() and not path.with_suffix(".columns.json").exists()


def test_products_do_not_share_context(api, workspace, demo):
    md = "# One\n\n- 2026-01-02: Activation was 41%\n- 2026-03-04: Activation was 44%\n- undated: ignored\n"
    assert api.put(f"/api/workspaces/{workspace}/product", json={"context": md}).json() == {"problems": []}
    found = ctx(workspace).add_findings()
    assert [e.display for e in found.values()] == ["Activation was 44%", "Activation was 41%"]
    assert "Not recomputed" in found["context.1"].method
    g = base.Gathered(base.EvidenceBook("a", "uploaded"))
    assert "Activation was 44%" in base.prompt(ctx(workspace), [], g, [])
    assert ctx(demo).product_context == "" and api.get(f"/api/workspaces/{demo}/product").status_code == 409


def test_no_join_dates_means_no_activation(workspace, upload, ask):
    upload(workspace, "user_id,event_date,event_name\n" + "".join(f"u{d % 5},2026-01-{d:02d},create\n" for d in range(1, 31)))
    run = ask(workspace, "analytics", "How is usage?")
    ids = {e["id"] for e in run["evidence"]}
    assert "analytics.dau" in ids and not [i for i in ids if "activation" in i or "retention" in i]
    assert any("cannot be measured" in g for g in run["output"]["data_gaps"])


def test_removing_a_product_keeps_its_files(api):
    w = api.post("/api/workspaces", json={"name": "../Odd name!"}).json()
    assert w["slug"] == "odd-name"
    api.delete(f"/api/workspaces/{w['id']}")
    assert not products.folder("odd-name").exists() and list((products.root() / ".removed").glob("odd-name-*/context.md"))
    with pytest.raises(ValueError):
        products.folder("../x")


def test_new_and_repeat_payments():
    from datetime import date
    row = lambda u, d, a, f: {"user": u, "date": date.fromisoformat(d), "amount": a, "first": f}
    r = metrics.revenue([row("a", "2026-01-01", 10, "1"), row("a", "2026-01-20", 30, "0"), row("b", "2026-01-05", 20, "1"),
                         row("b", "2026-01-05", 5, "0"), row("c", "2026-02-20", 40, "1"), row("old", "2026-03-01", 50, "0")])
    assert r["split"]["new"]["orders"] == 3 and r["split"]["repeat"]["orders"] == 3
    assert r["again"]["users"] == 2 and r["again"]["rate"] == .5  # c is too recent, and b's second payment was the same day


@pytest.fixture
def server(tmp_path, monkeypatch):
    seen, reply = [], {"code": 200, "body": EVENTS}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            q = json.loads(parse_qs(self.rfile.read(int(self.headers["content-length"])).decode())["query"][0])
            seen.append((q, self.headers["x-api-key"]))
            self.send_response(reply["code"])
            self.end_headers()
            self.wfile.write(reply["body"].encode())

        def log_message(self, *_):
            pass
    http = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    (tmp_path / "key").write_text("test-key\n")
    monkeypatch.setattr(get_settings(), "metabase_url", f"http://127.0.0.1:{http.server_port}")
    monkeypatch.setattr(get_settings(), "metabase_key_file", tmp_path / "key")
    monkeypatch.setattr(sync, "PAUSE", 0)
    yield seen, reply
    http.shutdown()


def test_refresh(api, workspace, slug, server):
    seen, reply = server
    folder = products.folder(slug) / "sync"
    folder.mkdir()
    for kind in ("events", "users"):
        (folder / f"{kind}.sql").write_text("-- database: 7\n-- days: 10\nSELECT * FROM t WHERE d >= '{since}'\n")
    assert api.post(f"/api/workspaces/{workspace}/sync").status_code == 202
    for _ in range(100):
        p = api.get(f"/api/workspaces/{workspace}/product").json()["sync"]
        if not p["running"]:
            break
        time.sleep(.05)
    assert p["results"]["events"]["ok"] and active(api, workspace)["events"]["profile"]["rows"] == 2
    assert seen[0][0]["database"] == 7 and "{since}" not in seen[0][0]["native"]["query"] and seen[0][1] == "test-key"
    # A refusal stops the update at once and keeps the last good file.
    seen.clear()
    reply |= {"code": 403, "body": "<html>blocked</html>"}
    assert "existing files were kept" in sync.run(slug)["events"]["message"]
    assert len(seen) == 1 and active(api, workspace)["events"]["profile"]["rows"] == 2
    reply |= {"code": 200, "body": "user_id,event_date,email\na,2026-01-01,x\n"}
    assert "personal columns" in sync.run(slug)["events"]["message"]
    reply |= {"body": '{"error": "no such table"}'}
    assert "no such table" in sync.run(slug)["events"]["message"]


@pytest.mark.parametrize("sql", ["SELECT 1", "-- database: 1\nDELETE FROM t", "-- database: 1\nSELECT 1; DROP TABLE t"])
def test_only_single_selects(sql):
    with pytest.raises(sync.SyncError):
        sync.prepare(sql)
