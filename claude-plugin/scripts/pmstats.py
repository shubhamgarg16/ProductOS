#!/usr/bin/env python3
"""Product statistics with no dependencies. Run `pmstats.py <command> --help`.

decompose      split a change in a blended rate into mix and rate effects
experiment     A/B result with split check, interval and p-value
samplesize     users and days needed for a test
concentration  show whether a few accounts drive revenue
cohort         repeat rate for matured cohorts only
promo          extra orders a discount needs to break even
"""
import argparse
import csv
import json
import math
from collections import defaultdict
from datetime import date, timedelta
from statistics import NormalDist, mean, median

Z = NormalDist()


def two_sided_p(z):
    return math.erfc(abs(z) / math.sqrt(2))


def decompose(rows, before, after):
    """rows: dicts with segment, period, numerator, denominator.

    change = sum((w1-w0) * (r0-R0))  mix
           + sum(w1 * (r1-r0))       rate
    The two add up exactly to the change in the blended rate.
    """
    seg = defaultdict(lambda: {before: [0.0, 0.0], after: [0.0, 0.0]})
    for r in rows:
        if r["period"] in (before, after):
            cell = seg[r["segment"]][r["period"]]
            cell[0] += float(r["numerator"])
            cell[1] += float(r["denominator"])
    totals = {p: [sum(s[p][i] for s in seg.values()) for i in (0, 1)] for p in (before, after)}
    (n0, d0), (n1, d1) = totals[before], totals[after]
    if not d0 or not d1:
        raise ValueError("Both periods need a non-zero denominator")
    R0, R1 = n0 / d0, n1 / d1
    out = []
    for name, s in seg.items():
        (a0, b0), (a1, b1) = s[before], s[after]
        w0, w1 = b0 / d0, b1 / d1
        r0 = a0 / b0 if b0 else R0  # a new segment counts as a rate effect against the old blend
        r1 = a1 / b1 if b1 else r0
        mix, rate = (w1 - w0) * (r0 - R0), w1 * (r1 - r0)
        out.append({"segment": name, "share_before": w0, "share_after": w1,
                    "rate_before": a0 / b0 if b0 else None, "rate_after": a1 / b1 if b1 else None,
                    "mix_effect": mix, "rate_effect": rate, "total_effect": mix + rate})
    out.sort(key=lambda r: -abs(r["total_effect"]))
    pooled = (n0 + n1) / (d0 + d1)
    se = math.sqrt(pooled * (1 - pooled) * (1 / d0 + 1 / d1)) if 0 < pooled < 1 else 0
    z = (R1 - R0) / se if se else 0.0
    return {"rate_before": R0, "rate_after": R1, "change": R1 - R0,
            "mix_effect": sum(r["mix_effect"] for r in out),
            "rate_effect": sum(r["rate_effect"] for r in out),
            "z": z, "p_value": two_sided_p(z), "segments": out}


def experiment(cn, cx, tn, tx, split=0.5, alpha=0.05):
    """split: intended share of users in treatment."""
    if not (0 < split < 1) or min(cn, tn) <= 0 or not (0 <= cx <= cn and 0 <= tx <= tn):
        raise ValueError("Check the counts and the split")
    total = cn + tn
    et, ec = total * split, total * (1 - split)
    chi = (tn - et) ** 2 / et + (cn - ec) ** 2 / ec
    srm_p = math.erfc(math.sqrt(chi / 2))
    pc, pt = cx / cn, tx / tn
    diff = pt - pc
    se = math.sqrt(pc * (1 - pc) / cn + pt * (1 - pt) / tn)
    zc = Z.inv_cdf(1 - alpha / 2)
    pooled = (cx + tx) / total
    sp = math.sqrt(pooled * (1 - pooled) * (1 / cn + 1 / tn))
    p = two_sided_p(diff / sp) if sp else 1.0
    low, high = diff - zc * se, diff + zc * se
    if srm_p < 0.001:
        reading = "STOP: the split does not match the plan. Explain that before reading the result."
    elif p < alpha:
        reading = "Treatment is higher." if diff > 0 else "Treatment is lower."
    else:
        reading = "No clear difference. The interval shows what is still possible."
    return {"control_rate": pc, "treatment_rate": pt, "difference": diff,
            "relative_lift": diff / pc if pc else None, "interval_low": low, "interval_high": high,
            "p_value": p, "split_p_value": srm_p, "split_ok": srm_p >= 0.001,
            "detectable_difference_80pct_power": (zc + Z.inv_cdf(0.8)) * sp, "reading": reading}


def samplesize(baseline, lift, split=0.5, alpha=0.05, power=0.8, daily=None):
    """lift: absolute change, so 0.01 means one percentage point."""
    p2 = baseline + lift
    if not (0 < baseline < 1 and 0 < p2 < 1 and 0 < split < 1) or lift == 0:
        raise ValueError("Rates must lie between 0 and 1 and the lift cannot be zero")
    k = Z.inv_cdf(1 - alpha / 2) + Z.inv_cdf(power)
    total = k ** 2 * (baseline * (1 - baseline) / (1 - split) + p2 * (1 - p2) / split) / lift ** 2
    out = {"control_users": math.ceil(total * (1 - split)), "treatment_users": math.ceil(total * split)}
    out["total_users"] = out["control_users"] + out["treatment_users"]
    if daily:
        out["days"] = math.ceil(out["total_users"] / daily)
        out["note"] = "Run whole weeks" + ("; over 8 weeks, consider a bolder change" if out["days"] > 56 else "")
    return out


