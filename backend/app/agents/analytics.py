from ..analysis import metrics as m
from ..analysis.evidence import EvidenceBook, num, pct
from .base import AgentInputError, AgentSpec, Context, Gathered
from .outputs import AnalyticsOutput, Claim, Recommendation


def add_usage(ctx: Context, b: EvidenceBook, facts: dict, charts: dict, gaps: list[str]) -> None:
    events, users, src = ctx.rows("events"), ctx.rows("users"), ctx.source("events")
    a = m.activity(events)
    if not a["series"]:
        gaps.append("The events file has only sign-ups, logins or page views, so product use cannot be measured")
        return
    span = f"{a['first']} to {a['last']}"
    how = "Unique users with a value action (not a sign-up, login or page view)"
    b.add("dau", "Daily active users, average of the last 7 days", a["dau_7d"] or a["dau_latest"], num(a["dau_7d"] or a["dau_latest"]), how, src)
    if a["dau_prev_7d"]:
        b.add("dau_previous", "Daily active users, average of the 7 days before", a["dau_prev_7d"], num(a["dau_prev_7d"]), how, src)
    if a["wau"] is not None:
        b.add("wau", "Weekly active users, last 7 days", a["wau"], num(a["wau"]), how, src)
    if a["mau"] is not None:
        b.add("mau", "Monthly active users, last 28 days", a["mau"], num(a["mau"]), how, src)
        b.add("stickiness", "Average daily users as a share of monthly users", a["stickiness"], pct(a["stickiness"]), "28-day average DAU divided by 28-day MAU", src)
    else:
        gaps.append(f"Monthly active users need 28 days of events; this file covers {span}")
    if a["mau_prev"]:
        ch = a["mau"] / a["mau_prev"] - 1
        b.add("mau_previous", "Monthly active users, 28 days before", a["mau_prev"], num(a["mau_prev"]), how, src)
        b.add("mau_change", "Change in monthly active users", ch, pct(ch), "Last 28 days against the 28 days before", src)
    joined, basis = m.signups(events, users)
    known = bool(users) or basis == "signup events"
    if not known:
        # The first event seen is a value action, so activation would read 100% and old users would look new.
        gaps.append("There is no users file and no sign-up events, so activation and retention cannot be measured")
    elif not users:
        gaps.append(f"There is no users file, so join dates come from: {basis}")
    act = ret = None
    if known:
        act = m.activation(events, joined, a["last"])
        if act["rate"] is not None:
            rule = f"New users with a value action within {act['window']} days of joining. {act['immature']} newer users are left out"
            b.add("activation", "Activation rate, all complete sign-ups", act["rate"], pct(act["rate"]), rule, src)
            if act["recent"] is not None and act["before"] is not None:
                b.add("activation_recent", "Activation rate, latest 4 complete weeks", act["recent"], pct(act["recent"]), f"{rule}. {act['recent_n']} users", src)
                b.add("activation_before", "Activation rate, 4 weeks before that", act["before"], pct(act["before"]), f"{rule}. {act['before_n']} users", src)
                if act["p_value"] is not None:
                    b.add("activation_p", "Probability that a gap this large is chance", act["p_value"], f"{act['p_value']:.3f}", "Two-proportion test", src)
        ret = m.retention(events, joined, a["last"])
        for p in ret["points"]:
            if p["rate"] is not None:
                b.add(f"retention_w{p['week']}", f"Users active in week {p['week']} after joining", p["rate"], pct(p["rate"]),
                      f"{num(p['retained'])} of {num(p['users'])} users who have had the full week", src)
        if not any(p["rate"] is not None for p in ret["points"]):
            gaps.append("No user has been in the file long enough to measure retention")
    features = m.adoption(events, a["last"], a["first"])
    for f in features[:12]:
        prev = f", {pct(f['previous_share'])} in the 28 days before" if f["previous_share"] is not None else ""
        b.add(f"feature_{f['feature'].lower().replace(' ', '_')[:40]}", f"{f['feature']}: share of active users", f["share"], pct(f["share"]),
              f"{num(f['users'])} users in the last 28 days{prev}. {pct(f['repeat_share'])} used it on more than one day", src)
    facts |= {"activity": a, "features": features}
    charts |= {"activity": a["series"], "features": features}
    if known:
        facts |= {"activation": act, "retention": ret}
        charts |= {"activation": act["weeks"], "retention": ret["points"], "cohorts": ret["cohorts"]}


