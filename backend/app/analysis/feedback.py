"""Rule-based themes and sentiment for customer feedback, counted by customer and not by message."""
import re
from collections import Counter, defaultdict

THEMES = {
    "reliability": ("Reliability and errors", r"crash|error|fail|broken|bug|stuck|timed? ?out|not work|doesn.?t work|never finish|lost my work|freez|down again|technical (issue|problem)"),
    "performance": ("Speed", r"\bslow|\blag|takes (too long|forever)|waiting"),
    "output_quality": ("Quality of results", r"generic|repetitive|inaccurate|wrong (answer|result)|does not sound|doesn.?t sound|low quality|irrelevant"),
    "usability": ("Ease of use", r"confus|could ?n.?t find|could not find|hard to (use|find)|unclear|complicated|not intuitive"),
    "onboarding": ("Getting started", r"onboard|get(ting)? started|first time|tutorial|set ?up"),
    "pricing": ("Price and limits", r"expensive|pric(e|ing)|cost|credits?|too low|afford|cheaper|limit"),
    "billing": ("Billing and refunds", r"refund|charged|invoice|billing|cancel|payment (method|option)"),
    "trust": ("Trust and security", r"\btrust|securit|\bscam|\bfraud|\bfake\b|legit"),
    "integrations": ("Integrations", r"integrat|zapier|\bapi\b|connect (to|with)|webhook"),
    "export": ("Export and sharing", r"export|download|google docs|\bpdf\b"),
    "support": ("Customer support", r"support (team|never)|no (reply|response)|customer service"),
    "collaboration": ("Teamwork", r"\bteam\b|collaborat|shared? (project|workspace)"),
}
_THEME = {k: re.compile(p, re.I) for k, (_, p) in THEMES.items()}
POS = re.compile(r"\b(love|great|amazing|excellent|helpful|easy|awesome|fantastic|perfect|good|best|saves?|like)\b", re.I)
NEG = re.compile(r"\b(hate|bad|terrible|awful|worst|useless|annoying|frustrat\w*|confus\w*|expensive|fail\w*|crash\w*|error\w*|broken|"
                 r"bug\w*|stuck|slow|generic|repetitive|lost|poor|disappoint\w*|cannot|couldn.?t|could not|unusable|never|timed out|too (low|high|much)|issues?|problems?|concerns?|scam\w*|did ?n.?t (find|match|work))\b", re.I)
NOT = re.compile(r"\b(not|no|never|isn.?t|wasn.?t|don.?t|doesn.?t|didn.?t)\s+(?:\w+\s+){0,2}$", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{8,}\d(?!\w)")


def redact(text: str) -> str:
    return PHONE.sub("[phone]", EMAIL.sub("[email]", text))


def sentiment(text: str, rating: float | None = None, scale: float = 5) -> str:
    """The customer's own rating wins. Otherwise count positive and negative words, allowing for negation."""
    if rating is not None and scale:
        share = rating / scale
        return "negative" if share <= .5 else "positive" if share >= .75 else "neutral"
    score = 0
    for m in POS.finditer(text):
        score += -1 if NOT.search(text[:m.start()]) else 1
    for m in NEG.finditer(text):
        score += 1 if NOT.search(text[:m.start()]) else -1
    return "positive" if score > 0 else "negative" if score < 0 else "neutral"


def analyse(rows: list[dict]) -> dict:
    ratings = [r["rating"] for r in rows if r.get("rating") is not None]
    scale = 5 if not ratings or max(ratings) <= 5 else 10 if max(ratings) <= 10 else 100
    has_users = any(r.get("user") for r in rows)
    items, themes, tone = [], defaultdict(list), Counter()
    for i, r in enumerate(rows):
        text = redact(r["text"])
        found = [k for k, p in _THEME.items() if p.search(text)]
        it = {"id": f"c{i + 1}", "text": text, "customer": r.get("user") or f"unknown-{i}", "themes": found,
              "sentiment": sentiment(text, r.get("rating"), scale), "rating": r.get("rating"),
              "date": r["date"].isoformat() if r.get("date") else None}
        items.append(it)
        tone[it["sentiment"]] += 1
        for t in found:
            themes[t].append(it)
    out = []
    for k, its in themes.items():
        neg = [x for x in its if x["sentiment"] == "negative"]
        counts = Counter(x["customer"] for x in its)
        quotes, seen = [], set()
        for x in (neg or its):
            if x["text"].lower() not in seen and len(quotes) < 3:
                seen.add(x["text"].lower())
                quotes.append({"id": x["id"], "text": x["text"][:280]})
        out.append({"key": k, "name": THEMES[k][0], "mentions": len(its), "customers": len(counts),
                    "negative_customers": len({x["customer"] for x in neg}),
                    "top_customer_share": counts.most_common(1)[0][1] / len(its), "quotes": quotes})
    out.sort(key=lambda t: (-t["negative_customers"], -t["customers"]))
    return {"items": items, "messages": len(items), "customers": len({x["customer"] for x in items}), "has_users": has_users,
            "tone": dict(tone), "themes": out, "unthemed": sum(not x["themes"] for x in items),
            "average_rating": sum(ratings) / len(ratings) if ratings else None, "rating_scale": scale}
