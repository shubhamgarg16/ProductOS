import hashlib

from ..analysis import feedback as fb
from ..analysis import planning
from ..analysis.evidence import EvidenceBook, num
from ..config import get_settings
from . import llm
from .base import AgentInputError, AgentSpec, Context, Gathered
from .customer import add_themes
from .outputs import Claim, CompetitiveOutput, Recommendation

WORD = {2: "yes", 1: "partly", 0: "no", None: "unknown"}


def key(feature: str) -> str:
    return "feature_" + "".join(c if c.isalnum() else "_" for c in feature.lower())[:48]


def gather(ctx: Context) -> Gathered:
    g = Gathered(EvidenceBook("competitive", ctx.origin))
    rows, web = ctx.rows("competitors"), bool(ctx.options.get("web_research")) and ctx.mode == "live" and not get_settings().on_plan
    if not rows and not web:
        raise AgentInputError("This workspace has no competitors file. Add one on the Data page" +
                              (", or turn on web research." if ctx.mode == "live" and not get_settings().on_plan else ". Web research needs an API key."))
    if ctx.options.get("web_research") and not web:
        g.gaps.append("Web research was requested but needs an API key, so only the file was used")
    b = g.book
    if rows:
        c, src = planning.compare(rows, ctx.today), ctx.source("competitors")
        g.facts, g.charts = c, {"comparison": c}
        for f in c["features"]:
            rivals = ", ".join(f"{n}: {WORD[v]}" for n, v in f["rivals"].items())
            b.add(key(f["feature"]), f"{f['feature']} comparison", None, f"Us: {WORD[f['ours']]}. {rivals}", f"{f['rivals_with']} of {f['rivals_known']} rivals have it in full", src)
        for i, s in enumerate(c["sources"]):
            if s["name"] != c["us"]:
                b.add(f"source_{i}", f"Age of the {s['name']} information", s["age_days"], f"{num(s['age_days'])} days old" if s["observed"] else "no date given",
                      f"Seen {s['observed'] or 'on an unknown date'}. Source: {s['source'] or 'not given'}", src)
                if s["stale"]:
                    g.gaps.append(f"The {s['name']} information is {'more than 90 days old' if s['observed'] else 'undated'}. Check it before relying on it")
        if c["us"] is None:
            g.gaps.append("No row is marked as our own product (is_us), so gaps cannot be worked out")
        if c["unreadable_rows"]:
            g.gaps.append(f"{c['unreadable_rows']} row(s) had a support value other than yes, partial or no")
    if ctx.rows("feedback"):
        f = fb.analyse(ctx.rows("feedback"))
        g.facts["demand"] = {t["key"]: t for t in f["themes"]}
        add_themes(b, f, ctx.source("feedback"))
    if web:
        for hit in llm.web_research(ctx.run_id, ctx.question):
            hid = hashlib.sha1((hit["url"] + hit["text"]).encode()).hexdigest()[:8]
            b.add(f"web_{hid}", hit["title"][:120], None, hit["text"][:400], f"Web search on {ctx.today}. Vendor pages are claims, not proof", hit["url"], origin="web")
        if not any(e.origin == "web" for e in b.items.values()):
            g.gaps.append("Web research returned no citable source")
    return g


def compose(ctx: Context, g: Gathered) -> CompetitiveOutput:
    c, demand = g.facts, g.facts.get("demand", {})
    def pull(f):
        t = demand.get(f["theme"] or "")
        return t["negative_customers"] if t and not (t["mentions"] >= 5 and t["top_customer_share"] > .5) else 0
    gaps = sorted((f for f in c["features"] if f["position"] == "gap"), key=lambda f: (-pull(f), -f["rivals_with"]))
    adv = [f for f in c["features"] if f["position"] == "advantage"]
    ids = lambda f: [f"competitive.{key(f['feature'])}"] + ([f"competitive.theme_{f['theme']}"] if pull(f) else [])
    gap_claims = [Claim(text=f"{f['feature']}: {f['rivals_with']} of {f['rivals_known']} rivals have it in full; we do {'only partly' if f['ours'] == 1 else 'not'}."
                        + (f" {num(pull(f))} of our customers raised this area negatively." if pull(f) else " Our feedback shows no matching demand."),
                        basis="measured", evidence_ids=ids(f)) for f in gaps]
    wanted = [f for f in gaps if pull(f)]
    opps = [Recommendation(title=f"Close the gap on {f['feature'].lower()}", why="Rivals have it and our own customers raise the same area.", timing="now" if i == 0 else "next",
                           how_to_check="Confirm with lost or cancelled customers that it affected their choice before building.", basis="inferred", evidence_ids=ids(f))
            for i, f in enumerate(wanted[:3])]
    if wanted:
        summary = f"The gap that matters most is {wanted[0]['feature'].lower()}: rivals offer it and our own customers raise that area."
    elif gaps:
        summary = f"There are {len(gaps)} feature gaps, but our feedback shows no demand for them. Do not copy them by default."
    else:
        summary = "The file shows no feature that most rivals have and we lack."
    if adv:
        summary += f" Our clearest advantage is {adv[0]['feature'].lower()}."
    return CompetitiveOutput(summary=summary, gaps=gap_claims, opportunities=opps,
                             advantages=[Claim(text=f"{f['feature']}: we have it in full and no listed rival does.", basis="measured", evidence_ids=ids(f)) for f in adv],
                             assumptions=["The comparison file is accurate. Nothing was checked against live sources"],
                             data_gaps=["Whether these features decide which product people buy", "Prices, quality and market size"])


SPEC = AgentSpec(
    id="competitive", name="Competitive Intelligence", description="Competitor features, gaps, advantages and market opportunities",
    needs="A competitors file, or web research with an API key.", example="Where are we behind competitors, and does it matter?",
    output=CompetitiveOutput, gather=gather, compose=compose,
    instructions="Say where rivals are ahead, where we are ahead, and whether it matters to our customers. A gap without customer demand is not automatically a priority. "
                 "Vendor pages are claims. Point out old or undated information. Doing nothing is a valid recommendation.")
