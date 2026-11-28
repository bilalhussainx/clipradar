#!/usr/bin/env python3
"""Write today's social post drafts (X/Threads/TikTok caption) to data/social/<date>.md.
The marketing agent posts them; nothing here posts on its own."""
import json, os
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SITE_URL = os.environ.get("CLIPRADAR_SITE_URL", "")


def m(v):
    return "?" if v is None else (f"${v/1000:.1f}K" if v >= 1000 else f"${v:,.2f}")


def main():
    ranked = json.load(open(os.path.join(DATA, "ranked.json"), encoding="utf-8"))["campaigns"]
    live = [c for c in ranked if (c.get("budget_left") or 0) > 0]
    top = live[:5]
    total = sum(c.get("budget_left") or 0 for c in live)
    new24 = sum(1 for c in live if c["age_h"] < 24)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines = [f"# ClipRadar posts {day}", "",
             "## X / Threads", "",
             f"{m(total)} is sitting in {len(live)} live clipping campaigns right now. {new24} launched in the last 24h.",
             "", "Best ones by money left per clipper:"]
    for i, c in enumerate(top, 1):
        lines.append(f"{i}. {c.get('title') or 'Untitled'}: {m(c.get('rate_per_1k'))}/1K, {m(c.get('per_clipper_left'))} left per clipper")
    lines += ["", f"Full ranked list, free: {SITE_URL}", "",
              "## TikTok / Shorts caption", "",
              f"{len(live)} brands will pay you to post clips today. Here are the 5 with the most money left per clipper. Full list in bio. #clipping #sidehustle #contentrewards",
              ""]
    os.makedirs(os.path.join(DATA, "social"), exist_ok=True)
    open(os.path.join(DATA, "social", f"{day}.md"), "w", encoding="utf-8").write("\n".join(lines))


if __name__ == "__main__":
    main()
