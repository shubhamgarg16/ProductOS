"""Turns a finished run into Markdown."""
from .agents.outputs import CopilotOutput
from .agents.registry import AGENTS
from .db import Run

ORIGIN = {"demo": "Synthetic demo data. Not real results", "uploaded": "Data uploaded to this workspace"}


def _claim(c: dict, text: str) -> str:
    src = f" [{', '.join(c['evidence_ids'])}]" if c.get("evidence_ids") else ""
    return f"- {text} *({c['basis']})*{src}"


def _item(x) -> str:
    if isinstance(x, str):
        return f"- {x}"
    lead = next((x[k] for k in ("item", "theme", "title") if x.get(k)), None)
    body = next((x[k] for k in ("text", "reason", "problem", "why") if x.get(k)), "")
    tag = x.get("verdict") or x.get("severity") or x.get("timing")
    text = (f"**{lead}**" + (f" ({tag})" if tag else "") + f": {body}") if lead else body
    if x.get("how_to_check"):
        text += f" How to check: {x['how_to_check']}"
    return _claim(x, text) if "basis" in x else f"- {text}"


def _cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def _prd(o: dict) -> list[str]:
    L = ["## Problem", *map(_item, o["problem"]), "", "## Users", *map(_item, o["users"]), "", "## Goals", "| Measure | Now | Target | When | Basis |", "|---|---|---|---|---|"]
    L += [f"| {_cell(g['metric'])} | {_cell(g['baseline'])} | {_cell(g['target'])} | {_cell(g['timeframe'])} | {g['basis']} |" for g in o["goals"]]
    L += ["", "## Must not get worse", *map(_item, o["guardrails"]), "", "## Not included", *map(_item, o["non_goals"]), "", "## User stories", *map(_item, o["user_stories"]), "",
          "## Requirements", "| ID | Priority | Requirement | Done when |", "|---|---|---|---|"]
    L += [f"| {r['id']} | {r['priority']} | {_cell(r['requirement'])} | {_cell(r['acceptance'])} |" for r in o["requirements"]]
    L += ["", "## Edge cases", "| Situation | What happens |", "|---|---|"] + [f"| {_cell(e['situation'])} | {_cell(e['behaviour'])} |" for e in o["edge_cases"]]
    L += ["", "## Technical notes", *map(_item, o["technical_notes"]), "", "## Tracking", "| Event | Fires when | Properties |", "|---|---|---|"]
    L += [f"| `{_cell(e['name'])}` | {_cell(e['fires_when'])} | {_cell(', '.join(e['properties']))} |" for e in o["events"]]
    for title, k in (("Rollout", "rollout"), ("Risks", "risks"), ("Open questions", "open_questions")):
        L += ["", f"## {title}", *map(_item, o[k])]
    return L


def markdown(run: Run) -> str:
    o = run.output
    name = "Copilot answer" if run.agent == "copilot" else AGENTS[run.agent].name
    L = [f"# {o.get('title') or name}", "",
         f"> **Data:** {ORIGIN[run.data_origin]}.  ",
         f"> **Written by:** {'fixed rules in demo mode, no AI model' if run.mode == 'demo' else run.model or 'Claude'}, {run.created_at:%Y-%m-%d}.  ",
         f"> **Asked:** {' '.join(run.question.split())}", "", o["summary"], ""]
    if run.agent == "prd":
        L += _prd(o)
    else:
        model = CopilotOutput if run.agent == "copilot" else AGENTS[run.agent].output
        for k in model.model_fields:  # the database does not keep key order
            v = o.get(k)
            if k not in ("summary", "assumptions", "data_gaps") and v:
                L += [f"## {k.replace('_', ' ').capitalize()}", *map(_item, v), ""]
    for title, k in (("Assumptions", "assumptions"), ("What the data cannot answer", "data_gaps")):
        if o[k]:
            L += ["", f"## {title}", *map(_item, o[k])]
    text = "\n".join(L)
    cited = [e for e in run.evidence if e["id"] in text]
    if cited:
        text += "\n\n## Evidence\n| ID | Fact | Value | How | Source |\n|---|---|---|---|---|\n" + "\n".join(
            f"| {e['id']} | {_cell(e['label'])} | {_cell(e['display'])} | {_cell(e['method'])} | {_cell(e['source'])} |" for e in cited)
    if run.warnings:
        text += "\n\n## Checks\n" + "\n".join(f"- {w}" for w in run.warnings)
    return text.strip() + "\n"
