"""Tests use their own database and can never call the real Claude API or GitHub."""
import os
import tempfile
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "GITHUB_TOKEN", "ANTHROPIC_BASE_URL"):
    os.environ.pop(k, None)
os.environ |= {"PRODUCTOS_TEST": "1", "LLM_MODE": "demo", "PRODUCTS_DIR": tempfile.mkdtemp(prefix="productos-")}


def _database() -> str:
    name = os.environ.get("TEST_DB_NAME", "productos_test")
    if url := os.environ.get("TEST_DATABASE_URL"):
        if not url.rsplit("/", 1)[1].split("?")[0].endswith("_test"):
            raise RuntimeError("TEST_DATABASE_URL must point at a database whose name ends in _test. Its contents are deleted")
        return url
    import pgserver
    data = ROOT / ".local" / "pg-test"
    data.parent.mkdir(exist_ok=True)
    server = pgserver.get_server(data, cleanup_mode="stop")
    if name not in server.psql("select datname from pg_database"):
        server.psql(f"create database {name}")
    return f"postgresql+psycopg://postgres:@/{name}?host={data}"


os.environ["DATABASE_URL"] = _database()

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def api():
    engine = db._factory().kw["bind"]
    with engine.begin() as c:
        c.exec_driver_sql("drop schema public cascade; create schema public")
    command.upgrade(Config(str(ROOT / "backend" / "alembic.ini")), "head")
    with TestClient(app) as client:
        yield client


@pytest.fixture(scope="session")
def demo(api):
    return next(w["id"] for w in api.get("/api/workspaces").json() if w["origin"] == "demo")


@pytest.fixture(scope="session")
def ask(api):
    def go(wid, agent, question, **options):
        r = api.post(f"/api/workspaces/{wid}/runs", json={"agent": agent, "question": question, "options": options})
        assert r.status_code == 202, r.text
        for _ in range(600):
            run = api.get(f"/api/runs/{r.json()['id']}").json()
            if run["status"] in ("succeeded", "failed"):
                return run
            time.sleep(.05)
        raise AssertionError("run did not finish")
    return go


@pytest.fixture
def workspace(api):
    wid = api.post("/api/workspaces", json={"name": "Test"}).json()["id"]
    yield wid
    api.delete(f"/api/workspaces/{wid}")


@pytest.fixture
def upload(api):
    def go(wid, text, name="data.csv", kind=None, mapping=None):
        import json
        data = text if isinstance(text, bytes) else text.encode()
        info = api.post("/api/datasets/inspect", files={"file": (name, data, "text/csv")}).json()
        kind = kind or info["kind"]
        return api.post(f"/api/workspaces/{wid}/datasets", files={"file": (name, data, "text/csv")},
                        data={"kind": kind, "mapping": json.dumps(mapping or info["mappings"][kind])})
    return go
