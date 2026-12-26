import json

import httpx
import pytest

from app import actions
from app.config import get_settings


def test_status_never_returns_keys(api, monkeypatch):
    from pydantic import SecretStr
    monkeypatch.setattr(get_settings(), "anthropic_api_key", SecretStr("sk-very-secret"))
    r = api.get("/api/status")
    assert r.json()["anthropic_key_set"] is True and "very-secret" not in r.text


def test_overview_numbers_come_from_the_files(api, demo):
    o = api.get(f"/api/workspaces/{demo}/overview").json()
    ids = {m["id"] for m in o["metrics"]}
    assert {"analytics.dau", "analytics.mau", "analytics.activation", "analytics.retention_w4", "analytics.revenue"} <= ids
    assert all(m["origin"] == "demo" for m in o["metrics"]) and o["themes"] and o["roadmap"]


def test_demo_workspace_is_protected(api, demo, upload):
    assert upload(demo, "user_id,event_date\na,2026-01-01\n").status_code == 409
    assert api.delete(f"/api/workspaces/{demo}").status_code == 409


def test_upload_then_analyse(api, workspace, upload, ask):
    rows = "\n".join(f"u{u},2026-01-{d:02d},create" for u in range(20) for d in range(1, 31) if (u + d) % 3 == 0)
    r = upload(workspace, "\ufeffuser_id;event_date;event_name\n".replace(";", ",") + rows + "\nbad,not-a-date,create\n")
    assert r.status_code == 201, r.text
    assert r.json()["profile"]["rejected"] == {"missing or unreadable date": 1}
    run = ask(workspace, "analytics", "How is usage?")
    assert run["status"] == "succeeded" and run["data_origin"] == "uploaded"
    assert next(e for e in run["evidence"] if e["id"] == "analytics.mau")["value"] == 20


def test_missing_data_fails_with_a_useful_message(workspace, ask):
    run = ask(workspace, "strategy", "Rank the roadmap")
    assert run["status"] == "failed" and "no roadmap file" in run["error"]


def test_new_file_replaces_old_and_delete_restores(api, workspace, upload):
    one = upload(workspace, "text\nfirst\n").json()
    two = upload(workspace, "text\nsecond\n").json()
    active = lambda: [d["id"] for d in api.get(f"/api/workspaces/{workspace}/datasets").json() if d["active"]]
    assert active() == [two["id"]]
    api.delete(f"/api/datasets/{two['id']}")
    assert active() == [one["id"]]


@pytest.mark.parametrize("body", [b"", b"user_id,event_date\n", b"\x00\x01\x02binary", b"a,a\n1,2\n"])
def test_bad_files_are_refused(api, body):
    assert api.post("/api/datasets/inspect", files={"file": ("x.csv", body, "text/csv")}).status_code == 422


def test_large_file_is_refused(api):
    assert api.post("/api/datasets/inspect", files={"file": ("x.csv", b"a" * (9 * 1024 * 1024), "text/csv")}).status_code == 413


def test_other_sites_are_refused(api, demo):
    r = api.post(f"/api/workspaces/{demo}/runs", json={"agent": "analytics", "question": "How is usage?"}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    assert api.get("/api/health", headers={"Host": "evil.example"}).status_code == 400


def test_copilot_runs_analysts_then_strategy_and_keeps_history(api, demo, ask):
    run = ask(demo, "copilot", "What should we build next?")
    assert run["status"] == "succeeded"
    kids = {c["agent"]: c for c in run["children"]}
    assert set(kids) == {"analytics", "customer", "competitive", "strategy"}
    assert all(kids["strategy"]["created_at"] >= kids[a]["finished_at"] for a in ("analytics", "customer", "competitive"))
    assert {p["agent"] for p in run["output"]["key_points"]} == set(kids)
    ids = {e["id"] for e in run["evidence"]}
    assert all(set(p["evidence_ids"]) <= ids for p in run["output"]["key_points"])
    about = [tuple(i.split(".")[1] for i in p["evidence_ids"] if ".quote_" not in i) for p in run["output"]["key_points"]]
    assert len(about) == len(set(about)), "the same point is made twice"
    assert any(r["id"] == run["id"] for r in api.get(f"/api/workspaces/{demo}/runs").json()["runs"])


def test_copilot_reports_a_specialist_that_could_not_run(workspace, upload, ask):
    upload(workspace, "customer,text\na,It keeps crashing\nb,Crashed again\n")
    run = ask(workspace, "copilot", "What do customers say, and how is retention?")
    assert run["status"] == "succeeded"
    assert any("Product Analytics could not answer" in g for g in run["output"]["data_gaps"])


def test_off_topic_question_runs_nobody(demo, ask):
    run = ask(demo, "copilot", "Tell me a joke")
    assert run["status"] == "succeeded" and not run["children"]


def test_exports(api, demo, ask):
    run = ask(demo, "prd", "PRD for autosave and retry when a generation fails")
    md = api.get(f"/api/runs/{run['id']}/export").text
    assert md.startswith("# Autosave and retry") and "Synthetic demo data" in md and "no AI model" in md and "| R1 | P0 |" in md
    md = api.get(f"/api/runs/{ask(demo, 'strategy', 'Rank the roadmap')['id']}/export").text
    assert md.index("## Decisions") < md.index("## Unmet needs") < md.index("## Risks")
    assert json.loads(api.get(f"/api/runs/{run['id']}/export?format=json").text)["output"]["requirements"]


def test_nothing_is_sent_before_approval_and_only_once_after(api, demo, ask, monkeypatch):
    from pydantic import SecretStr
    sent = []

    def fake(url, **kw):
        sent.append((url, kw["json"]))
        return httpx.Response(201, json={"html_url": "https://github.com/o/r/issues/1"})
    monkeypatch.setattr(actions.httpx, "post", fake)
    run = ask(demo, "prd", "Autosave for scripts")
    assert api.post(f"/api/runs/{run['id']}/actions", json={"kind": "github_issue", "repo": "../../user"}).status_code == 422
    a = api.post(f"/api/runs/{run['id']}/actions", json={"kind": "github_issue", "repo": "o/r"}).json()
    assert a["status"] == "pending" and not sent
    assert api.post(f"/api/actions/{a['id']}/approve").status_code == 409 and not sent  # no token
    monkeypatch.setattr(get_settings(), "github_token", SecretStr("t"))
    assert api.post(f"/api/actions/{a['id']}/approve").json()["status"] == "done"
    assert api.post(f"/api/actions/{a['id']}/approve").status_code == 409
    assert [s[1]["title"] for s in sent] == [a["payload"]["title"]]
    b = api.post(f"/api/runs/{run['id']}/actions", json={"kind": "github_issue", "repo": "o/r"}).json()
    assert api.post(f"/api/actions/{b['id']}/reject").json()["status"] == "rejected"
    assert api.post(f"/api/actions/{b['id']}/approve").status_code == 409 and len(sent) == 1
