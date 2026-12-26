"""Product metrics from event, user and revenue rows. Pure functions, no database or LLM.

The rules (complete windows, matured cohorts, trimmed averages) follow the author's
open-source product-head-agents toolkit.
"""
import math
from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import mean, median

PASSIVE = {"signup", "sign_up", "register", "registered", "login", "log_in", "logout", "page_view", "pageview",
           "session_start", "app_open", "screen_view", "visit"}


def is_value(event: str | None) -> bool:
    """A value action is anything except signing up, logging in or viewing a page."""
    return event is None or event.strip().lower().replace(" ", "_").replace("-", "_") not in PASSIVE


def ratio(a, b):
    return a / b if b else None


def z_test(x1, n1, x2, n2):
    """Two-sided p-value for a difference between two proportions."""
    if not n1 or not n2:
        return None
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return math.erfc(abs(x1 / n1 - x2 / n2) / se / math.sqrt(2)) if se else None


def activity(events: list[dict]) -> dict:
    """Active users by day, plus 7- and 28-day windows ending on the last date in the file."""
    days: dict[date, set] = defaultdict(set)
    for e in events:
        if is_value(e.get("event")):
            days[e["date"]].add(e["user"])
    if not days:
        return {"series": []}
    first, last = min(e["date"] for e in events), max(e["date"] for e in events)

    def window(end: date, n: int):
        start = end - timedelta(days=n - 1)
        if start < first:
            return None
        return set().union(*(days.get(start + timedelta(days=i), set()) for i in range(n)))

    def avg_dau(end: date, n: int):
        return None if end - timedelta(days=n - 1) < first else mean(len(days.get(end - timedelta(days=i), ())) for i in range(n))

    mau, prev = window(last, 28), window(last - timedelta(days=28), 28)
    wau = window(last, 7)
    dau7, dau28 = avg_dau(last, 7), avg_dau(last, 28)
    n = (last - first).days + 1
    return {
        "first": first, "last": last,
        "series": [{"date": (first + timedelta(days=i)).isoformat(), "dau": len(days.get(first + timedelta(days=i), ()))} for i in range(n)],
        "dau_latest": len(days.get(last, ())), "dau_7d": dau7, "dau_prev_7d": avg_dau(last - timedelta(days=7), 7),
        "wau": len(wau) if wau is not None else None,
        "mau": len(mau) if mau is not None else None, "mau_prev": len(prev) if prev is not None else None,
        "stickiness": ratio(dau28, len(mau)) if mau else None,
    }


def signups(events: list[dict], users: list[dict]) -> tuple[dict[str, date], str]:
    """Join date per user, and how it was found."""
    if users:
        out: dict[str, date] = {}
        for u in users:
            out[u["user"]] = min(u["date"], out.get(u["user"], u["date"]))
        return out, "signup date in the users file"
    out = {}
    marked = [e for e in events if (e.get("event") or "").lower().replace(" ", "_") in ("signup", "sign_up", "registered", "register")]
    for e in marked or events:
        out[e["user"]] = min(e["date"], out.get(e["user"], e["date"]))
    return out, "signup events" if marked else "first event seen (older users may look new)"


def activation(events, joined: dict[str, date], last: date, window: int = 7) -> dict:
    """Share of new users with a value action within `window` days. Only users with a full window count."""
    first_value: dict[str, date] = {}
    for e in events:
        u = e["user"]
        if is_value(e.get("event")) and u in joined and e["date"] >= joined[u]:
            first_value[u] = min(e["date"], first_value.get(u, e["date"]))
    weeks = defaultdict(lambda: [0, 0])
    immature = 0
    mature = {}
    for u, d in joined.items():
        if d + timedelta(days=window) > last:
            immature += 1
            continue
        ok = u in first_value and (first_value[u] - d).days <= window
        mature[u] = (d, ok)
        w = weeks[d - timedelta(days=d.weekday())]
        w[0] += 1
        w[1] += ok
    cut = last - timedelta(days=window)
    recent = [ok for d, ok in mature.values() if d > cut - timedelta(days=28)]
    before = [ok for d, ok in mature.values() if cut - timedelta(days=56) < d <= cut - timedelta(days=28)]
    return {
        "window": window, "users": len(mature), "activated": sum(ok for _, ok in mature.values()), "immature": immature,
        "rate": ratio(sum(ok for _, ok in mature.values()), len(mature)),
        "recent_n": len(recent), "recent": ratio(sum(recent), len(recent)),
        "before_n": len(before), "before": ratio(sum(before), len(before)),
        "p_value": z_test(sum(recent), len(recent), sum(before), len(before)),
        "weeks": [{"week": k.isoformat(), "users": n, "rate": x / n, "partial": k + timedelta(days=6) > cut or k < min(joined.values())}
                  for k, (n, x) in sorted(weeks.items())],
    }


