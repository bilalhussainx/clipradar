"""Outlier desk: for each client niche, find the videos that beat their own creator's normal.

    python outlier-desk/desk.py              every desk in desks/
    python outlier-desk/desk.py <id>         one desk
    python outlier-desk/desk.py --only=youtube     collect one platform, keep the others from the last run
    python outlier-desk/desk.py --relearn    learn again from the saved videos, collecting nothing

A video with 400,000 views is ordinary for one account and a breakout for another, so every video is
compared only with the median of the same account's other recent videos. YouTube is read with Scrapling;
TikTok and Instagram go through Apify inside its free monthly credit (same stop as video-ideas).
Output: out/<id>.json, read by the desk page, and out/<id>.md.
"""
import datetime as dt
import json
import os
import pathlib
import re
import statistics as st
import sys
from concurrent.futures import ThreadPoolExecutor

import yaml

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "video-ideas"))
import collect as base  # noqa: E402  (Apify, number and age helpers)
import learn  # noqa: E402

NOW = base.NOW
PER_ACCOUNT = 30          # newest videos read per account
TIKTOK_PER_ACCOUNT = 20   # TikTok rows cost ten times more than Instagram ones
MIN_FOR_NORMAL = 8        # an account needs this many settled videos before "normal" means anything
SETTLED_HOURS = 72        # younger videos are still collecting views: shown, but not used as normal
MAX_AGE_DAYS = 365
OUTLIER = 2.0
TRANSCRIPTS = 8           # Instagram transcripts bought per desk, only for the top outliers
problems = []


def row(platform, account, url, text, views, posted, **more):
    hours = base.hours_since(posted) if posted else None
    return {"platform": platform, "account": account, "url": url, "text": base.first_words(text, 400), "views": views,
            "posted": posted, "hours": round(hours) if hours else None, **more}


# ---------- collectors ----------
def instagram(names):
    items = base.run_actor("hpix~ig-reels-scraper", {
        "profiles": names, "target": "reels_only", "reels_count": PER_ACCOUNT, "skip_pinned": True, "include_raw_data": False,
        "importantProperties": ["is_pinned", "duration", "play_count"]}, 0.15)
    rows = []
    for i in items:
        owner, asked = str(i.get("owner_username") or "").lower(), str(i.get("input") or "").lower().strip("@")
        if not i.get("post_url") or owner != asked:     # a collab sits on a bigger account's audience: not this creator's normal
            continue
        if i.get("is_pinned"):
            continue
        rows.append(row("instagram", owner, i["post_url"], i.get("caption"), i.get("play_count"), i.get("taken_at_formatted"),
                        seconds=i.get("duration"), likes=i.get("like_count"), comments=i.get("comment_count")))
    return rows


def tiktok(names):
    items = base.run_actor("clockworks~tiktok-profile-scraper", {
        "profiles": names, "resultsPerPage": TIKTOK_PER_ACCOUNT, "profileScrapeSections": ["videos"], "excludePinnedPosts": True}, 0.30)
    rows = []
    for i in items:
        who, vid = i.get("authorMeta") or {}, i.get("videoMeta") or {}
        if not i.get("webVideoUrl") or not who.get("name"):
            problems.append(f"tiktok {i.get('input') or ''}: {i.get('error') or i.get('note') or 'no video in the row'}"[:160])
            continue
        if i.get("isPinned") or i.get("isSlideshow"):
            continue
        subs = [x.get("downloadLink") or x.get("tiktokLink") for x in vid.get("subtitleLinks") or []]
        rows.append(row("tiktok", who["name"].lower(), i["webVideoUrl"], i.get("text"), i.get("playCount"), i.get("createTimeISO"),
                        seconds=vid.get("duration"), likes=i.get("diggCount"), comments=i.get("commentCount"), shares=i.get("shareCount"),
                        saves=i.get("collectCount"), followers=who.get("fans"), subtitles=next((x for x in subs if x), None)))
    return rows


def youtube(names):
    from scrapling.fetchers import Fetcher

    def one(name):
        try:
            r = Fetcher.get(f"https://www.youtube.com/{name}/shorts?hl=en&gl=US", stealthy_headers=True, timeout=30, cookies={"SOCS": "CAI"})
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status}")
            return parse_shorts(r.body.decode("utf-8", "ignore"), name)
        except Exception as e:  # noqa: BLE001
            problems.append(f"youtube {name}: {e!r}"[:700])
            return []

    with ThreadPoolExecutor(3) as pool:
        return [x for rows in pool.map(one, names) for x in rows]


