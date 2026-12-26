from ..analysis import feedback as fb
from ..analysis import planning
from ..analysis.evidence import EvidenceBook, num
from .base import AgentSpec, Context, Gathered
from .customer import add_themes
from .outputs import Claim, Decision, Recommendation, StrategyOutput


def key(item: str) -> str:
    return "item_" + "".join(c if c.isalnum() else "_" for c in item.lower())[:48]


def gather(ctx: Context) -> Gathered:
    cap = ctx.options.get("capacity_weeks")
    s, src = planning.score_roadmap(ctx.need("roadmap"), cap), ctx.source("roadmap")
    g = Gathered(EvidenceBook("strategy", ctx.origin), facts=s, charts={"roadmap": s["items"]})
    b = g.book
    for i in s["items"]:
        b.add(key(i["item"]), f"{i['item']}: RICE score", i["rice"], num(i["rice"], 1),
              f"Rank {i['rank']}. Reach {num(i['reach'])} x impact {i['impact']:g} x confidence {i['confidence']:.0%} / effort {i['effort']:g} weeks. "
              f"Theme: {i['theme'] or 'none'}. The inputs are your team's estimates", src)
    b.add("effort", "Effort for the whole roadmap", s["total_effort"], f"{s['total_effort']:g} weeks", "Sum of the effort column", src)
    if cap is not None:
        b.add("capacity", "Capacity for this plan", cap, f"{cap:g} weeks", "Entered for this run", "run settings")
        b.add("planned", "Effort that fits, taking the highest scores first", s["used"], f"{s['used']:g} weeks", "Items are skipped when they no longer fit", src)
    else:
        g.gaps.append("No capacity was entered, so the plan does not say what fits")
    if ctx.rows("feedback"):
        f = fb.analyse(ctx.rows("feedback"))
        add_themes(b, f, ctx.source("feedback"))
        g.facts["themes"] = f["themes"]
    else:
        g.gaps.append("No feedback file, so roadmap items were not checked against customer problems")
    g.data = [{"item": i["item"], "description": i["description"], "theme": i["theme"]} for i in s["items"]]
    return g


def compose(ctx: Context, g: Gathered) -> StrategyOutput:
    s = g.facts
    themes = {t["key"]: t for t in s.get("themes", []) if not (t["mentions"] >= 5 and t["top_customer_share"] > .5)}
    covered = {i["theme"] for i in s["items"]}
    decisions = []
    for n, i in enumerate(s["items"]):
        t = themes.get(i["theme"] or "")
        demand = t["negative_customers"] if t else 0
        ids = [f"strategy.{key(i['item'])}"] + ([f"strategy.theme_{i['theme']}"] if demand else [])
        if i["confidence"] <= .5 and i["impact"] >= 2:
            verdict, why = "investigate", "High expected impact but low confidence. Run a cheap test before committing the effort."
        elif i["fits"] is False:
            verdict, why = "later", "It does not fit the capacity left after higher-scoring items."
        elif i["rice"] < .1 * s["items"][0]["rice"]:
            verdict, why = "drop", "Its score is less than a tenth of the top item's."
        else:
            verdict = "do now" if n < 2 else "next"
            why = f"Ranked {i['rank']} by RICE."
        why += f" {num(demand)} customers raised this area negatively." if demand else " Feedback shows no matching customer problem." if themes else ""
        decisions.append(Decision(item=i["item"], verdict=verdict, reason=why, basis="inferred", evidence_ids=ids))
    unmet = [t for k, t in themes.items() if k not in covered and t["negative_customers"] >= 5]
    unmet_claims = [Claim(text=f"{t['name']}: {num(t['negative_customers'])} customers raised it negatively and no roadmap item covers it.", basis="measured",
                          evidence_ids=[f"strategy.theme_{t['key']}"]) for t in unmet[:3]]
    recs = [Recommendation(title=f"Add an item for {unmet[0]['name'].lower()}", why="It is the largest customer problem missing from the roadmap.", timing="now",
                           how_to_check="Size the fix this week and score it beside the other items.", basis="inferred", evidence_ids=[f"strategy.theme_{unmet[0]['key']}"])] if unmet else []
    now = [d.item for d in decisions if d.verdict == "do now"]
    summary = f"Do now: {', '.join(now) or 'nothing scores clearly enough'}."
    if unmet:
        summary += f" The roadmap has a hole: {unmet[0]['name'].lower()} affects {num(unmet[0]['negative_customers'])} customers and nothing covers it."
    return StrategyOutput(summary=summary, decisions=decisions, unmet_needs=unmet_claims, recommendations=recs,
                          risks=["RICE scores are only as good as the reach, impact and confidence estimates behind them", "Items may depend on each other. The file does not say"],
                          assumptions=["Reach, impact, confidence and effort are your team's estimates and were not checked"],
                          data_gaps=["The company goal for the period, which could change the order"])


SPEC = AgentSpec(
    id="strategy", name="Product Strategy", description="Roadmap evaluation, prioritisation and strategic recommendations",
    needs="A roadmap file with reach, impact, confidence and effort. Feedback improves the advice.", example="Which roadmap items should we do next, and what is missing?",
    output=StrategyOutput, gather=gather, compose=compose,
    instructions="Evaluate the roadmap. Give every item one verdict. RICE scores are computed; you may disagree with the order, but say why and cite the reason. "
                 "Look for the important problem that no item addresses. Respect the capacity if one is given, and say what will not be done.")
