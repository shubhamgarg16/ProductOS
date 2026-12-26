"""Roadmap scoring and competitor comparison."""
from collections import defaultdict
from datetime import date


def _confidence(v: float) -> float:
    return min(v / 100 if v > 1 else v, 1.0)


def score_roadmap(rows: list[dict], capacity: float | None = None) -> dict:
    """RICE = reach x impact x confidence / effort. Capacity is filled in score order."""
    items = [{"item": r["item"], "theme": r.get("theme"), "description": r.get("description") or "", "reach": r["reach"],
              "impact": r["impact"], "confidence": _confidence(r["confidence"]), "effort": r["effort"],
              "rice": round(r["reach"] * r["impact"] * _confidence(r["confidence"]) / r["effort"], 1)} for r in rows]
    items.sort(key=lambda i: (-i["rice"], i["effort"]))
    left = capacity
    for n, it in enumerate(items, 1):
        it["rank"] = n
        it["fits"] = None
        if left is not None:
            it["fits"] = it["effort"] <= left
            left -= it["effort"] if it["fits"] else 0
    return {"items": items, "total_effort": sum(i["effort"] for i in items), "capacity": capacity,
            "used": None if capacity is None else capacity - left}


SUPPORT = {"yes": 2, "y": 2, "true": 2, "full": 2, "1": 2, "partial": 1, "limited": 1, "beta": 1, "no": 0, "n": 0, "false": 0, "none": 0, "0": 0}


def compare(rows: list[dict], today: date) -> dict:
    us, cells, themes, sources = None, defaultdict(dict), {}, {}
    unknown = 0
    for r in rows:
        level = SUPPORT.get(r["support"].strip().lower())
        if level is None:
            unknown += 1
            continue
        if (r.get("is_us") or "").strip().lower() in ("yes", "true", "1", "y"):
            us = r["competitor"]
        cells[r["feature"]][r["competitor"]] = level
        themes[r["feature"]] = r.get("theme")
        s = sources.setdefault(r["competitor"], {"name": r["competitor"], "source": r.get("source"), "observed": None})
        if r.get("date"):
            s["observed"] = max(r["date"], s["observed"] or r["date"])
    rivals = sorted({c for f in cells.values() for c in f if c != us})
    features = []
    for f, by in cells.items():
        known = [by[c] for c in rivals if c in by]
        ours = by.get(us)
        full = sum(v == 2 for v in known)
        kind = None
        if ours is not None and known:
            if ours < 2 and full / len(known) >= .5:
                kind = "gap"
            elif ours == 2 and full == 0:
                kind = "advantage"
            elif ours == 2 and full == len(known):
                kind = "table stakes"
        features.append({"feature": f, "theme": themes[f], "ours": ours, "rivals": {c: by.get(c) for c in rivals},
                         "rivals_with": full, "rivals_known": len(known), "position": kind})
    for s in sources.values():
        s["age_days"] = (today - s["observed"]).days if s["observed"] else None
        s["stale"] = s["age_days"] is None or s["age_days"] > 90
        s["observed"] = s["observed"].isoformat() if s["observed"] else None
    return {"us": us, "rivals": rivals, "features": features, "sources": list(sources.values()), "unreadable_rows": unknown}
