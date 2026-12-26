"""Runs Claude through the Claude Code app installed on this computer, signed in to your own Claude plan.

ProductOS starts the program and reads its answer. It never sees, stores or passes on the sign-in.
For personal use on your own computer only: do not route other people's requests through your plan.
"""
import json
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from anthropic import transform_schema
from pydantic import BaseModel, ValidationError
from sqlalchemy import update

from ..config import get_settings
from ..db import Run, session

_slots = threading.Semaphore(3)  # each call is a separate program
TIMEOUT = 300


def binary() -> str | None:
    if custom := get_settings().claude_bin:
        return custom if os.access(custom, os.X_OK) else None
    local = Path.home() / ".local/bin/claude"
    return shutil.which("claude") or (str(local) if os.access(local, os.X_OK) else None)


def clean_env() -> dict[str, str]:
    """Without API keys or another Claude session's settings, so only the plan sign-in can be used."""
    return {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE"))
            and k not in ("GITHUB_TOKEN", "DATABASE_URL")}


def structured[T: BaseModel](run_id: str, system: str, content: str, model: type[T]) -> T:
    from .llm import LLMError, LLMOutputError
    s = get_settings()
    exe = binary()
    if not exe:
        raise LLMError("Claude Code is not installed. Install it, run `claude` once to sign in, then try again.")
    cmd = [exe, "-p", "--output-format", "json", "--json-schema", json.dumps(transform_schema(model)), "--system-prompt", system,
           "--tools", "", "--safe-mode", "--strict-mcp-config", "--no-session-persistence", "--effort", s.anthropic_effort]
    if s.claude_plan_model:
        cmd += ["--model", s.claude_plan_model]
    # The question and data go through stdin, so they do not appear in the computer's process list.
    with _slots, tempfile.TemporaryDirectory() as empty:
        try:
            p = subprocess.run(cmd, input=content, capture_output=True, text=True, timeout=TIMEOUT, cwd=empty, env=clean_env())
        except subprocess.TimeoutExpired as e:
            raise LLMError("Claude Code did not answer within 5 minutes. Run it again.") from e
        except OSError as e:
            raise LLMError("Claude Code could not be started. Check the installation.") from e
    try:
        r = json.loads(p.stdout)
        assert isinstance(r, dict)
    except (ValueError, AssertionError) as e:
        raise LLMError(f"Claude Code stopped without an answer: {(p.stderr or p.stdout).strip()[:300] or 'no message'}") from e
    u = r.get("usage") or {}
    used = max(r.get("modelUsage") or {"claude": {}}, key=lambda m: (r.get("modelUsage") or {}).get(m, {}).get("outputTokens", 0))
    tokens = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    with session() as db:
        db.execute(update(Run).where(Run.id == run_id).values(model=f"{used} (Claude plan)", input_tokens=Run.input_tokens + tokens,
                                                              output_tokens=Run.output_tokens + (u.get("output_tokens") or 0)))
    if r.get("is_error") or p.returncode:
        text = str(r.get("result") or r.get("subtype") or "unknown error")[:300]
        if r.get("subtype") == "error_max_structured_output_retries":
            raise LLMOutputError("Claude's reply did not match the expected format")
        if any(w in text.lower() for w in ("login", "logged in", "authenticat", "oauth")):
            raise LLMError("Claude Code is not signed in. Run `claude` in a terminal, sign in with your Claude account, then try again.")
        raise LLMError(f"Claude Code reported: {text}")
    try:
        data = r.get("structured_output")
        return model.model_validate(data) if data is not None else model.model_validate_json(r.get("result") or "")
    except ValidationError as e:
        raise LLMOutputError("Claude's reply did not match the expected format") from e
