"""clip-desk: sorts the clips sent to a paid clipping campaign before a person decides on them.

For each clip it checks the campaign's written rules, looks for signs of bought views, works out the pay,
and suggests one of: approve, reject, flag, check, wait. It never approves, rejects or pays anything itself.

    python clip-desk/desk.py review --campaign campaigns/x.json --clips clips.json --out out/x
    python clip-desk/desk.py learn  --queue out/x.json --decisions decisions.csv --log log.jsonl

clips.json is the output of the Apify actor benthepythondev/clip-campaign-tracker, or any list with the same
field names. `fetch` calls that actor when APIFY_TOKEN is set.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import statistics
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ACTOR = "benthepythondev~clip-campaign-tracker"
REVIEW_DAYS = 7  # Content Rewards gives a brand 7 days to decide on a clip
SPIKE = 10  # times the account's usual views
MIN_VIEWS_FOR_RATIO = 1000  # like rates on fewer views mean nothing
LOW_LIKE_RATE = 0.002


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("\u2019", "'")).strip().lower()


def when(s: str | None) -> datetime | None:
    if not s:
        return None
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def has_tag(caption: str, tag: str) -> bool:
    """A hashtag or @handle must match whole: #ad is not found in #adventure."""
    return re.search(r"(?<!\w)" + re.escape(norm(tag)) + r"(?!\w)", norm(caption)) is not None


def has_phrase(caption: str, phrase: str) -> bool:
    return has_tag(caption, phrase) if phrase[:1] in "#@" else norm(phrase) in norm(caption)


def check_rules(clip: dict, camp: dict) -> tuple[list[dict], list[str]]:
    """Returns (broken rules, things a person has to look at)."""
    broken, by_hand = [], list(camp.get("check_by_hand", []))
    platform, caption = clip.get("platform"), clip.get("caption") or ""
    if camp.get("platforms") and platform not in camp["platforms"]:
        broken.append({"rule": "platform", "reason": f"This campaign pays on {', '.join(camp['platforms'])}, not on {platform}."})

    needs = [([p], p) for p in camp.get("caption_must_include", [])]
    needs += [(any_of, " or ".join(any_of)) for any_of in camp.get("caption_must_include_any", [])]
    missing = [label for options, label in needs if not any(has_phrase(caption, o) for o in options)]
    if missing and (platform == "youtube" or not caption):
        # Only the title of a YouTube video is read, so a missing phrase may still be in its description.
        by_hand.append("Caption text was not readable here. Look for: " + "; ".join(missing))
    else:
        broken += [{"rule": "caption: " + m, "reason": f"The brief asks for \u201c{m}\u201d in the caption, and it is missing."} for m in missing]

    need = camp.get("proof_over_views")
    if need and (clip.get("views") or 0) >= need and not clip.get("proof"):
        by_hand.append(f"Over {need:,} views, so ask for a screen recording of the post's analytics.")

    posted, starts, ends = when(clip.get("postedAt")), when(camp.get("starts")), when(camp.get("ends"))
    if posted and starts and posted < starts:
        broken.append({"rule": "dates", "reason": f"Posted {posted:%b %d}, before the campaign opened on {starts:%b %d}."})
    if posted and ends and posted > ends:
        broken.append({"rule": "dates", "reason": f"Posted {posted:%b %d}, after the campaign closed on {ends:%b %d}."})
    return broken, by_hand


def view_signs(clip: dict) -> list[str]:
    """Reasons to look twice at the views. These are hints for a person, never proof."""
    signs, views, likes, usual = [], clip.get("views") or 0, clip.get("likes"), clip.get("accountMedianViews")
    if views >= MIN_VIEWS_FOR_RATIO and likes is not None and likes / views < LOW_LIKE_RATE:
        signs.append(f"{views:,} views but only {likes:,} likes")
    if usual and views >= MIN_VIEWS_FOR_RATIO and views >= SPIKE * usual:
        signs.append(f"{views:,} views, against about {usual:,} on this account's other clips")
    if (clip.get("viewsGained") or 0) < 0:
        signs.append("the view count went down since the last check")
    if (clip.get("viewsGained") or 0) >= MIN_VIEWS_FOR_RATIO and clip.get("likesGained") == 0:
        signs.append(f"{clip['viewsGained']:,} new views without one new like")
    return signs