def retention(events, joined: dict[str, date], last: date, weeks=(1, 2, 4, 8)) -> dict:
    """Users with a value action in week N after joining (days 7N to 7N+6). Cohorts without the full week are left out."""
    active = defaultdict(set)
    for e in events:
        u = e["user"]
        if u in joined and is_value(e.get("event")):
            gap = (e["date"] - joined[u]).days
            if gap >= 0:
                active[u].add(gap // 7)
    points = []
    for w in weeks:
        base = [u for u, d in joined.items() if d + timedelta(days=7 * w + 6) <= last]
        kept = sum(w in active[u] for u in base)
        points.append({"week": w, "users": len(base), "retained": kept, "rate": ratio(kept, len(base))})
    months: dict[str, dict] = {}
    for m in sorted({d.strftime("%Y-%m") for d in joined.values()}):
        us = [u for u, d in joined.items() if d.strftime("%Y-%m") == m]
        months[m] = {"cohort": m, "users": len(us), "rates": {}}
        for w in weeks:
            full = all(joined[u] + timedelta(days=7 * w + 6) <= last for u in us)
            months[m]["rates"][str(w)] = sum(w in active[u] for u in us) / len(us) if full else None
    return {"points": points, "cohorts": list(months.values())}


def adoption(events, last: date, first: date) -> list[dict]:
    """Share of 28-day active users who used each feature, against the 28 days before."""
    def window(end):
        start = end - timedelta(days=27)
        users, by, days = set(), defaultdict(set), defaultdict(set)
        for e in events:
            if start <= e["date"] <= end and is_value(e.get("event")):
                users.add(e["user"])
                name = e.get("feature") or (e.get("event") if not e.get("feature") else None)
                if name:
                    by[name].add(e["user"])
                    days[(name, e["user"])].add(e["date"])
        return users, by, days

    users, by, days = window(last)
    has_prev = first <= last - timedelta(days=55)
    pu, pb, _ = window(last - timedelta(days=28)) if has_prev else (set(), {}, {})
    out = []
    for name, us in by.items():
        out.append({"feature": name, "users": len(us), "share": len(us) / len(users),
                    "previous_share": ratio(len(pb.get(name, ())), len(pu)) if has_prev else None,
                    "repeat_share": sum(len(days[(name, u)]) > 1 for u in us) / len(us)})
    return sorted(out, key=lambda f: -f["users"])


def paid_again(pay: list[dict], firsts: dict[str, date], last: date, days: int = 30) -> dict | None:
    """Share of first-time payers who paid again on a later day within `days`. Needs first payments marked in the file."""
    base = {u: d for u, d in firsts.items() if d + timedelta(days=days) <= last}
    if not base:
        return None
    back = {r["user"] for r in pay if r["user"] in base and 0 < (r["date"] - base[r["user"]]).days <= days}
    months = defaultdict(lambda: [0, 0])
    for u, d in base.items():
        months[d.strftime("%Y-%m")][0] += 1
        months[d.strftime("%Y-%m")][1] += u in back
    return {"users": len(base), "rate": len(back) / len(base), "months": [{"month": k, "users": n, "rate": x / n} for k, (n, x) in sorted(months.items())]}


def revenue(rows: list[dict]) -> dict:
    """Revenue by month, with the partial last month marked and large payers shown separately."""
    pay = [r for r in rows if r["amount"] > 0]
    refunds = -sum(r["amount"] for r in rows if r["amount"] < 0)
    if not pay:
        return {"orders": 0}
    first, last = min(r["date"] for r in rows), max(r["date"] for r in rows)
    first_paid: dict[str, date] = {}
    for r in pay:
        first_paid[r["user"]] = min(r["date"], first_paid.get(r["user"], r["date"]))
    months = defaultdict(lambda: {"revenue": 0.0, "orders": 0, "payers": set(), "new": 0.0})
    for r in pay:
        m = months[r["date"].strftime("%Y-%m")]
        m["revenue"] += r["amount"]
        m["orders"] += 1
        m["payers"].add(r["user"])
        m["new"] += r["amount"] if r["date"] == first_paid[r["user"]] else 0
    amounts = sorted(r["amount"] for r in pay)
    by_user = Counter()
    for r in pay:
        by_user[r["user"]] += r["amount"]
    total = sum(amounts)
    top = sum(a for _, a in by_user.most_common(max(1, math.ceil(len(by_user) * .01))))
    cut = max(1, math.ceil(len(amounts) * .01)) if len(amounts) >= 20 else 0

    def average(rows_):
        xs = sorted(r["amount"] for r in rows_)
        keep = xs[:len(xs) - math.ceil(len(xs) * .01)] if len(xs) >= 20 else xs
        return {"orders": len(xs), "mean": mean(xs), "trimmed_mean": mean(keep)} if xs else None

    flag = lambda r: (r.get("first") or "").strip().lower() in ("1", "true", "yes", "y")
    known = [r for r in pay if r.get("first")]
    split = {"new": average([r for r in known if flag(r)]), "repeat": average([r for r in known if not flag(r)])}

    def partial(m):
        y, mo = map(int, m.split("-"))
        nxt = date(y + mo // 12, mo % 12 + 1, 1)
        return last < nxt - timedelta(days=1) or first > date(y, mo, 1)

    return {
        "orders": len(pay), "payers": len(by_user), "gross": total, "refunds": refunds, "net": total - refunds,
        "mean": mean(amounts), "median": median(amounts), "trimmed_mean": mean(amounts[:len(amounts) - cut]),
        "top_share": top / total, "top_payers": max(1, math.ceil(len(by_user) * .01)),
        "repeat_payers": sum(n > 1 for n in Counter(r["user"] for r in pay).values()) / len(by_user),
        "split": split, "again": paid_again(pay, {r["user"]: r["date"] for r in known if flag(r)}, last),
        "months": [{"month": k, "revenue": round(v["revenue"], 2), "orders": v["orders"], "payers": len(v["payers"]),
                    "new_payer_revenue": round(v["new"], 2), "partial": partial(k)} for k, v in sorted(months.items())],
    }
