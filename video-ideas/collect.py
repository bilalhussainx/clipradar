"""Step 1 of the video-idea workflow: what is taking off on TikTok, Instagram and YouTube right now.

YouTube search pages are read with Scrapling. TikTok and Instagram block that, so they go through
Apify, inside its free monthly credit: the run stops asking once the month's use reaches
apify_monthly_stop_usd. Every collector is best-effort and logs its own failure.

Output: video-ideas/out/<UTC date>/videos.json (every video, scored) and signals.md (readable).
"""
import datetime as dt
import json
import os
import pathlib
import re
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import yaml

ROOT = pathlib.Path(__file__).resolve().parent
CFG = yaml.safe_load((ROOT / "config.yaml").read_text())
NOW = dt.datetime.now(dt.timezone.utc)
API = "https://api.apify.com/v2"
problems = []


# ---------- small helpers ----------
def number(text):
    """'1.2M views' -> 1200000, '12,345' -> 12345, None -> None"""
    m = re.search(r"([\d.,]+)\s*([KMB]?)", str(text or ""), re.I)
    if not m or not re.search(r"\d", m.group(1)):
        return None
    unit = m.group(2).upper()
    digits = m.group(1) if unit else m.group(1).replace(".", "")
    return int(float(digits.replace(",", "")) * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[unit])


def hours_from_text(text):
    """'3 days ago' or '3d ago' -> 72.0"""
    m = re.search(r"(\d+)\s*(minute|min|hour|hr|h|day|d|week|wk|w|month|mo|year|yr|y|m)s?\b", str(text or ""), re.I)
    if not m:
        return None
    unit = m.group(2).lower()
    size = 730 if unit.startswith("mo") else {"m": 1 / 60, "h": 1, "d": 24, "w": 168, "y": 8760}[unit[0]]
    return int(m.group(1)) * size


def hours_since(iso):
    try:
        when = dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None
    return max(0.5, (NOW - when).total_seconds() / 3600)


def first_words(text, limit=220):
    return re.sub(r"\s+", " ", str(text or "")).strip()[:limit]


# ---------- YouTube, with Scrapling ----------
def walk(node, key):
    if isinstance(node, dict):
        if key in node:
            yield node[key]
        for v in node.values():
            yield from walk(v, key)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v, key)


def runs(node):
    if not isinstance(node, dict):
        return ""
    return node.get("simpleText") or "".join(r.get("text", "") for r in node.get("runs", []))


def parse_youtube(html, query):
    m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});\s*</script>", html, re.S)
    if not m:
        raise RuntimeError("no ytInitialData on the page")
    rows = []
    for v in walk(json.loads(m.group(1)), "videoRenderer"):
        # the spoken label reads "Title by Channel 12,345 views 3 days ago 58 seconds"; it fills in when a field is missing
        spoken = str((((v.get("title") or {}).get("accessibility") or {}).get("accessibilityData") or {}).get("label") or "")
        shown = re.findall(r"[\d.,]+[KMB]? views", spoken)
        aged = re.findall(r"\d+ (?:minute|hour|day|week|month|year)s? ago", spoken)
        rows.append({
            "platform": "youtube", "query": query, "url": f"https://www.youtube.com/watch?v={v.get('videoId')}",
            "text": first_words(runs(v.get("title"))), "author": runs(v.get("ownerText")),
            "views": number(runs(v.get("viewCountText"))) or number(runs(v.get("shortViewCountText"))) or number(shown[-1] if shown else None),
            "hours": hours_from_text(runs(v.get("publishedTimeText"))) or hours_from_text(aged[-1] if aged else None),
            "seconds": sum(int(p) * 60 ** i for i, p in enumerate(reversed(runs(v.get("lengthText")).split(":"))) if p.isdigit()) or None,
        })
        if len(rows) == 1 and not (rows[0]["views"] and rows[0]["hours"]):
            print("[youtube] no views or age on the first result:", {k: v.get(k) for k in ("viewCountText", "shortViewCountText", "publishedTimeText")}, spoken[:200], sorted(v))
    return rows