def pay(clip: dict, camp: dict) -> float:
    gross = (clip.get("views") or 0) / 1000 * camp["rate_per_1k"]
    if gross < camp.get("min_payout", 0):
        return 0.0
    return round(min(gross, camp.get("max_payout") or gross), 2)


def judge(clip: dict, camp: dict, now: datetime) -> dict:
    broken, by_hand = check_rules(clip, camp)
    signs, money = view_signs(clip), pay(clip, camp)
    if clip.get("views") is None:
        verdict, why = "check", ["The clip could not be read. It may be deleted or private."]
    elif broken:
        verdict, why = "reject", [b["reason"] for b in broken]
    elif len(signs) >= 2:
        verdict, why = "flag", signs
    elif signs or by_hand:
        verdict, why = "check", signs + by_hand
    elif not money:
        verdict, why = "wait", ["No rule is broken, but it has not reached the smallest payout yet."]
    else:
        verdict, why = "approve", ["Every written rule that can be read is met and the views look normal."]
    sent = when(clip.get("submittedAt")) or when(clip.get("postedAt"))
    left = None if not sent else REVIEW_DAYS - (now - sent).days
    return {"url": clip.get("url") or clip.get("inputUrl"), "platform": clip.get("platform"), "author": clip.get("author"),
            "views": clip.get("views"), "likes": clip.get("likes"), "suggest": verdict, "why": why,
            "rules": [b["rule"] for b in broken], "signs": signs, "pay_if_approved": money, "review_days_left": left}


ORDER = {"flag": 0, "reject": 1, "check": 2, "approve": 3, "wait": 4}


