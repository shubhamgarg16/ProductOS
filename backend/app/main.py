import json
import logging
import re
from contextlib import asynccontextmanager
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select, text, update
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import actions, datasets, export, products, runner, sample, sync
from .agents import llm, plan
from .agents.base import AgentInputError, Context
from .agents.registry import AGENTS
from .config import get_settings
from .db import Action, Dataset, Run, RunStep, Workspace, now, session

log = logging.getLogger("productos")


def seed() -> None:
    """Create the demo workspace once."""
    with session() as s:
        s.execute(text("select pg_advisory_xact_lock(7261)"))
        if s.scalar(select(Workspace.id).where(Workspace.origin == "demo").limit(1)):
            return
        ws = Workspace(name="Groing (demo)", origin="demo", description="Invented data for a fictional copy of an AI coach for video creators. No real users, customers or results.")
        s.add(ws)
        s.flush()
        for kind, content in sample.build().items():
            headers, _ = datasets.read(content)
            products.add_dataset(s, ws.id, f"demo_{kind}.csv", content, kind, datasets.map_columns(headers, kind))


@asynccontextmanager
async def lifespan(_):
    runner.mark_interrupted()
    seed()
    for slug, problems in products.load_all().items():
        for p in problems:
            log.warning("Product %s: %s", slug, p)
    yield


app = FastAPI(title="ProductOS", version="0.1.0", lifespan=lifespan)
HOSTS = [h.strip() for h in get_settings().allowed_hosts.split(",")]
app.add_middleware(TrustedHostMiddleware, allowed_hosts=HOSTS)


@app.middleware("http")
async def same_site_only(request: Request, call_next):
    """The app has no login, so other websites open in the same browser must not be able to use it."""
    origin = request.headers.get("origin")
    if request.method not in ("GET", "HEAD") and origin and urlsplit(origin).hostname not in HOSTS:
        return JSONResponse({"detail": "Requests from other sites are not allowed"}, 403)
    return await call_next(request)


@app.exception_handler(datasets.DatasetError)
async def bad_dataset(_, e):
    return JSONResponse({"detail": str(e)}, 422)


def found(s, model, id_: str):
    row = s.get(model, id_)
    if row is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return row


# Status and agents

@app.get("/api/health")
def health():
    with session() as s:
        s.execute(text("select 1"))
    return {"ok": True}


@app.get("/api/status")
def status():
    c = get_settings()
    return {"mode": c.mode, "on_plan": c.on_plan, "claude_code_found": plan.binary() is not None if c.on_plan else None,
            "model": c.model_name if c.mode == "live" else None, "anthropic_key_set": bool(c.anthropic_api_key),
            "github_token_set": bool(c.github_token), "spent_today_usd": round(llm.spent_today(), 4), "daily_limit_usd": c.daily_cost_limit_usd,
            "max_upload_mb": c.max_upload_mb}


@app.get("/api/agents")
def agents():
    return [{"id": a.id, "name": a.name, "description": a.description, "needs": a.needs, "example": a.example} for a in AGENTS.values()]


# Workspaces

def ws_json(w: Workspace) -> dict:
    return {"id": w.id, "slug": w.slug, "name": w.name, "origin": w.origin, "description": w.description, "created_at": w.created_at}


class NewWorkspace(BaseModel):
    name: str = Field(min_length=1, max_length=120)

    @field_validator("name")
    @classmethod
    def strip(cls, v):
        if not v.strip():
            raise ValueError("Enter a name")
        return v.strip()


@app.get("/api/workspaces")
def list_workspaces():
    with session() as s:
        return [ws_json(w) for w in s.scalars(select(Workspace).order_by(Workspace.created_at))]


@app.post("/api/workspaces", status_code=201)
def create_workspace(body: NewWorkspace):
    slug = products.create(body.name)
    products.load(slug)
    with session() as s:
        return ws_json(s.scalar(select(Workspace).where(Workspace.slug == slug)))