def youtube():
    from scrapling.fetchers import Fetcher
    c = CFG["youtube"]

    def one(q):
        # sp = uploaded this week, sorted by views
        url = "https://www.youtube.com/results?hl=en&gl=US&sp=CAMSBAgDEAE%253D&search_query=" + urllib.parse.quote(q)
        try:
            r = Fetcher.get(url, stealthy_headers=True, timeout=30, cookies={"SOCS": "CAI"})
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status}")
            found = parse_youtube(r.body.decode("utf-8", "ignore"), q)[: c["per_query"]]
            print(f"[youtube] {q}: {len(found)}")
            return found
        except Exception as e:  # noqa: BLE001
            problems.append(f"youtube '{q}': {e!r}"[:200])
            return []

    with ThreadPoolExecutor(3) as pool:
        return [row for rows in pool.map(one, c["queries"]) for row in rows]


# ---------- TikTok and Instagram, with Apify ----------
def apify(method, path, body=None, timeout=300):
    from scrapling.fetchers import Fetcher
    head = {"Authorization": f"Bearer {os.environ['APIFY_TOKEN']}"}
    if method == "GET":
        r = Fetcher.get(API + path, headers=head, timeout=60)
    else:
        r = Fetcher.post(API + path, json=body, headers=head, timeout=timeout)
    if r.status not in (200, 201):
        raise RuntimeError(f"Apify HTTP {r.status}: {r.body[:160]!r}")
    return r.json()


def spent():
    return float(apify("GET", "/users/me/limits")["data"]["current"]["monthlyUsageUsd"])


def run_actor(actor, body, cap):
    return apify("POST", f"/acts/{actor}/run-sync-get-dataset-items?timeout=240&maxTotalChargeUsd={cap}", body)


def tiktok():
    c = CFG["tiktok"]
    items = run_actor("deepmine~tiktok-search-api", {
        "keywords": c["queries"], "maxVideosPerKeyword": c["per_query"], "minPlays": c["min_views"],
        "postedAfter": f"{CFG['max_age_days']} days", "includeTranscripts": True, "transcriptLanguage": "en",
        "maxVideosPerAuthor": 3}, 0.10)
    print(f"[tiktok] {len(items)}")
    return [{"platform": "tiktok", "query": i.get("keyword"), "url": i.get("url"), "text": first_words(i.get("desc")),
             "language": i.get("captionLanguage"), "author": i.get("author"), "followers": i.get("followers"),
             "views": i.get("plays"), "likes": i.get("likes"), "comments": i.get("comments"), "shares": i.get("shares"),
             "saves": i.get("bookmarks"), "seconds": i.get("duration"), "hours": hours_since(i.get("createdAt")),
             "opening": first_words(i.get("transcript"), 260), "on_screen": first_words(i.get("onScreenText"), 160),
             "ai_label": bool(i.get("isAiGenerated"))} for i in items if i.get("url")]


def instagram():
    c = CFG["instagram"]

    def one(q):
        rows = []
        try:
            items = run_actor("memo23~instagram-reels-search-scraper", {
                "queries": [q], "maxResultsPerQuery": c["per_query"], "sortBy": "most_viewed", "englishOnly": True,
                "postedWithinDays": CFG["max_age_days"], "minimumViews": c["min_views"], "compact": True,
                "includeTranscript": True}, 0.03)
            print(f"[instagram] {q}: {len(items)}")
        except Exception as e:  # noqa: BLE001
            problems.append(f"instagram '{q}': {e!r}"[:200])
            return rows
        for i in items:
            rounded = bool(i.get("freePlanNote"))
            rows.append({"platform": "instagram", "query": q, "url": i.get("url"),
                         "text": "" if rounded else first_words(i.get("caption")),
                         "opening": "" if rounded else first_words(i.get("transcript"), 260),
                         "author": i.get("username"), "views": i.get("playCount"), "likes": i.get("likeCount"),
                         "comments": i.get("commentCount"), "shares": i.get("shareCount"), "seconds": i.get("videoDuration"),
                         "hours": hours_since(i.get("takenAt")), "rounded": rounded})
        return rows

    with ThreadPoolExecutor(4) as pool:
        return [row for rows in pool.map(one, c["queries"]) for row in rows]


# ---------- scoring ----------
def rank(values, v):
    """Share of the platform's videos this value beats, 0..1. Unknown counts as the middle."""
    known = [x for x in values if x is not None]
    if v is None or len(known) < 2:
        return 0.5
    return sum(x < v for x in known) / (len(known) - 1)


