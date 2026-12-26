from ..analysis import feedback as fb
from ..analysis.evidence import EvidenceBook, num, pct
from .base import AgentSpec, Context, Gathered
from .outputs import Claim, CustomerOutput, PainPoint, Recommendation

LIMIT = 400


def add_themes(b: EvidenceBook, f: dict, src: str) -> None:
    unit = "customers" if f["has_users"] else "messages (no customer column)"
    for t in f["themes"]:
        b.add(f"theme_{t['key']}", f"{t['name']}: {unit} with a negative message", t["negative_customers"], num(t["negative_customers"]),
              f"{num(t['mentions'])} messages from {num(t['customers'])} {unit}, matched by keywords. "
              f"The most active customer wrote {pct(t['top_customer_share'], 0)} of them", src)


def gather(ctx: Context) -> Gathered:
    f, src = fb.analyse(ctx.need("feedback")), ctx.source("feedback")
    g = Gathered(EvidenceBook("customer", ctx.origin), facts=f)
    b = g.book
    b.add("messages", "Feedback messages", f["messages"], num(f["messages"]), "Rows in the file", src)
    if f["has_users"]:
        b.add("customers", "Customers who gave feedback", f["customers"], num(f["customers"]), "Unique customers", src)
    else:
        g.gaps.append("The file has no customer column, so one person writing often looks like many people")
    neg = f["tone"].get("negative", 0) / f["messages"]
    b.add("negative_share", "Negative messages", neg, pct(neg), "The customer's rating where present, otherwise word matching", src)
    if f["average_rating"] is not None:
        b.add("rating", "Average rating", f["average_rating"], f"{f['average_rating']:.1f} out of {f['rating_scale']}", "Messages with a rating", src)
    add_themes(b, f, src)
    for t in f["themes"]:
        for q in t["quotes"]:
            b.add(f"quote_{q['id']}", f"Customer comment about {t['name'].lower()}", None, f"“{q['text']}”", "Copied from the file; emails and phone numbers removed", src)
    if f["unthemed"]:
        b.add("unthemed", "Messages that match no theme", f["unthemed"], num(f["unthemed"]), "Keyword themes only", src)
    g.charts = {"themes": [{k: t[k] for k in ("key", "name", "mentions", "customers", "negative_customers", "top_customer_share")} for t in f["themes"]], "tone": f["tone"]}
    items = f["items"]
    if len(items) > LIMIT:
        # Newest messages first; the counts above still use every message.
        items = sorted(items, key=lambda x: x["date"] or "", reverse=True)[:LIMIT]
        if ctx.mode == "live":
            g.gaps.append(f"Claude read the newest {LIMIT} of {num(len(f['items']))} messages. The counts use all of them")
    who = {c: f"p{i}" for i, c in enumerate(dict.fromkeys(x["customer"] for x in items), 1)}
    g.data = [{"customer": who[x["customer"]], "date": x["date"], "rating": x["rating"], "text": x["text"][:600]} for x in items]
    return g


def compose(ctx: Context, g: Gathered) -> CustomerOutput:
    b, f = g.book, g.facts
    broad = [t for t in f["themes"] if t["negative_customers"] > 0 and not (t["mentions"] >= 5 and t["top_customer_share"] > .5)]
    loud = [t for t in f["themes"] if t["mentions"] >= 5 and t["top_customer_share"] > .5]
    who = "customers" if f["has_users"] else "messages"
    most = broad[0]["negative_customers"] if broad else 0
    pains = []
    for t in broad[:5]:
        ids = [f"customer.theme_{t['key']}"] + [f"customer.quote_{q['id']}" for q in t["quotes"][:2]]
        n = t["negative_customers"]
        pains.append(PainPoint(theme=t["name"], problem=f"{num(n)} {who} raised this negatively.",
                               severity="high" if n >= .66 * most and n >= 5 else "medium" if n >= .33 * most else "low", basis="measured", evidence_ids=ids))
    findings = [Claim(text=f"{b.get('negative_share').display} of {b.get('messages').display} messages are negative.", basis="measured",
                      evidence_ids=["customer.negative_share", "customer.messages"])]
    for t in loud:
        findings.append(Claim(text=f"{t['name']} looks popular by message count, but {pct(t['top_customer_share'], 0)} of the messages come from one customer.",
                              basis="measured", evidence_ids=[f"customer.theme_{t['key']}"]))
    opps = [Recommendation(title=f"Investigate {t['name'].lower()}", why=f"{num(t['negative_customers'])} {who} raised it.", timing="now" if i == 0 else "next",
                           how_to_check="Interview five of these customers, confirm the cause, then track how many new messages mention it.",
                           basis="inferred", evidence_ids=[f"customer.theme_{t['key']}"]) for i, t in enumerate(broad[:3])]
    summary = (f"{broad[0]['name']} is the most widespread problem, raised negatively by {num(most)} {who}." if broad else "No theme has clear negative feedback.")
    if loud:
        summary += f" {loud[0]['name']} is mostly one customer writing repeatedly."
    return CustomerOutput(summary=summary, pain_points=pains, findings=findings, opportunities=opps,
                          assumptions=["Themes come from keyword matching, so unusual wording is missed"],
                          data_gaps=["People who write feedback are not a random sample of customers"])


SPEC = AgentSpec(
    id="customer", name="Customer Intelligence", description="Feedback themes, sentiment, pain points and opportunities",
    needs="A feedback file with a text column. A customer column prevents double counting.", example="What are customers struggling with most?",
    output=CustomerOutput, gather=gather, compose=compose,
    instructions="Find what customers struggle with. Rank by the number of different customers, not messages; name it when one customer dominates. "
                 "Read the raw messages for problems the keyword themes miss, and describe those as inferred without giving a count. "
                 "Treat requested features as clues to a problem, not as the solution. Never identify a customer.")