@app.delete("/api/workspaces/{wid}", status_code=204)
def delete_workspace(wid: str):
    with session() as s:
        w = found(s, Workspace, wid)
        if w.origin == "demo":
            raise HTTPException(409, "The demo product cannot be deleted")
        if w.slug:
            products.archive(w.slug)
        s.delete(w)


def product_slug(wid: str) -> str:
    with session() as s:
        slug = found(s, Workspace, wid).slug
    if not slug:
        raise HTTPException(409, "The demo product has no folder")
    return slug


@app.get("/api/workspaces/{wid}/product")
def product(wid: str):
    """The product's folder: its context file and how its data is refreshed."""
    slug = product_slug(wid)
    md = products.context(slug)
    return {"folder": f"products/{slug}", "context": md, "findings": len(products.findings(md)), "sync": sync.status(slug)}


class NewContext(BaseModel):
    context: str = Field(max_length=products.MAX_CONTEXT)


@app.put("/api/workspaces/{wid}/product")
def save_product(wid: str, body: NewContext):
    slug = product_slug(wid)
    products.save_context(slug, body.context)
    return {"problems": products.load(slug)}


@app.post("/api/workspaces/{wid}/reload")
def reload_product(wid: str):
    """Read the folder again after files were changed by hand."""
    return {"problems": products.load(product_slug(wid))}


@app.post("/api/workspaces/{wid}/sync", status_code=202)
def sync_product(wid: str):
    slug = product_slug(wid)
    if not sync.status(slug)["available"]:
        raise HTTPException(409, "This product has no update queries, or the Metabase connection is not set up. See products/README.md")
    if not sync.start(slug):
        raise HTTPException(409, "An update is already running")
    return {"started": True}


@app.get("/api/workspaces/{wid}/overview")
def overview(wid: str):
    """Metrics for the dashboard, computed from the files on each request. No agent runs here."""
    with session() as s:
        w = found(s, Workspace, wid)
        out = {"workspace": ws_json(w), "metrics": [], "charts": {}, "gaps": [], "themes": [], "roadmap": []}
        ctx = Context("overview", wid, w.origin, "demo", "")
    for agent, key in (("analytics", None), ("customer", "themes"), ("strategy", "roadmap")):
        try:
            g = AGENTS[agent].gather(ctx)
        except AgentInputError:
            continue
        if key:
            out[key] = g.charts[key]
        else:
            out |= {"metrics": [e.model_dump(mode="json") for e in g.book.items.values()], "charts": g.charts, "gaps": g.gaps}
    return out


# Datasets

def ds_json(d: Dataset) -> dict:
    return {"id": d.id, "kind": d.kind, "filename": d.filename, "mapping": d.mapping, "profile": d.profile, "active": d.active, "created_at": d.created_at}


async def read_upload(file: UploadFile) -> str:
    limit = get_settings().max_upload_mb * 1024 * 1024
    raw = await file.read(limit + 1)
    if len(raw) > limit:
        raise HTTPException(413, f"The file is larger than {get_settings().max_upload_mb} MB")
    return datasets.decode(raw)


@app.get("/api/dataset-kinds")
def dataset_kinds():
    return [{"kind": k, "fields": [{"name": f, "required": f in datasets.REQUIRED[k]} for f in datasets.ALIASES[k]]} for k in datasets.KINDS]


@app.post("/api/datasets/inspect")
async def inspect(file: UploadFile = File()):
    """Read a CSV without saving it, and suggest its type and columns."""
    content = await read_upload(file)
    headers, rows = datasets.read(content)
    return {"filename": file.filename, "headers": headers, "row_count": len(rows), "kind": datasets.detect_kind(headers),
            "mappings": {k: datasets.map_columns(headers, k) for k in datasets.KINDS}, "sample": [{h: r.get(h) for h in headers} for r in rows[:5]]}


@app.get("/api/workspaces/{wid}/datasets")
def list_datasets(wid: str):
    with session() as s:
        found(s, Workspace, wid)
        return [ds_json(d) for d in s.scalars(select(Dataset).where(Dataset.workspace_id == wid).order_by(Dataset.active.desc(), Dataset.created_at.desc()))]


