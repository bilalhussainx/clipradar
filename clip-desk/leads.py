"""Ranks who might need clip-desk: brands and agencies with many clips to review and money left to spend.

    python clip-desk/leads.py out.csv

Reads data/campaigns.json. Write the list outside this public repository.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

MIN_CLIPS, MIN_LEFT = 100, 1000
SKIP = ("gambl", "casino", "betting", "sportsbook", "forex", "trading", "trades", "funding", "adult", "crypto", "memecoin", "roblox")


def rank(campaigns: list[dict]) -> list[dict]:
    by = defaultdict(list)
    for c in campaigns:
        text = " ".join(str(c.get(k) or "") for k in ("title", "brand", "category")).lower()
        if (c.get("submissions") or 0) >= MIN_CLIPS and (c.get("budget_left") or 0) >= MIN_LEFT and not any(w in text for w in SKIP):
            by[c["brand"]].append(c)
    rows = [{"brand": b, "campaigns": len(cs), "clips_sent": sum(c["submissions"] for c in cs), "budget_left": round(sum(c["budget_left"] for c in cs)),
             "biggest": max(cs, key=lambda c: c["submissions"])["title"], "link": max(cs, key=lambda c: c["submissions"])["url"]} for b, cs in by.items()]
    # Both matter: clips are the work we take away, budget is the ability to pay for it.
    return sorted(rows, key=lambda r: -(r["clips_sent"] ** 0.5) * (r["budget_left"] ** 0.5))


if __name__ == "__main__":
    rows = rank(json.loads((Path(__file__).resolve().parents[1] / "data" / "campaigns.json").read_text(encoding="utf-8"))["campaigns"])
    with open(sys.argv[1], "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    print(len(rows), "brands and agencies")