def score(rows):
    """Compare a video only with videos from the same platform, because view counts are not comparable across them.
    45 speed (views an hour), 25 shares per 1,000 views, 20 views against followers, 10 comments per 1,000 views."""
    for r in rows:
        v, h = r.get("views"), r.get("hours")
        r["per_hour"] = round(v / max(h, 6)) if v and h else None      # under 6 hours old is too noisy to trust
        r["shares_per_1k"] = round(1000 * r["shares"] / v, 1) if v and r.get("shares") is not None else None
        r["comments_per_1k"] = round(1000 * r["comments"] / v, 1) if v and r.get("comments") is not None else None
        r["reach_x"] = round(v / max(r["followers"], 1000), 2) if v and r.get("followers") is not None else None
    for p in {r["platform"] for r in rows}:
        same = [r for r in rows if r["platform"] == p]
        for r in same:
            part = {k: rank([x.get(k) for x in same], r.get(k)) for k in ("per_hour", "shares_per_1k", "reach_x", "comments_per_1k")}
            r["score"] = round(45 * part["per_hour"] + 25 * part["shares_per_1k"] + 20 * part["reach_x"] + 10 * part["comments_per_1k"], 1)
    return sorted(rows, key=lambda r: -r["score"])


def clean(rows):
    out, seen = [], set()
    for r in rows:
        floor = CFG[r["platform"]]["min_views"]
        if r["url"] in seen or not r.get("views") or r["views"] < floor or not r.get("hours") or r["hours"] > CFG["max_age_days"] * 24:
            continue
        if r.get("language") not in (None, "", "en", "un"):
            continue
        seen.add(r["url"])
        out.append(r)
    return out


def report(rows, note):
    L = [f"# What is taking off, {NOW:%Y-%m-%d %H:%M} UTC", "", note, ""]
    for p in ("tiktok", "instagram", "youtube"):
        same = [r for r in rows if r["platform"] == p]
        L += [f"## {p} ({len(same)} videos)", "", "| Score | Views | Age h | Views/h | Shares/1k | Views/followers | Search | Video |", "|---|---|---|---|---|---|---|---|"]
        for r in same[:30]:
            words = (r["text"] or "(caption hidden on the free plan)").replace("|", "/")[:130]
            L.append(f"| {r['score']} | {r['views']:,} | {r['hours']:.0f} | {r['per_hour'] or 0:,} | {r['shares_per_1k'] if r['shares_per_1k'] is not None else '-'} | "
                     f"{r['reach_x'] if r['reach_x'] is not None else '-'} | {r['query']} | [{words}]({r['url']}) by {r['author']} |")
        L.append("")
    if problems:
        L += ["## Problems this run", ""] + [f"- {p}" for p in problems]
    return "\n".join(L) + "\n"


def main():
    rows, note = youtube(), ""
    out = ROOT / "out" / f"{NOW:%Y-%m-%d}"
    if "youtube only" in (ROOT / "poke").read_text() and (out / "videos.json").exists():
        old = json.loads((out / "videos.json").read_text())
        rows += [r for r in old["videos"] if r["platform"] != "youtube"]
        note = "TikTok and Instagram kept from the earlier run today. " + old["note"]
    elif not os.environ.get("APIFY_TOKEN"):
        note = "TikTok and Instagram were skipped: APIFY_TOKEN is not set."
    else:
        for collector in (tiktok, instagram):
            try:
                used = spent()
                if used >= CFG["apify_monthly_stop_usd"]:
                    note += f"{collector.__name__} skipped: ${used:.2f} of Apify's free $5 is used this month. "
                    continue
                rows += collector()
            except Exception as e:  # noqa: BLE001
                problems.append(f"{collector.__name__}: {e!r}"[:300])
        try:
            note += f"Apify use this month: ${spent():.2f} of the free $5."
        except Exception as e:  # noqa: BLE001
            problems.append(f"apify limits: {e!r}"[:200])
    rows = score(clean(rows))
    out.mkdir(parents=True, exist_ok=True)
    (out / "videos.json").write_text(json.dumps({"generated_utc": NOW.isoformat(timespec="seconds"), "note": note, "problems": problems, "videos": rows}, indent=1, ensure_ascii=False))
    (out / "signals.md").write_text(report(rows, note))
    counts = {p: sum(r["platform"] == p for r in rows) for p in ("tiktok", "instagram", "youtube")}
    print("kept", counts, note, *problems, sep="\n")
    if not rows:
        sys.exit("nothing collected")


if __name__ == "__main__":
    main()