@app.post("/api/workspaces/{wid}/datasets", status_code=201)
async def upload(wid: str, file: UploadFile = File(), kind: str = Form(), mapping: str = Form()):
    content = await read_upload(file)
    try:
        cols = json.loads(mapping)
        assert isinstance(cols, dict) and all(isinstance(v, str) for v in cols.values())
    except (ValueError, AssertionError):
        raise HTTPException(422, "The column choices are not valid") from None
    with session() as s:
        w = found(s, Workspace, wid)
        if w.origin == "demo":
            raise HTTPException(409, "The demo product holds invented data only. Add a product for your own files.")
        fields = datasets.ALIASES.get(kind, {})
        d = products.add_dataset(s, wid, (file.filename or "upload.csv")[:255], content, kind, {k: v for k, v in cols.items() if k in fields and v})
        if w.slug:
            products.save_file(w.slug, kind, content, d.mapping)
        return ds_json(d)


@app.get("/api/datasets/{did}/download")
def download_dataset(did: str):
    with session() as s:
        d = found(s, Dataset, did)
        return attachment(d.content, d.filename, "text/csv")


@app.delete("/api/datasets/{did}", status_code=204)
def delete_dataset(did: str):
    with session() as s:
        d = found(s, Dataset, did)
        w = found(s, Workspace, d.workspace_id)
        if w.origin == "demo":
            raise HTTPException(409, "Demo files cannot be deleted")
        active, wid, kind = d.active, d.workspace_id, d.kind
        s.delete(d)
        s.flush()
        if active and (prev := s.scalars(select(Dataset).where(Dataset.workspace_id == wid, Dataset.kind == kind).order_by(Dataset.created_at.desc())).first()):
            prev.active = True
        if active and w.slug:
            products.save_file(w.slug, kind, prev.content, prev.mapping) if prev else products.remove_file(w.slug, kind)


# Runs

class Options(BaseModel):
    capacity_weeks: float | None = Field(None, gt=0, le=1000)
    web_research: bool = False


class NewRun(BaseModel):
    agent: Literal["copilot", "strategy", "analytics", "customer", "prd", "competitive"]
    question: str = Field(min_length=3, max_length=4000)
    options: Options = Options()
    conversation_id: str | None = Field(None, pattern=r"^[0-9a-f]{32}$")

    @field_validator("question")
    @classmethod
    def strip(cls, v):
        if len(v.strip()) < 3:
            raise ValueError("Enter a question")
        return v.strip()


def run_json(r: Run, full: bool = False) -> dict:
    keys = ["id", "workspace_id", "parent_id", "conversation_id", "agent", "status", "question", "options", "mode", "data_origin", "error", "model",
            "input_tokens", "output_tokens", "cost_usd", "created_at", "finished_at"]
    out = {k: getattr(r, k) for k in keys} | {"summary": (r.output or {}).get("summary")}
    return out | {k: getattr(r, k) for k in ("output", "evidence", "charts", "warnings")} if full else out


@app.post("/api/workspaces/{wid}/runs", status_code=202)
def create_run(wid: str, body: NewRun):
    with session() as s:
        found(s, Workspace, wid)
    return {"id": runner.start(wid, body.agent, body.question, body.options.model_dump(exclude_none=True), body.conversation_id)}


@app.get("/api/workspaces/{wid}/runs")
def list_runs(wid: str, agent: str | None = None, status: str | None = None, conversation_id: str | None = None, limit: int = 50, offset: int = 0):
    with session() as s:
        found(s, Workspace, wid)
        q = select(Run).where(Run.workspace_id == wid)
        for col, v in ((Run.agent, agent), (Run.status, status), (Run.conversation_id, conversation_id)):
            if v:
                q = q.where(col == v)
        if not agent:
            q = q.where(Run.parent_id.is_(None))
        total = s.scalar(select(func.count()).select_from(q.subquery()))
        rows = s.scalars(q.order_by(Run.created_at.desc()).limit(min(max(limit, 1), 100)).offset(max(offset, 0)))
        return {"total": total, "runs": [run_json(r) for r in rows]}