def concentration(rows, top=10, trim=0.01):
    """rows: dicts with user, period, amount."""
    periods = defaultdict(list)
    for r in rows:
        periods[r.get("period") or "all"].append((r["user"], float(r["amount"])))
    out = []
    for p in sorted(periods):
        amounts = sorted(a for _, a in periods[p])
        users = defaultdict(float)
        for u, a in periods[p]:
            users[u] += a
        total = sum(amounts)
        big = sorted(users.values(), reverse=True)[:top]
        cut = math.ceil(len(amounts) * trim) if len(amounts) > 1 else 0
        kept = amounts[:len(amounts) - cut]
        out.append({"period": p, "orders": len(amounts), "users": len(users), "revenue": total,
                    "mean_order": mean(amounts), "median_order": median(amounts),
                    "trimmed_mean_order": mean(kept),
                    "top_users_share": sum(big) / total if total else None,
                    "revenue_without_top_users": total - sum(big)})
    return {"top_users": top, "trimmed_top_share": trim, "periods": out}


def cohort(rows, window=30, asof=None):
    """rows: dicts with user, date (YYYY-MM-DD). Same-day repeats are ignored."""
    days = defaultdict(set)
    for r in rows:
        days[r["user"]].add(date.fromisoformat(r["date"][:10]))
    asof = date.fromisoformat(asof) if asof else max(d for s in days.values() for d in s)
    res = defaultdict(lambda: [0, 0, 0])
    for s in days.values():
        s = sorted(d for d in s if d <= asof)
        if not s:
            continue
        c = res[s[0].strftime("%Y-%m")]
        c[0] += 1
        if s[0] + timedelta(days=window) <= asof:
            c[1] += 1
            c[2] += len(s) > 1 and (s[1] - s[0]).days <= window
    return {"window_days": window, "as_of": asof.isoformat(), "cohorts": [
        {"cohort": k, "users": n, "matured_users": m, "repeated": x,
         "repeat_rate": x / m if m else None, "complete": m == n}
        for k, (n, m, x) in sorted(res.items())]}


def promo(order_value, margin, discount):
    """margin and discount are shares of list price."""
    if order_value <= 0 or not (0 < margin <= 1 and 0 <= discount < 1):
        raise ValueError("Check order value, margin and discount")
    before, after = order_value * margin, order_value * (margin - discount)
    out = {"contribution_before": before, "contribution_after": after}
    if after <= 0:
        out.update(extra_orders_needed=None, reading="Every discounted order loses money. More volume makes it worse.")
    else:
        out.update(extra_orders_needed=before / after - 1, incremental_share_needed=discount / margin,
                   reading="Orders must rise by this share just to keep the same contribution.")
    return out


def load(path, need):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"{path} has no rows")
    missing = set(need) - set(rows[0])
    if missing:
        raise ValueError(f"{path} is missing columns: {', '.join(sorted(missing))}")
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("decompose", help="CSV: segment,period,numerator,denominator")
    c.add_argument("csv"); c.add_argument("--before", required=True); c.add_argument("--after", required=True)
    c = s.add_parser("experiment")
    for a in ("control-users", "control-conversions", "treatment-users", "treatment-conversions"):
        c.add_argument("--" + a, type=int, required=True)
    c.add_argument("--split", type=float, default=0.5, help="intended treatment share")
    c = s.add_parser("samplesize")
    c.add_argument("--baseline", type=float, required=True)
    c.add_argument("--lift", type=float, required=True, help="absolute, 0.01 = one point")
    c.add_argument("--split", type=float, default=0.5); c.add_argument("--daily", type=float)
    c.add_argument("--power", type=float, default=0.8)
    c = s.add_parser("concentration", help="CSV: user,amount[,period]")
    c.add_argument("csv"); c.add_argument("--top", type=int, default=10); c.add_argument("--trim", type=float, default=0.01)
    c = s.add_parser("cohort", help="CSV: user,date")
    c.add_argument("csv"); c.add_argument("--window", type=int, default=30); c.add_argument("--asof")
    c = s.add_parser("promo")
    for a in ("order-value", "margin", "discount"):
        c.add_argument("--" + a, type=float, required=True)
    a = p.parse_args(argv)
    try:
        if a.cmd == "decompose":
            r = decompose(load(a.csv, ["segment", "period", "numerator", "denominator"]), a.before, a.after)
        elif a.cmd == "experiment":
            r = experiment(a.control_users, a.control_conversions, a.treatment_users, a.treatment_conversions, a.split)
        elif a.cmd == "samplesize":
            r = samplesize(a.baseline, a.lift, a.split, power=a.power, daily=a.daily)
        elif a.cmd == "concentration":
            r = concentration(load(a.csv, ["user", "amount"]), a.top, a.trim)
        elif a.cmd == "cohort":
            r = cohort(load(a.csv, ["user", "date"]), a.window, a.asof)
        else:
            r = promo(a.order_value, a.margin, a.discount)
    except (ValueError, OSError) as e:
        p.exit(2, f"error: {e}\n")
    print(json.dumps(r, indent=2))


if __name__ == "__main__":
    main()