def add_revenue(ctx: Context, b: EvidenceBook, facts: dict, charts: dict) -> None:
    r, src = m.revenue(ctx.rows("revenue")), ctx.source("revenue")
    if not r["orders"]:
        return
    b.add("revenue", "Revenue after refunds", r["net"], num(r["net"], 2), f"{num(r['orders'])} payments, less {num(r['refunds'], 2)} refunded. Currency as in the file", src)
    b.add("payers", "Paying users", r["payers"], num(r["payers"]), "Unique users with a payment above zero", src)
    b.add("order_mean", "Average payment", r["mean"], num(r["mean"], 2), "All payments", src)
    b.add("order_median", "Median payment", r["median"], num(r["median"], 2), "All payments", src)
    b.add("order_trimmed", "Average payment without the largest 1%", r["trimmed_mean"], num(r["trimmed_mean"], 2), "Largest 1% of payments removed", src)
    b.add("top_share", f"Revenue from the top {r['top_payers']} payer(s)", r["top_share"], pct(r["top_share"]), "Top 1% of payers, at least one", src)
    b.add("repeat_payers", "Payers with more than one payment", r["repeat_payers"], pct(r["repeat_payers"]), "All payers in the file", src)
    for who in ("new", "repeat"):
        if x := r["split"].get(who):
            label = "first" if who == "new" else "repeat"
            b.add(f"order_{who}", f"Average {label} payment", x["mean"], num(x["mean"], 2), f"{num(x['orders'])} payments, from the first-payment column", src)
            b.add(f"order_{who}_trimmed", f"Average {label} payment without the largest 1%", x["trimmed_mean"], num(x["trimmed_mean"], 2), "Largest 1% of these payments removed", src)
    if x := r["again"]:
        rule = "Paid again on a later day within 30 days of a first payment. Only first payments with 30 full days are counted"
        b.add("paid_again", "First-time payers who paid again within 30 days", x["rate"], pct(x["rate"]), f"{rule}. {num(x['users'])} payers", src)
        for m_ in x["months"][-4:]:
            b.add(f"paid_again_{m_['month']}", f"Paid again within 30 days, first paid in {m_['month']}", m_["rate"], pct(m_["rate"]), f"{rule}. {num(m_['users'])} payers", src)
    full = [x for x in r["months"] if not x["partial"]]
    if len(full) >= 2:
        for key, x in (("month_latest", full[-1]), ("month_previous", full[-2])):
            b.add(key, f"Revenue in {x['month']}", x["revenue"], num(x["revenue"], 2), "Complete month, before refunds", src)
    facts["revenue"] = r
    charts["revenue"] = r["months"]


def gather(ctx: Context) -> Gathered:
    if not ctx.rows("events") and not ctx.rows("revenue"):
        raise AgentInputError("This product has no events or revenue file. Add one on the Data page, then run again.")
    g = Gathered(EvidenceBook("analytics", ctx.origin))
    if ctx.rows("events"):
        add_usage(ctx, g.book, g.facts, g.charts, g.gaps)
    else:
        g.gaps.append("No events file, so active users, activation, retention and adoption are unknown")
    if ctx.rows("revenue"):
        add_revenue(ctx, g.book, g.facts, g.charts)
    else:
        g.gaps.append("No revenue file, so revenue is unknown")
    return g