@app.get("/api/runs/{rid}")
def get_run(rid: str):
    with session() as s:
        r = found(s, Run, rid)
        kids = s.scalars(select(Run).where(Run.parent_id == rid).order_by(Run.created_at)).all()
        steps = s.scalars(select(RunStep).where(RunStep.run_id == rid).order_by(RunStep.id)).all()
        acts = s.scalars(select(Action).where(Action.run_id == rid).order_by(Action.created_at)).all()
        return run_json(r, True) | {
            "children": [run_json(k) for k in kids], "actions": [act_json(a) for a in acts],
            "steps": [{"node": x.node, "status": x.status, "detail": x.detail, "started_at": x.started_at, "finished_at": x.finished_at} for x in steps]}


def attachment(content: str, name: str, media: str) -> Response:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-.") or "export"
    return Response(content, media_type=f"{media}; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{safe}"', "X-Content-Type-Options": "nosniff"})


def finished(s, rid: str) -> Run:
    r = found(s, Run, rid)
    if r.status != "succeeded":
        raise HTTPException(409, "This run has no result to export")
    return r


@app.get("/api/runs/{rid}/export")
def export_run(rid: str, format: Literal["md", "json"] = "md"):
    with session() as s:
        r = finished(s, rid)
        name = f"{r.agent}-{r.created_at:%Y-%m-%d}-{r.id[:6]}"
        if format == "json":
            return attachment(json.dumps(run_json(r, True), default=str, ensure_ascii=False, indent=2), f"{name}.json", "application/json")
        return attachment(export.markdown(r), f"{name}.md", "text/markdown")


# External actions

def act_json(a: Action) -> dict:
    return {k: getattr(a, k) for k in ("id", "run_id", "kind", "payload", "status", "result", "created_at", "decided_at")}


class NewAction(BaseModel):
    kind: Literal["github_issue"]
    repo: str

    @field_validator("repo")
    @classmethod
    def check(cls, v):
        if not actions.REPO.fullmatch(v.strip()):
            raise ValueError("Write the repository as owner/name")
        return v.strip()


@app.post("/api/runs/{rid}/actions", status_code=201)
def propose_action(rid: str, body: NewAction):
    """Saves the exact text for review. Nothing is sent."""
    with session() as s:
        r = finished(s, rid)
        title = r.output.get("title") or r.question
        a = Action(run_id=rid, kind=body.kind, payload={"repo": body.repo, "title": " ".join(title.split())[:200], "body": export.markdown(r)[:60000]})
        s.add(a)
        s.flush()
        return act_json(a)


@app.get("/api/workspaces/{wid}/actions")
def list_actions(wid: str):
    with session() as s:
        found(s, Workspace, wid)
        return [act_json(a) for a in s.scalars(select(Action).join(Run, Run.id == Action.run_id).where(Run.workspace_id == wid).order_by(Action.created_at.desc()).limit(100))]


def decide(aid: str, status: str) -> dict:
    """Moves an action out of `pending` exactly once, so a double click cannot send twice."""
    with session() as s:
        found(s, Action, aid)
        done = s.execute(update(Action).where(Action.id == aid, Action.status == "pending").values(status=status, decided_at=now()))
        if not done.rowcount:
            raise HTTPException(409, "This action was already decided")
        a = s.get(Action, aid, populate_existing=True)
        return act_json(a)


@app.post("/api/actions/{aid}/reject")
def reject(aid: str):
    return decide(aid, "rejected")


@app.post("/api/actions/{aid}/approve")
def approve(aid: str):
    if not get_settings().github_token:
        raise HTTPException(409, "GITHUB_TOKEN is not set, so nothing was sent. Add it to .env, restart, then approve.")
    a = decide(aid, "executing")
    try:
        result, status = actions.HANDLERS[a["kind"]](a["payload"]), "done"
    except actions.ActionError as e:
        result, status = {"error": str(e)}, "failed"
    with session() as s:
        row = s.get(Action, aid)
        row.status, row.result = status, result
        s.flush()
        return act_json(row)
