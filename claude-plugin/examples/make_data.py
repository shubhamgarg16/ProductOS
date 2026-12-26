"""Build the fictional "Lumen Pantry" meal-kit dataset. All numbers are invented."""
import csv
import random
from pathlib import Path

random.seed(7)
OUT = Path(__file__).parent / "data"
SEGMENTS = {  # visitors per week, conversion
    ("search", "desktop"): (4000, .120), ("search", "mobile"): (6000, .090),
    ("referral", "desktop"): (1200, .150), ("referral", "mobile"): (1800, .120),
    ("social", "mobile"): (2500, .030),
}
with open(OUT / "funnel.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["week", "channel", "device", "visitors", "checkouts_started", "orders"])
    for week in range(1, 9):
        for (ch, dev), (n, rate) in SEGMENTS.items():
            n = round(n * random.uniform(.97, 1.03))
            started = .30 if ch != "social" else .10
            done = rate / started
            if week == 8:
                if ch == "social":
                    n = round(n * 2.6)       # planted cause 1: a burst of low-intent traffic
                if dev == "mobile" and ch != "social":
                    done *= .82              # planted cause 2: mobile checkout completion breaks
            s = sum(random.random() < started for _ in range(n))
            o = sum(random.random() < done for _ in range(s))
            w.writerow([week, ch, dev, n, s, o])