def compose(ctx: Context, g: Gathered) -> AnalyticsOutput:
    b, f = g.book, g.facts
    E = lambda k: b.get(k)
    findings, recs, lead = [], [], []

    def find(text, *keys, basis="measured"):
        findings.append(Claim(text=text, basis=basis, evidence_ids=[E(k).id for k in keys]))

    if E("mau"):
        tail = f", {'up' if E('mau_change').value >= 0 else 'down'} from {E('mau_previous').display}" if E("mau_change") else ""
        lead.append(f"{E('mau').display} users were active in the last 28 days{tail}.")
        find(f"Monthly active users: {E('mau').display}{tail}. On an average day {E('stickiness').display} of them are active.",
             "mau", "stickiness", *(["mau_previous"] if E("mau_change") else []))
    act = f.get("activation")
    if act and E("activation_recent"):
        real = act["p_value"] is not None and act["p_value"] < .05
        fell = act["recent"] < act["before"]
        if real:
            word = "fell" if fell else "rose"
            text = f"Activation {word} from {E('activation_before').display} to {E('activation_recent').display} between the last two 4-week periods."
            lead.insert(0, text)
            find(text + " That is larger than normal variation.", "activation_before", "activation_recent", "activation_p")
            if fell:
                recs.append(Recommendation(title="Find what changed for new users when activation fell",
                                           why="Fewer new users reach a first value action, which shrinks every later number.", timing="now",
                                           how_to_check="Split activation by platform, source and release date. The cause should show in one group first.",
                                           basis="inferred", evidence_ids=[E("activation_before").id, E("activation_recent").id]))
        else:
            find(f"Activation is {E('activation_recent').display}, against {E('activation_before').display} before. The difference is within normal variation.",
                 "activation_recent", "activation_before")
    elif E("activation"):
        find(f"{E('activation').display} of new users reach a value action within 7 days.", "activation")
    pts = [p for p in f.get("retention", {}).get("points", []) if p["rate"] is not None]
    if pts:
        keys = [f"retention_w{p['week']}" for p in pts]
        text = "Users still active: " + ", ".join(f"week {p['week']} {E(k).display}" for p, k in zip(pts, keys)) + "."
        lead.append(text)
        find(text + " Only users who have had each full week are counted.", *keys)
    feats = f.get("features", [])
    if len(feats) > 1:
        key = lambda x: f"feature_{x['feature'].lower().replace(' ', '_')[:40]}"
        top, low = feats[0], feats[min(len(feats), 12) - 1]
        find(f"{top['feature']} reaches the most active users ({E(key(top)).display}); {low['feature']} reaches the fewest ({E(key(low)).display}).", key(top), key(low))
        recs.append(Recommendation(title=f"Decide whether {low['feature']} is worth more investment",
                                   why="It has the smallest reach. The data does not show whether people cannot find it or do not need it.", timing="next",
                                   how_to_check="Ask recent users who tried it once and stopped, then test a clearer entry point.",
                                   basis="inferred", evidence_ids=[E(key(low)).id]))
    r = f.get("revenue")
    if r:
        find(f"Revenue is {E('revenue').display} from {E('payers').display} payers. The median payment is {E('order_median').display}.", "revenue", "payers", "order_median")
        if r["mean"] > 1.25 * r["trimmed_mean"] or r["top_share"] > .25:
            text = f"Revenue is concentrated: {E('top_share').display} comes from the top {r['top_payers']} payer(s)."
            lead.append(text)
            find(text + f" The average payment is {E('order_mean').display}, but {E('order_trimmed').display} without the largest 1%.", "top_share", "order_mean", "order_trimmed")
    return AnalyticsOutput(summary=" ".join(lead) or "The file has too little history for a trend. The findings list what can be measured.",
                           findings=findings, recommendations=recs,
                           assumptions=["Any event other than sign-up, login or a page view counts as value. Confirm this matches your definition."] if f.get("activity") else [],
                           data_gaps=["The files do not show why users stop"] if f.get("activity") else [])


SPEC = AgentSpec(
    id="analytics", name="Product Analytics", description="Active users, activation, retention, revenue and feature adoption",
    needs="An events or revenue file. A users file improves activation and retention.", example="How healthy is usage, and what needs attention?",
    output=AnalyticsOutput, gather=gather, compose=compose,
    instructions="Explain what the metrics say about product health. Separate a real change from normal variation, using the probability figure where given. "
                 "Compare average with median payments before describing revenue. Recommend at most three things.")