def parse_shorts(html, name):
    """The Shorts tab gives titles and views, newest first, but no dates."""
    m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});\s*</script>", html, re.S)
    if not m:
        raise RuntimeError("no ytInitialData on the page")
    rows, sample = [], ""
    for v in base.walk(json.loads(m.group(1)), "shortsLockupViewModel"):
        meta, spoken = v.get("overlayMetadata") or {}, str(v.get("accessibilityText") or "")
        said = re.search(r"^(.*), ([\d.,]+)( thousand| million| billion|[KMB])? views", spoken, re.S)
        vid = next(base.walk(v.get("onTap") or {}, "videoId"), None) or str(v.get("entityId") or "").removeprefix("shorts-shelf-item-")
        views = base.number((meta.get("secondaryText") or {}).get("content"))
        if views is None and said:
            views = base.number(said.group(2) + {"t": "K"}.get((said.group(3) or "").strip()[:1], (said.group(3) or "").strip()[:1]))
        title = (meta.get("primaryText") or {}).get("content") or (said.group(1) if said else "")
        if vid and views is not None:
            rows.append(row("youtube", name.lstrip("@").lower(), f"https://www.youtube.com/shorts/{vid}", title, views, None, place=len(rows)))
        else:
            sample = sample or json.dumps(v)[:600]
    if not rows:
        raise RuntimeError(f"no readable Shorts on the tab {sample}")
    return rows[:48]


# ---------- normal and outliers ----------
def settled(v):
    return v["hours"] >= SETTLED_HOURS if v.get("hours") is not None else v.get("place", 0) >= 4


def compare(rows, floor):
    """Adds base (the account's normal) and x (times normal) to each video; drops accounts too small or too quiet to judge."""
    seen, accounts, out = set(), {}, []
    for v in rows:
        if v["url"] in seen or not v.get("views") or (v.get("hours") or 0) > MAX_AGE_DAYS * 24:
            continue
        seen.add(v["url"])
        accounts.setdefault((v["platform"], v["account"]), []).append(v)
    table = []
    for (p, a), vs in sorted(accounts.items()):
        ready = [v for v in vs if settled(v)]
        normal = st.median(v["views"] for v in ready) if ready else 0
        why = f"only {len(ready)} settled videos" if len(ready) < MIN_FOR_NORMAL else f"normal is {normal:,.0f} views" if normal < floor else ""
        table.append({"platform": p, "account": a, "videos": len(vs), "normal": round(normal), "used": not why, "why": why})
        if why:
            problems.append(f"{p} {a} left out: {why}")
            continue
        for v in vs:
            others = [o["views"] for o in ready if o is not v]      # a breakout must not raise the bar it is measured against
            v["base"] = st.median(others)
            v["x"] = round(v["views"] / max(v["base"], 1), 2)
            v["running"] = not settled(v)
            out.append(v)
    return sorted(out, key=lambda v: -v["x"]), table


def add_words(videos, only=None):
    """The opening words of the top outliers: TikTok's own captions for free, Instagram from a paid transcript with a cap."""
    from scrapling.fetchers import Fetcher
    top = [v for v in videos if v["x"] >= OUTLIER and not v.get("transcript")]
    for v in [v for v in top if v["platform"] == "tiktok" and v.get("subtitles")][:15]:
        try:
            r = Fetcher.get(v["subtitles"], timeout=20)
            lines = [x.strip() for x in r.body.decode("utf-8", "ignore").splitlines() if x.strip() and "-->" not in x and not x.strip().isdigit() and not x.startswith("WEBVTT")]
            v["opening"], v["transcript"] = base.first_words(" ".join(lines), 260), base.first_words(" ".join(lines), 1800)
        except Exception as e:  # noqa: BLE001
            problems.append(f"tiktok captions: {e!r}"[:140])
    reels = [v for v in top if v["platform"] == "instagram"][:TRANSCRIPTS] if only in (None, "instagram") else []
    if reels:
        try:
            got = base.run_actor("steadyfetch~instagram-reel-transcript-scraper", {"reelUrls": [v["url"] for v in reels], "includeOnScreenText": False, "maxRunSeconds": 230}, 0.13)
            by_code = {}
            for i in got:
                code = re.search(r"/(?:p|reel)/([\w-]+)", json.dumps(i))
                if i.get("transcript") and code:
                    by_code[code.group(1)] = i
            for v in reels:
                i = by_code.get(re.search(r"/(?:p|reel)/([\w-]+)", v["url"]).group(1))
                if i:
                    v["opening"], v["transcript"] = base.first_words(i["transcript"], 260), base.first_words(i["transcript"], 1800)
            print(f"[transcripts] {len(by_code)} of {len(reels)}")
        except Exception as e:  # noqa: BLE001
            problems.append(f"instagram transcripts: {e!r}"[:200])


