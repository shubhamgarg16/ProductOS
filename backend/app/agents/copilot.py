"""The Product Head Copilot, a LangGraph workflow over the specialists:

    route -> analysts (in parallel) -> builders (in parallel, using the analysts' findings) -> answer
"""
import json
import logging
import operator
import re
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from sqlalchemy import select

from ..config import get_settings
from ..db import Run, session
from . import base, grounding, llm
from .outputs import CopilotOutput, KeyPoint, Recommendation, Route
from .registry import AGENTS, ANALYSTS, BUILDERS

log = logging.getLogger("productos")

WORDS = {
    "prd": r"\bprd\b|\bspec\b|requirements|user stor(y|ies)|acceptance criteria",
    "analytics": r"\b(dau|mau|wau|metrics?|activation|retention|churn|revenue|arpu|adoption|usage|active users|funnel|cohorts?|growth|engagement|performance)\b",
    "customer": r"\b(customers?|feedback|sentiment|complain\w*|pain|reviews?|struggl\w*|users? (say|want|think|need)|nps)\b",
    "competitive": r"\b(competit\w*|rivals?|market|alternatives?|versus|vs|compared? (to|with))\b",
    "strategy": r"\b(roadmap|priorit\w*|strateg\w*|build next|do next|focus|invest|quarter|plan|trade-?offs?)\b",
}


def rule_route(q: str) -> Route:
    hit = {a for a, p in WORDS.items() if re.search(p, q, re.I)}
    if "strategy" in hit:
        hit |= {"analytics", "customer"}
        if re.search(r"build next|what should we|focus|strateg", q, re.I):
            hit.add("competitive")
    if "prd" in hit:
        hit.add("customer")
    if re.search(r"\bwhy\b.*(retention|activation|churn|usage)|(retention|activation|churn|usage).*\bwhy\b", q, re.I):
        hit |= {"analytics", "customer"}
    order = [a for a in (*ANALYSTS, *BUILDERS) if a in hit]
    return Route(agents=order, reason="Matched words in the question" if order else "No product topic was recognised")


class State(TypedDict, total=False):
    route: Route
    results: Annotated[dict, operator.or_]
    failures: Annotated[dict, operator.or_]
    output: CopilotOutput
    warnings: list[str]
    one: str
    upstream: dict


def history(ctx: base.Context) -> str:
    conv = ctx.options.get("conversation_id")
    if not conv:
        return ""
    with session() as s:
        past = s.scalars(select(Run).where(Run.conversation_id == conv, Run.workspace_id == ctx.workspace_id, Run.id != ctx.run_id, Run.status == "succeeded")
                         .order_by(Run.created_at.desc()).limit(3)).all()
    return "".join(f"Earlier question: {r.question}\nEarlier answer: {r.output['summary']}\n" for r in reversed(past))


def available(ctx: base.Context) -> str:
    have = [k for k in ("events", "users", "revenue", "feedback", "roadmap", "competitors") if ctx.rows(k)]
    return ", ".join(have) or "none"


