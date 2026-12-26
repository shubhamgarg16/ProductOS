"""Claude plan mode, against a stand-in for the Claude Code program."""
import json
import stat
import sys

import pytest

from app.config import get_settings

GOOD = {"summary": "Usage is steady", "assumptions": [], "data_gaps": [], "recommendations": [], "findings": [{"text": "Steady", "basis": "measured", "evidence_ids": ["analytics.mau"]}]}


@pytest.fixture
def claude(tmp_path, monkeypatch):
    exe, log = tmp_path / "claude", tmp_path / "log.json"

    def install(reply, code=0):
        exe.write_text(f"#!{sys.executable}\nimport json, os, sys\njson.dump({{'args': sys.argv[1:], 'stdin': sys.stdin.read(), 'env': list(os.environ), 'files': os.listdir('.')}}, open({str(log)!r}, 'w'))\n"
                       f"print({(reply if isinstance(reply, str) else json.dumps(reply))!r})\nsys.exit({code})\n")
        exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
        return log
    monkeypatch.setattr(get_settings(), "llm_mode", "plan")
    monkeypatch.setattr(get_settings(), "claude_bin", str(exe))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-should-not-leak")
    monkeypatch.setenv("CLAUDE_CODE_MESSAGING_TOKEN", "x")
    return install


def ok(data):
    return {"type": "result", "subtype": "success", "is_error": False, "result": "", "structured_output": data, "total_cost_usd": 0.5,
            "usage": {"input_tokens": 10, "output_tokens": 5}, "modelUsage": {"claude-opus-5-6": {"outputTokens": 5}}}


def test_runs_isolated_and_costs_nothing(claude, demo, ask):
    log = claude(ok(GOOD))
    run = ask(demo, "analytics", "How is usage?")
    assert run["status"] == "succeeded", run["error"]
    assert run["output"]["summary"] == "Usage is steady" and run["cost_usd"] is None and "Claude plan" in run["model"]
    seen = json.loads(log.read_text())
    assert not [k for k in seen["env"] if k.startswith(("ANTHROPIC", "CLAUDE"))] and seen["files"] == []
    a = seen["args"]
    assert a[a.index("--tools") + 1] == "" and "--safe-mode" in a and "--strict-mcp-config" in a
    assert "How is usage?" in seen["stdin"] and "How is usage?" not in " ".join(a)


@pytest.mark.parametrize("reply,code,words", [
    ({"is_error": True, "result": "Not logged in · Please run /login"}, 1, "not signed in"),
    ({"is_error": True, "result": "You've hit your session limit"}, 1, "session limit"),
    ("crashed", 1, "without an answer")])
def test_problems_are_explained(claude, demo, ask, reply, code, words):
    claude(reply, code)
    run = ask(demo, "analytics", "How is usage?")
    assert run["status"] == "failed" and words in run["error"]


def test_missing_program(api, claude, demo, ask):
    assert "not installed" in ask(demo, "analytics", "How is usage?")["error"]
    s = api.get("/api/status").json()
    assert s["on_plan"] and s["claude_code_found"] is False
