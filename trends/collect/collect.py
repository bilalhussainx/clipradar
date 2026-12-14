"""Trend collector: pulls what people are searching, asking and watching right now.

Every network call goes through Scrapling (Fetcher for plain pages and feeds,
StealthyFetcher for JavaScript-heavy pages). Each collector is independent and
best-effort: a failure is logged in the output instead of stopping the run.

Output: trends/out/<date>/raw.json
"""
import datetime as dt
import json
import pathlib
import re
import sys
import time
import traceback
import urllib.parse
import xml.etree.ElementTree as ET

import yaml
from scrapling.fetchers import Fetcher

ROOT = pathlib.Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "config.yaml").read_text())
TODAY = dt.datetime.utcnow().strftime("%Y-%m-%d")
OUT = ROOT / "out" / TODAY
OUT.mkdir(parents=True, exist_ok=True)

NS = {
    "ht": "https://trends.google.com/trending/rss",
    "atom": "http://www.w3.org/2005/Atom",
    "media": "http://search.yahoo.com/mrss/",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}
errors = []


def get(url, **kw):
    for attempt in range(3):
        try:
            r = Fetcher.get(url, stealthy_headers=True, timeout=25, **kw)
            if r.status == 200:
                return r
            if r.status in (403, 404):
                raise RuntimeError(f"HTTP {r.status}")
        except Exception as e:  # noqa: BLE001
            if attempt == 2:
                raise
        time.sleep(2 + attempt * 3)
    raise RuntimeError(f"failed {url}")


def xml_of(resp):
    return ET.fromstring(resp.body)


def collector(fn):
    def wrap():
        t = time.time()
        try:
            data = fn()
            print(f"[ok] {fn.__name__}: {len(data) if hasattr(data, '__len__') else '-'} items in {time.time()-t:.0f}s")
            return data
        except Exception as e:  # noqa: BLE001
            errors.append({"collector": fn.__name__, "error": repr(e)[:300]})
            print(f"[fail] {fn.__name__}: {e!r}", file=sys.stderr)
            traceback.print_exc()
            return []
    wrap.__name__ = fn.__name__
    return wrap


def parse_traffic(s):
    """'200K+' -> 200000"""
    if not s:
        return 0
    m = re.match(r"([\d.,]+)\s*([KMB]?)", s.replace(",", ""))
    if not m:
        return 0
    n = float(m.group(1))
    return int(n * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[m.group(2)])


@collector
def google_trending():
    """Google Trends 'Trending now' feed: what each country is searching today, with traffic."""
    rows = []
    for geo in CFG["geos"]:
        root = xml_of(get(f"https://trends.google.com/trending/rss?geo={geo}"))
        for it in root.iter("item"):
            news = []
            for n in it.findall("ht:news_item", NS):
                news.append({
                    "title": (n.findtext("ht:news_item_title", "", NS) or "").strip(),
                    "url": n.findtext("ht:news_item_url", "", NS),
                    "source": n.findtext("ht:news_item_source", "", NS),
                })
            rows.append({
                "geo": geo,
                "term": it.findtext("title", "").strip(),
                "traffic": parse_traffic(it.findtext("ht:approx_traffic", "", NS)),
                "started": it.findtext("pubDate", ""),
                "news": news,
            })
    return rows


@collector
def google_questions():
    """Google autocomplete: the questions people are typing right now for each seed."""
    rows = []
    for seed in CFG["question_seeds"]:
        for gl in ("us", "ca"):
            url = ("https://suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=" + gl +
                   "&q=" + urllib.parse.quote(seed))
            r = get(url)
            try:
                sugg = json.loads(r.body.decode("utf-8", "ignore"))[1]
            except Exception:  # noqa: BLE001
                sugg = []
            for rank, s in enumerate(sugg):
                rows.append({"seed": seed, "gl": gl, "rank": rank, "question": s})
            time.sleep(0.6)
    return rows


def resolve_channel(handle):
    r = get(f"https://www.youtube.com/@{handle}")
    html = r.body.decode("utf-8", "ignore")
    m = re.search(r'"(?:externalId|channelId)":"(UC[\w-]{22})"', html) or re.search(r"channel/(UC[\w-]{22})", html)
    return m.group(1) if m else None


