"""Claude mode against a local stand-in for the Messages API. The real SDK and real HTTP are used; the replies are canned."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from pydantic import SecretStr

from app.agents import llm
from app.config import get_settings


class Fake(BaseHTTPRequestHandler):
    calls, script = [], None

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        Fake.calls.append((dict(self.headers), body))
        status, reply = Fake.script(body)
        data = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def msg(content, stop="end_turn"):
    content = [{"type": "text", "text": content if isinstance(content, str) else json.dumps(content)}]
    return 200, {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "content": content, "stop_reason": stop, "stop_sequence": None,
                 "usage": {"input_tokens": 1000, "output_tokens": 100, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}


def analytics(ids, text="Usage is steady"):
    return {"summary": text, "assumptions": [], "data_gaps": [], "recommendations": [], "findings": [{"text": text, "basis": "measured", "evidence_ids": ids}]}


@pytest.fixture
def live(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    s = get_settings()
    for k, v in {"llm_mode": "live", "anthropic_api_key": SecretStr("sk-test"), "anthropic_base_url": f"http://127.0.0.1:{server.server_port}", "daily_cost_limit_usd": 100}.items():
        monkeypatch.setattr(s, k, v)
    monkeypatch.setattr(llm, "_client", None)
    Fake.calls = []
    yield Fake
    server.shutdown()
    llm._client = None


def test_request_shape_usage_and_key_handling(live, api, demo, ask):
    live.script = lambda b: msg(analytics(["analytics.mau"]))
    run = ask(demo, "analytics", "How is usage?")
    assert run["status"] == "succeeded", run["error"]
    assert run["output"]["summary"] == "Usage is steady" and run["model"] == "claude-opus-5-6"
    assert run["cost_usd"] == pytest.approx((1000 * 4 + 100 * 20) / 1e6)
    headers, body = live.calls[0]
    assert body["model"] == "claude-opus-5-6" and body["fallbacks"] == "default" and body["output_config"]["effort"] == "medium"
    assert body["output_config"]["format"]["type"] == "json_schema" and "temperature" not in body
    assert "server-side-fallback-2026-07-01" in headers["anthropic-beta"]
    assert "sk-test" not in json.dumps(run)


def test_unsupported_claims_are_sent_back_then_relabelled(live, demo, ask):
    live.script = lambda b: msg(analytics(["analytics.invented"], "Usage grew 73.4%"))
    run = ask(demo, "analytics", "How is usage?")
    assert len(live.calls) == 2 and "does not exist" in live.calls[1][1]["messages"][0]["content"]
    f = run["output"]["findings"][0]
    assert (f["basis"], f["evidence_ids"]) == ("assumption", []) and run["warnings"]


def test_broken_reply_is_retried_once(live, demo, ask):
    replies = iter([msg("{not json"), msg(analytics(["analytics.mau"]))])
    live.script = lambda b: next(replies)
    assert ask(demo, "analytics", "How is usage?")["status"] == "succeeded"
    live.script = lambda b: msg("{", "max_tokens")
    run = ask(demo, "analytics", "How is usage?")
    assert run["status"] == "failed" and "max_tokens" in run["error"] and run["output_tokens"] == 200


@pytest.mark.parametrize("status,words", [(401, "rejected the API key"), (404, "Model not found"), (400, "error (400)")])
def test_api_errors_are_explained(live, demo, ask, status, words):
    live.script = lambda b: (status, {"type": "error", "error": {"type": "x", "message": "nope"}})
    run = ask(demo, "analytics", "How is usage?")
    assert run["status"] == "failed" and words in run["error"]


def test_refusal_is_reported_and_not_retried(live, demo, ask):
    live.script = lambda b: msg("", "refusal")
    run = ask(demo, "analytics", "How is usage?")
    assert "declined" in run["error"] and len(live.calls) == 1


def test_spend_limit_stops_calls(live, demo, ask, monkeypatch):
    monkeypatch.setattr(get_settings(), "daily_cost_limit_usd", 0)
    run = ask(demo, "analytics", "How is usage?")
    assert "limit" in run["error"] and not live.calls


def test_live_copilot_routes_and_combines(live, demo, ask):
    def script(b):
        props = b["output_config"]["format"]["schema"]["properties"]
        if "agents" in props:
            return msg({"agents": ["analytics"], "reason": "Metrics question"})
        if "key_points" in props:
            return msg({"summary": "Combined", "assumptions": [], "data_gaps": [], "next_steps": [],
                        "key_points": [{"text": "Steady", "basis": "measured", "evidence_ids": ["analytics.mau"], "agent": "analytics"}]})
        return msg(analytics(["analytics.mau"]))
    live.script = script
    run = ask(demo, "copilot", "How are we doing?")
    assert run["output"]["summary"] == "Combined" and [c["agent"] for c in run["children"]] == ["analytics"]
    assert len(live.calls) == 3


def test_web_research_keeps_only_cited_sources(live, demo, ask):
    def script(b):
        if "tools" in b:
            code, r = msg("")
            r["content"] = [{"type": "text", "text": "Uncited claim"}, {"type": "text", "text": "Rival has X", "citations": [
                {"type": "web_search_result_location", "url": "https://rival.example/x", "title": "X", "cited_text": "We launched X", "encrypted_index": "a"}]}]
            return code, r
        assert "https://rival.example/x" in b["messages"][0]["content"] and "Uncited claim" not in b["messages"][0]["content"]
        return msg({"summary": "S", "assumptions": [], "data_gaps": [], "gaps": [], "advantages": [], "opportunities": []})
    live.script = script
    run = ask(demo, "competitive", "What did the rival launch?", web_research=True)
    assert run["status"] == "succeeded", run["error"]
    assert [e["source"] for e in run["evidence"] if e["origin"] == "web"] == ["https://rival.example/x"]


def test_missing_credentials(demo, ask, monkeypatch, tmp_path):
    monkeypatch.setattr(get_settings(), "llm_mode", "live")
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
    run = ask(demo, "analytics", "How is usage?")
    llm._client = None
    assert "No usable Anthropic credentials" in run["error"]
