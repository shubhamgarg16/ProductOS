"""Starts runs in the background. The API returns at once and the dashboard follows progress."""
import logging
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import update

from .agents import base, llm
from .agents.copilot import run_copilot
from .agents.registry import AGENTS
from .config import get_settings
from .datasets import DatasetError
from .db import Run, Workspace, now, session

log = logging.getLogger("productos")
pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="run")


def start(workspace_id: str, agent: str, question: str, options: dict, conversation_id: str | None = None) -> str:
    with session() as s:
        ws = s.get(Workspace, workspace_id)
        run = Run(workspace_id=workspace_id, agent=agent, question=question, options=options, conversation_id=conversation_id, mode=get_settings().mode, data_origin=ws.origin)
        s.add(run)
        s.flush()
        ctx = base.Context(run.id, ws.id, ws.origin, run.mode, question, {**options, "conversation_id": conversation_id})
    pool.submit(_execute, agent, ctx)
    return ctx.run_id


def _execute(agent: str, ctx: base.Context) -> None:
    try:
        if agent == "copilot":
            run_copilot(ctx)
        else:
            base.run_agent(AGENTS[agent], ctx)
    except (base.AgentInputError, llm.LLMError, DatasetError):
        pass  # already saved on the run, in words meant for the user
    except Exception:
        log.exception("Run %s failed", ctx.run_id)


def mark_interrupted() -> None:
    """Runs do not survive a restart, so say so instead of leaving them spinning."""
    with session() as s:
        s.execute(update(Run).where(Run.status.in_(("queued", "running"))).values(status="failed", error="The server restarted during this run. Run it again.", finished_at=now()))