@collector
def creator_uploads():
    """Latest uploads (title, views, date) from the creators in config via their public YouTube feeds."""
    rows = []
    cache_file = ROOT / "collect" / "channel_ids.json"
    cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    for h in CFG["creators"]:
        try:
            cid = cache.get(h) or resolve_channel(h)
            if not cid:
                errors.append({"collector": "creator_uploads", "error": f"no channel id for @{h}"})
                continue
            cache[h] = cid
            root = xml_of(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"))
            for e in root.findall("atom:entry", NS):
                stats = e.find("media:group/media:community/media:statistics", NS)
                rows.append({
                    "creator": h,
                    "title": e.findtext("atom:title", "", NS),
                    "video_id": e.findtext("yt:videoId", "", NS),
                    "url": f"https://www.youtube.com/watch?v={e.findtext('yt:videoId', '', NS)}",
                    "published": e.findtext("atom:published", "", NS),
                    "views": int(stats.get("views", 0)) if stats is not None else 0,
                })
        except Exception as ex:  # noqa: BLE001
            errors.append({"collector": "creator_uploads", "error": f"@{h}: {ex!r}"[:200]})
    cache_file.write_text(json.dumps(cache, indent=1, sort_keys=True))
    return rows


@collector
def reddit_top():
    rows = []
    for sub in CFG.get("subreddits", []):
        try:
            r = get(f"https://www.reddit.com/r/{sub}/top.json?t=day&limit=15")
            for c in r.json()["data"]["children"]:
                d = c["data"]
                rows.append({"sub": sub, "title": d["title"], "score": d["score"],
                             "comments": d["num_comments"], "url": d.get("url"),
                             "permalink": "https://www.reddit.com" + d["permalink"]})
        except Exception as ex:  # noqa: BLE001
            # Reddit often blocks datacenter IPs on JSON; fall back to the RSS feed (no scores).
            try:
                root = xml_of(get(f"https://www.reddit.com/r/{sub}/top/.rss?t=day&limit=15"))
                for e in root.findall("atom:entry", NS):
                    link = e.find("atom:link", NS)
                    rows.append({"sub": sub, "title": e.findtext("atom:title", "", NS), "score": None,
                                 "comments": None, "url": link.get("href") if link is not None else None})
            except Exception as ex2:  # noqa: BLE001
                errors.append({"collector": "reddit_top", "error": f"r/{sub}: {ex!r} / {ex2!r}"[:200]})
        time.sleep(1.5)
    return rows


@collector
def hacker_news():
    r = get("https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=40")
    return [{"title": h["title"], "points": h.get("points", 0), "comments": h.get("num_comments", 0),
             "url": h.get("url")} for h in r.json()["hits"]]


@collector
def wikipedia_top():
    """Most-read English Wikipedia articles yesterday: a clean proxy for mass attention."""
    d = dt.datetime.utcnow() - dt.timedelta(days=2)
    url = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{d:%Y/%m/%d}"
    arts = get(url).json()["items"][0]["articles"]
    skip = re.compile(r"^(Main_Page|Special:|Wikipedia:|File:|Portal:|Help:|Talk:|-$|XXX)")
    return [{"article": a["article"].replace("_", " "), "views": a["views"]}
            for a in arts if not skip.match(a["article"])][:60]


@collector
def crisis_news():
    """News volume and headlines per standing crisis theme (Google News, last 7 days)."""
    rows = []
    for theme in CFG["crisis_themes"]:
        q = urllib.parse.quote(f"{theme} when:7d")
        root = xml_of(get(f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"))
        items = list(root.iter("item"))
        rows.append({
            "theme": theme,
            "count_7d": len(items),
            "headlines": [{"title": i.findtext("title", ""), "url": i.findtext("link", ""),
                           "source": i.findtext("source", ""), "date": i.findtext("pubDate", ""),
                           "source_url": (i.find("source").get("url") if i.find("source") is not None else "")}
                          for i in items[:8]],
        })
        time.sleep(0.8)
    return rows


@collector
def steam_top():
    """Steam's most-played games (official charts API): which games' clips have a live audience."""
    ranks = get("https://api.steampowered.com/ISteamChartsService/GetMostPlayedGames/v1/").json()["response"]["ranks"][:25]
    rows = []
    for r in ranks:
        name = str(r["appid"])
        try:
            d = get(f"https://store.steampowered.com/api/appdetails?appids={r['appid']}&filters=basic").json()
            name = d[str(r["appid"])]["data"]["name"]
        except Exception:  # noqa: BLE001
            pass
        rows.append({"game": name, "rank": r["rank"], "current": r.get("peak_in_game", 0), "peak_today": r.get("peak_in_game", 0)})
        time.sleep(0.4)
    return rows


@collector
def tiktok_hashtags():
    """TikTok Creative Center trending hashtags via the Apify actor khadinakbar/tiktok-trending-hashtags-scraper.

    Runs only when the APIFY_TOKEN secret is set, and only once a day (later runs reuse tiktok.json),
    so cost stays inside Apify's free $5 monthly credit: CA + US, up to 30 hashtags each, merged across
    industry lists, at $0.002 per hashtag = about $0.12 a day, $3.60 a month.
    (clockworks/tiktok-trends-scraper returned 0 items on Dec 13: TikTok now shows ~3 public tags per list.)
    """
    import os
    cache = OUT / "tiktok.json"
    # Reuse any list fetched in the last 20 hours (runs are 12:22, 3:22, 7:22 PM Toronto; the UTC date
    # flips before the 7:22 PM run, so a per-date cache alone would fetch twice a day).
    now = dt.datetime.utcnow()
    for prev in sorted((ROOT / "out").glob("*/tiktok.json"), reverse=True)[:2]:
        try:
            old = json.loads(prev.read_text())
            when = dt.datetime.fromisoformat(old[0]["fetched_utc"]) if old and old[0].get("fetched_utc") else None
        except Exception:
            continue
        if old and (when is None and prev.parent.name == TODAY or when and now - when < dt.timedelta(hours=20)):
            print(f"[apify] reusing {len(old)} TikTok hashtags from {prev.parent.name}")
            if prev != cache:
                cache.write_text(prev.read_text())
            return old
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        return []
    url = "https://api.apify.com/v2/acts/khadinakbar~tiktok-trending-hashtags-scraper/run-sync-get-dataset-items?timeout=280"
    body = {"countries": ["CA", "US"], "timePeriod": "7", "industry": "All Industries",
            "allIndustryLists": True, "maxResults": 30}
    r = Fetcher.post(url, json=body, headers={"Authorization": f"Bearer {token}"}, timeout=320)
    if r.status not in (200, 201):
        raise RuntimeError(f"apify HTTP {r.status}")
    items = r.json()
    if isinstance(items, dict):
        items = items.get("items") or items.get("data") or [items]
    print(f"[apify] {len(items)} items; first: {json.dumps(items[0], ensure_ascii=False)[:500] if items else '-'}")
    rows = []
    for it in items:
        if not isinstance(it, dict):
            continue
        name = it.get("hashtag_name") or it.get("hashtag") or it.get("name") or it.get("hashtagName")
        if not name:
            continue
        rows.append({"region": it.get("country_code") or it.get("country") or "",
                     "hashtag": str(name).lstrip("#"), "rank": it.get("rank"),
                     "industry": it.get("industry_name") or it.get("industry"),
                     "views": it.get("video_views") or it.get("videoViews"),
                     "posts": it.get("post_count"), "stage": it.get("trend_stage"),
                     "text": str(name), "fetched_utc": now.isoformat(timespec="seconds")})
    if rows:
        cache.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    return rows


def main():
    raw = {"date": TODAY, "generated_utc": dt.datetime.utcnow().isoformat(timespec="seconds")}
    for fn in (google_trending, google_questions, creator_uploads, reddit_top, hacker_news,
               wikipedia_top, crisis_news, steam_top, tiktok_hashtags):
        raw[fn.__name__] = fn()
    raw["errors"] = errors
    (OUT / "raw.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False))
    print("wrote", OUT / "raw.json", "errors:", len(errors))


if __name__ == "__main__":
    main()