def review(clips: list[dict], camp: dict, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    rows, seen = [], set()
    for c in clips:
        key = c.get("clipKey") or c.get("url") or c.get("inputUrl")
        if key in seen:
            continue
        seen.add(key)
        c = {**c, "platform": c.get("platform") or platform_of(key)}
        rows.append(judge(c, camp, now))
    rows.sort(key=lambda r: (ORDER[r["suggest"]], -(r["pay_if_approved"] or 0)))
    n = {k: sum(r["suggest"] == k for r in rows) for k in ORDER}
    views = [r["views"] for r in rows if r["views"] is not None]
    broken = {}
    for r in rows:
        for rule in r["rules"]:
            broken[rule] = broken.get(rule, 0) + 1
    return {"campaign": camp["name"], "made": now.isoformat(timespec="seconds"), "clips": len(rows), "suggested": n,
            "views": sum(views), "median_views": statistics.median(views) if views else None,
            "pay_if_approved": round(sum(r["pay_if_approved"] for r in rows if r["suggest"] == "approve"), 2),
            "pay_held_back": round(sum(r["pay_if_approved"] for r in rows if r["suggest"] in ("flag", "reject")), 2),
            "rules_most_broken": sorted(broken.items(), key=lambda x: -x[1]), "queue": rows}


def platform_of(url: str) -> str | None:
    for host, name in (("tiktok.", "tiktok"), ("instagram.", "instagram"), ("youtu", "youtube"), ("x.com", "x"), ("twitter.", "x")):
        if host in (url or ""):
            return name
    return None


def cell(s: str) -> str:
    """Names and captions are written by strangers: keep them from breaking the table."""
    return re.sub(r"[\r\n]+", " ", str(s or "")).replace("|", "/").replace("<", "&lt;")


def to_markdown(r: dict) -> str:
    n = r["suggested"]
    out = [f"# Clips to decide on: {cell(r['campaign'])}", "",
           f"{r['clips']} clips, {r['views']:,} views. Suggested: {n['approve']} approve, {n['reject']} reject, {n['flag']} flag, "
           f"{n['check']} need a look, {n['wait']} too early.", "",
           f"Approving the suggested clips costs ${r['pay_if_approved']:,.2f} at today's views. "
           f"Rejected and flagged clips would have cost ${r['pay_held_back']:,.2f}.", ""]
    if r["rules_most_broken"]:
        out += ["Most broken rules: " + "; ".join(f"{cell(k)} ({v})" for k, v in r["rules_most_broken"][:5]) + ".", ""]
    out += ["| Suggest | Clip | Views | Pay | Days left | Why |", "|---|---|---|---|---|---|"]
    for q in r["queue"]:
        left = q["review_days_left"]
        out.append(f"| {q['suggest']} | [{q['platform']}, {cell(q['author'])}]({q['url']}) | {q['views'] if q['views'] is not None else 'unknown'} | "
                   f"${q['pay_if_approved']:.2f} | {'late' if left is not None and left < 0 else left} | {cell(' '.join(q['why']))} |")
    return "\n".join(out) + "\n"


def learn(queue: dict, decisions: list[dict], log: Path) -> dict:
    """Compares suggestions with what a person decided, so rules that are often overruled get noticed."""
    final = {d["url"].strip(): d["decision"].strip().lower() for d in decisions if d.get("decision")}
    known = set()
    if log.exists():
        known = {(x["campaign"], x["url"]) for x in map(json.loads, log.read_text().splitlines())}
    with log.open("a") as f:
        for q in queue["queue"]:
            if q["url"] in final and (queue["campaign"], q["url"]) not in known:
                f.write(json.dumps({"campaign": queue["campaign"], "url": q["url"], "suggest": q["suggest"], "decided": final[q["url"]],
                                    "rules": q["rules"], "signs": len(q["signs"]), "made": queue["made"]}) + "\n")
    rows = [json.loads(x) for x in log.read_text().splitlines()]
    sure = [x for x in rows if x["suggest"] in ("approve", "reject")]
    agree = sum(x["suggest"] == x["decided"] for x in sure)
    overruled = {}
    for x in sure:
        if x["suggest"] == "reject" and x["decided"] == "approve":
            for rule in x["rules"]:
                overruled[rule] = overruled.get(rule, 0) + 1
    return {"decided": len(rows), "clear_suggestions": len(sure), "agreed": agree,
            "wrong_approvals": sum(x["suggest"] == "approve" and x["decided"] != "approve" for x in sure), "overruled_rules": overruled}


def fetch(urls: list[str], name: str) -> list[dict]:
    """Reads public numbers through Apify, 20 clips a run, at most $0.10 a run."""
    out = []
    for i in range(0, len(urls), 20):
        body = json.dumps({"clipUrls": urls[i:i + 20], "campaignName": name}).encode()
        req = urllib.request.Request(
            f"https://api.apify.com/v2/acts/{ACTOR}/run-sync-get-dataset-items?maxTotalChargeUsd=0.1&clean=true", data=body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {os.environ['APIFY_TOKEN']}"})
        with urllib.request.urlopen(req, timeout=300) as res:
            out += json.load(res)
    got = {c.get("inputUrl") for c in out}
    return out + [{"inputUrl": u, "url": u, "views": None} for u in urls if u not in got]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("fetch"); a.add_argument("--urls", required=True); a.add_argument("--name", required=True); a.add_argument("--out", required=True)
    a = sub.add_parser("review"); a.add_argument("--campaign", required=True); a.add_argument("--clips", required=True); a.add_argument("--out", required=True)
    a.add_argument("--now", help="ISO time to judge at, for tests")
    a = sub.add_parser("learn"); a.add_argument("--queue", required=True); a.add_argument("--decisions", required=True); a.add_argument("--log", required=True)
    o = p.parse_args()
    if o.cmd == "fetch":
        if not os.environ.get("APIFY_TOKEN"):
            sys.exit("APIFY_TOKEN is not set")
        urls = [u.strip() for u in Path(o.urls).read_text().splitlines() if u.strip()]
        Path(o.out).write_text(json.dumps(fetch(urls, o.name), indent=1))
    elif o.cmd == "review":
        r = review(json.loads(Path(o.clips).read_text()), json.loads(Path(o.campaign).read_text()), when(o.now))
        Path(o.out).parent.mkdir(parents=True, exist_ok=True)
        Path(o.out + ".json").write_text(json.dumps(r, indent=1))
        Path(o.out + ".md").write_text(to_markdown(r))
        print(to_markdown(r).split("\n| Suggest")[0])
    else:
        with open(o.decisions, newline="") as f:
            print(json.dumps(learn(json.loads(Path(o.queue).read_text()), list(csv.DictReader(f)), Path(o.log)), indent=1))


if __name__ == "__main__":
    main()