def build(ctx: base.Context):
    past = history(ctx) if ctx.mode == "live" else ""

    def route(state: State) -> State:
        with base.step(ctx.run_id, "route") as st:
            if ctx.mode == "demo":
                r = rule_route(ctx.question)
            else:
                team = "\n".join(f"- {a.id}: {a.description}. Needs: {a.needs}" for a in AGENTS.values())
                r = llm.structured(ctx.run_id, "You route a product leader's question to specialists. Choose the fewest that can answer it well; several only when each adds something. "
                                   "strategy and prd receive the other specialists' findings. Choose none for a question that is not about product work.\n" + team,
                                   f"{past}Product background: {ctx.product_context[:3000] or 'none'}\n\nFiles for this product: {available(ctx)}\n\nQuestion: {ctx.question}", Route)
            r = Route(agents=list(dict.fromkeys(r.agents)), reason=r.reason)
            st.detail = (", ".join(AGENTS[a].name for a in r.agents) or "No specialist") + f". {r.reason}"
            return {"route": r, "results": {}, "failures": {}}

    def specialist(state: State) -> State:
        agent, spec = state["one"], AGENTS[state["one"]]
        with session() as s:
            child = Run(workspace_id=ctx.workspace_id, parent_id=ctx.run_id, agent=agent, question=ctx.question, mode=ctx.mode, data_origin=ctx.origin,
                        options={k: v for k, v in ctx.options.items() if k != "conversation_id"})
            s.add(child)
            s.flush()
            cid = child.id
        sub = base.Context(cid, ctx.workspace_id, ctx.origin, ctx.mode, ctx.question, ctx.options, state.get("upstream") or {})
        try:
            with base.step(ctx.run_id, agent) as st:
                r = base.run_agent(spec, sub)
                st.detail = r["output"]["summary"][:300]
            return {"results": {agent: r}}
        except (base.AgentInputError, llm.LLMError) as e:
            return {"failures": {agent: str(e)}}
        except Exception:
            log.exception("Agent %s failed in run %s", agent, cid)
            return {"failures": {agent: "Unexpected error"}}

    def fan(state: State, group):
        up = {k: v for k, v in state["results"].items() if k in ANALYSTS} if group is BUILDERS else {}
        return [Send("analyst" if group is ANALYSTS else "builder", {"one": a, "upstream": up}) for a in state["route"].agents if a in group]

    def answer(state: State) -> State:
        with base.step(ctx.run_id, "answer") as st:
            res, fail = state["results"], state["failures"]
            evidence = list({e.id: e for r in res.values() for e in r["evidence"]}.values())
            if ctx.mode == "live" and not res:
                evidence = list(ctx.add_findings().values())  # no data files, but earlier findings may still answer it
            gaps = [f"{AGENTS[a].name} could not answer: {m}" for a, m in fail.items()]
            if fail and not evidence:
                raise base.AgentInputError(" ".join(gaps))
            if not res and not fail:
                out = CopilotOutput(summary="I work on product questions: metrics, customers, competitors, roadmaps and requirements. Try asking about one of those.",
                                    key_points=[], next_steps=[], assumptions=[], data_gaps=[])
                st.detail = "No specialist was needed"
                return {"output": out, "warnings": []}
            if ctx.mode == "demo":
                out = compose(res)
                st.detail = f"Combined {len(res)} specialist(s) by fixed rules"
            else:
                content = (f"{past}<product_context>\n{ctx.product_context}\n</product_context>\n\nToday is {ctx.today}.\nQuestion: {ctx.question}\n\n<evidence>\n{json.dumps([e.model_dump(exclude={'value'}) for e in evidence], ensure_ascii=False, default=str)}\n</evidence>\n\n"
                           f"Specialist findings:\n{json.dumps({k: v['output'] for k, v in res.items()}, ensure_ascii=False)}\n\nCould not run: {json.dumps(fail)}")
                system = base.RULES + ("\n\nYou are the Product Head Copilot. Answer the question directly from the specialists' findings. Connect them: say where one explains or contradicts another. "
                                       "At most five key points, each naming the specialist it came from, and at most three next steps.")
                out = llm.structured(ctx.run_id, system, content, CopilotOutput)
                st.detail = f"Combined {len(res)} specialist(s) with {get_settings().model_name}"
            _, warnings = grounding.check(out, evidence, ctx.question)
            fixed = grounding.repair(out, evidence)
            if fixed:
                warnings.insert(0, f"{fixed} claim(s) lost an invalid citation; any left without support are marked as assumptions")
            out.data_gaps = list(dict.fromkeys(gaps + out.data_gaps))
            return {"output": out, "warnings": warnings}

    g = StateGraph(State)
    g.add_node("route", route)
    g.add_node("analyst", specialist)
    g.add_node("gate", lambda s: {})
    g.add_node("builder", specialist)
    g.add_node("answer", answer)
    g.add_edge(START, "route")
    g.add_conditional_edges("route", lambda s: fan(s, ANALYSTS) or "gate", ["analyst", "gate"])
    g.add_edge("analyst", "gate")
    g.add_conditional_edges("gate", lambda s: fan(s, BUILDERS) or "answer", ["builder", "answer"])
    g.add_edge("builder", "answer")
    g.add_edge("answer", END)
    return g.compile()


FIELDS = {"analytics": "findings", "customer": "pain_points", "competitive": "gaps", "strategy": "unmet_needs", "prd": "problem"}
NEXT = {"analytics": "recommendations", "customer": "opportunities", "competitive": "opportunities", "strategy": "recommendations"}


def compose(res: dict) -> CopilotOutput:
    """Demo answer: the specialists' own top points, strategy first, with nothing added."""
    points, steps, seen = [], [], set()
    facts = lambda c: {i.split(".", 1)[-1] for i in c["evidence_ids"] if ".quote_" not in i}
    order = [a for a in ("strategy", "prd", "analytics", "customer", "competitive") if a in res]
    for a in order:
        o = res[a]["output"]
        items = o[FIELDS[a]]
        # Lead with the points the specialist put in its own summary.
        items = sorted(items, key=lambda c: (c.get("text") or c.get("problem", ""))[:40] not in o["summary"])
        # A colleague may already have made the same point from the same data.
        items = [c for c in items if len(order) == 1 or not (c["evidence_ids"] and facts(c) <= seen)]
        for c in items[:2 if len(order) > 1 else 5]:
            seen |= facts(c)
            text = c.get("text") or f"{c['theme']}: {c['problem']}"
            points.append(KeyPoint(text=text, basis=c["basis"], evidence_ids=c["evidence_ids"], agent=a))
        steps += [Recommendation(**r) for r in o.get(NEXT.get(a, ""), [])[:1]]
    outputs = [res[a]["output"] for a in order]
    first = lambda o: re.split(r"(?<=\.)\s", o["summary"])[0]
    lead = [outputs[0]["summary"], *(first(o) for o in outputs[1:] if first(o) not in outputs[0]["summary"])]
    return CopilotOutput(summary=" ".join(lead), key_points=points, next_steps=steps[:4],
                         assumptions=list(dict.fromkeys(x for o in outputs for x in o["assumptions"])), data_gaps=list(dict.fromkeys(x for o in outputs for x in o["data_gaps"])))


def run_copilot(ctx: base.Context) -> None:
    with session() as s:
        s.get(Run, ctx.run_id).status = "running"
    try:
        end = build(ctx).invoke({"results": {}, "failures": {}})
    except (base.AgentInputError, llm.LLMError) as e:
        base.finish(ctx.run_id, status="failed", error=str(e))
        return
    except Exception:
        base.finish(ctx.run_id, status="failed", error="Unexpected error. The server log has the details.")
        raise
    warnings = list(end["warnings"])
    if ctx.mode == "demo":
        warnings.insert(0, "Demo mode: keywords chose the specialists and fixed rules combined their results. No AI model was called, and earlier messages are not used.")
    evidence = {e.id: e for r in end["results"].values() for e in r["evidence"]}
    base.finish(ctx.run_id, status="succeeded", output=end["output"].model_dump(), evidence=[e.model_dump(mode="json") for e in evidence.values()], warnings=warnings,
                charts={"route": end["route"].model_dump()})