# ---------- one desk ----------
def run(path, only=None):
    cfg, rows, note = yaml.safe_load(path.read_text()), [], ""
    problems.clear()
    saved = ROOT / "out" / f"{path.stem}.json"
    if only and saved.exists():
        old = json.loads(saved.read_text())
        rows += [{k: x for k, x in v.items() if k not in ("base", "x", "running", "choices")} for v in old["videos"] if v["platform"] != only]
        problems.extend(p for p in old["problems"] if not p.startswith(only))
    for name, collector in (("youtube", youtube), ("tiktok", tiktok), ("instagram", instagram)):
        names = (cfg["accounts"] or {}).get(name) or []
        if not names or (only and name != only):
            continue
        try:
            if name != "youtube":
                if not os.environ.get("APIFY_TOKEN"):
                    raise RuntimeError("APIFY_TOKEN is not set")
                if base.spent() >= base.CFG["apify_monthly_stop_usd"]:
                    raise RuntimeError("Apify's free credit for the month is used up")
            got = collector(names)
            print(f"[{path.stem}] {name}: {len(got)} videos")
            rows += got
        except Exception as e:  # noqa: BLE001
            problems.append(f"{name}: {e!r}"[:250])
    videos, accounts = compare(rows, cfg.get("min_typical_views", 0))
    if os.environ.get("APIFY_TOKEN"):
        add_words(videos, only)
        try:
            note = f"Apify use this month: ${base.spent():.2f} of the free $5."
        except Exception as e:  # noqa: BLE001
            problems.append(repr(e)[:120])
    for v in videos:
        v.pop("subtitles", None)
    return save({"desk": path.stem, "name": cfg["name"], "who": cfg["who"], "language": cfg["language"], "claims": cfg.get("claims", "none"),
                 "generated_utc": NOW.isoformat(timespec="seconds"), "note": note, "problems": list(problems), "accounts": accounts, "videos": videos})


def save(out):
    """Learns from the videos and writes the desk. The spoken words exist only for winners, so lessons use the caption or title every video has."""
    plain = [{k: x for k, x in v.items() if k != "opening"} for v in out["videos"] if not v["running"]]
    for v in out["videos"]:
        v["choices"] = learn.tags({k: x for k, x in v.items() if k != "opening"})
    lessons = learn.learn(plain)
    out.update(lessons=lessons, backtest=learn.backtest(plain), mix=learn.next_mix(lessons))
    (ROOT / "out").mkdir(exist_ok=True)
    (ROOT / "out" / f"{out['desk']}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    (ROOT / "out" / f"{out['desk']}.md").write_text(report(out))
    print(json.dumps({"desk": out["desk"], "judged": len(out["videos"]), "outliers": sum(v["x"] >= OUTLIER for v in out["videos"]),
                      "backtest": out["backtest"], "problems": out["problems"], "note": out["note"]}, ensure_ascii=False, indent=1))
    return len(out["videos"])


def report(d):
    L = [f"# {d['name']}", "", f"Checked {d['generated_utc']}. {d['note']}", "", "| Times normal | Views | Normal | Age days | Video |", "|---|---|---|---|---|"]
    for v in [v for v in d["videos"] if v["x"] >= OUTLIER][:40]:
        words = (v.get("opening") or v["text"] or "(no caption)").replace("|", "/")[:120]
        L.append(f"| {v['x']}x | {v['views']:,} | {v['base']:,.0f} | {round(v['hours'] / 24) if v['hours'] else '-'} | {v['platform']}: [{words}]({v['url']}) by {v['account']} |")
    L += ["", "## What the niche's own numbers say", "", f"Test on newer videos: {json.dumps(d['backtest'])}", ""]
    for p, ls in d["lessons"].items():
        for k, x in sorted(ls.items(), key=lambda kv: -kv[1]["effect"]):
            if x["verdict"] in ("do more", "do less"):
                L.append(f"- {p}: {x['verdict']}: {k} ({x['times']}x, {x['videos']} videos, {x['accounts']} accounts)")
    return "\n".join(L + ["", "## Left out or failed", ""] + [f"- {p}" for p in d["problems"]]) + "\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["--relearn"]:
        for saved in sorted((ROOT / "out").glob("*.json")):
            save(json.loads(saved.read_text()))
        sys.exit()
    single = next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--only=")), None)
    wanted = [a for a in sys.argv[1:] if not a.startswith("--")]
    desks = [p for p in sorted((ROOT / "desks").glob("*.yaml")) if not wanted or p.stem in wanted]
    if not desks:
        sys.exit("no such desk")
    if not sum([run(p, single) for p in desks]):
        sys.exit("nothing collected")
