"""Scores today's raw trend data into a ranked topic board and a source evaluation.

Reads trends/out/<date>/raw.json, writes topics.json and report.md next to it,
and appends per-domain source quality to trends/out/sources.csv (history).

Topic score (0-100) =
  35 * attention   (Google traffic, log-scaled, summed across countries)
  25 * breadth     (how many countries and how many other sources mention it)
  30 * niche fit   (overlap with Big Ideas Clips core/adjacent terms)
  10 * source quality (best evidence page found by the Scrapling source check)
"""
import csv
import datetime as dt
import json
import math
import pathlib
import re
import sys
import urllib.parse
from collections import defaultdict

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "config.yaml").read_text())
day = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.utcnow().strftime("%Y-%m-%d")
OUT = ROOT / "out" / day
raw = json.loads((OUT / "raw.json").read_text())

STOP = set("the a an of to in on for and or is are was be with at by from as how why what will can it this that you your vs new".split())


def toks(s):
    return {w for w in re.findall(r"[a-z0-9']+", (s or "").lower()) if w not in STOP and len(w) > 2}


def niche_fit(text):
    t = " " + (text or "").lower() + " "
    core = sum(1 for w in CFG["niche_terms"]["core"] if re.search(rf"\b{re.escape(str(w))}\b", t))
    adj = sum(1 for w in CFG["niche_terms"]["adjacent"] if re.search(rf"\b{re.escape(str(w))}\b", t))
    return min(1.0, core * 0.45 + adj * 0.2)


def domain(url):
    try:
        d = urllib.parse.urlparse(url).netloc.lower()
        return d[4:] if d.startswith("www.") else d
    except Exception:  # noqa: BLE001
        return ""


TIERS = {d: int(t) for t, ds in CFG["source_tiers"].items() for d in ds}


def tier(url):
    d = domain(url)
    for k, v in TIERS.items():
        if d == k or d.endswith("." + k):
            return v
    return 3


# ---------- corpus of every other headline, for cross-source support ----------
corpus = []
corpus += [("reddit", r["title"]) for r in raw.get("reddit_top", [])]
corpus += [("hn", r["title"]) for r in raw.get("hacker_news", [])]
corpus += [("wikipedia", r["article"]) for r in raw.get("wikipedia_top", [])]
corpus += [("youtube", r["title"]) for r in raw.get("creator_uploads", [])]
corpus += [("questions", r["question"]) for r in raw.get("google_questions", [])]
corpus += [("tiktok", r["hashtag"]) for r in raw.get("tiktok_hashtags", [])]
corpus_toks = [(src, toks(t)) for src, t in corpus]


def support(term):
    tt = toks(term)
    if not tt:
        return set()
    need = 1 if len(tt) == 1 else 2
    return {src for src, ct in corpus_toks if len(tt & ct) >= need}


# ---------- 1. Google trending terms merged across countries ----------
topics = {}
for r in raw.get("google_trending", []):
    key = r["term"].lower().strip()
    t = topics.setdefault(key, {"topic": r["term"], "kind": "google_trend", "geos": set(), "traffic": 0,
                                "news": [], "text": r["term"]})
    t["geos"].add(r["geo"])
    t["traffic"] += r["traffic"]
    t["news"] += r["news"]
    t["text"] += " " + " ".join(n["title"] for n in r["news"])

# ---------- 2. standing crisis themes ----------
for c in raw.get("crisis_news", []):
    topics["theme:" + c["theme"]] = {
        "topic": c["theme"], "kind": "crisis_theme", "geos": {"news"}, "traffic": c["count_7d"] * 2000,
        "news": [{"title": h["title"], "url": h["url"], "source": h["source"], "source_url": h.get("source_url", "")}
                 for h in c["headlines"]],
        "text": c["theme"] + " " + " ".join(h["title"] for h in c["headlines"]),
    }

max_traffic = max([t["traffic"] for t in topics.values()] + [1])
for t in topics.values():
    sup = support(t["topic"])
    t["support"] = sorted(sup)
    attention = math.log10(1 + t["traffic"]) / math.log10(1 + max_traffic)
    breadth = min(1.0, (len(t["geos"]) - 1) / 3 * 0.5 + len(sup) / 4 * 0.5)
    fit = max(niche_fit(t["topic"]), 0.5 * niche_fit(t["text"]))
    t["scores"] = {"attention": round(attention, 2), "breadth": round(breadth, 2), "niche_fit": round(fit, 2)}
    t["score"] = 35 * attention + 25 * breadth + 30 * fit

# ---------- 3. Scrapling source check on the strongest candidates ----------
ranked = sorted(topics.values(), key=lambda x: -x["score"])
try:
    from scrapling.fetchers import Fetcher
except Exception:  # noqa: BLE001
    Fetcher = None

source_rows = []


def check_source(url):
    """Fetch an evidence page and grade it: domain tier, substance (word count), freshness, citations."""
    out = {"url": url, "domain": domain(url), "tier": tier(url), "ok": False}
    if not Fetcher or not url:
        return out
    try:
        p = Fetcher.get(url, stealthy_headers=True, timeout=20, follow_redirects=True)
        out["status"] = p.status
        if p.status != 200:
            return out
        final = str(getattr(p, "url", url))
        out.update(url=final, domain=domain(final), tier=tier(final))
        body = " ".join(p.css("article p::text, main p::text, p::text").getall()) if hasattr(p, "css") else ""
        words = len(body.split())
        html = p.body.decode("utf-8", "ignore") if isinstance(p.body, (bytes, bytearray)) else str(p.body)
        m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', html) or re.search(
            r'property="article:published_time"\s+content="([^"]+)"', html)
        age_days = None
        if m:
            try:
                pub = dt.datetime.fromisoformat(m.group(1)[:19])
                age_days = max(0, (dt.datetime.utcnow() - pub).days)
            except ValueError:
                pass
        links_out = len(re.findall(r'href="https?://(?!(?:www\.)?' + re.escape(out["domain"]) + ')', html))
        tier_w = {1: 1.0, 2: 0.75, 3: 0.4}[out["tier"]]
        substance = min(1.0, words / 600)
        fresh = 1.0 if age_days is None else max(0.2, 1 - age_days / 14)
        cites = min(1.0, links_out / 15)
        out.update(ok=True, words=words, age_days=age_days, outbound_links=links_out,
                   quality=round(0.5 * tier_w + 0.25 * substance + 0.15 * fresh + 0.10 * cites, 2),
                   title=(p.css("title::text").get() or "").strip()[:140])
    except Exception as e:  # noqa: BLE001
        out["error"] = repr(e)[:120]
    return out


for t in ranked[:25]:
    seen = set()
    checks = []
    for n in t["news"]:
        u = n.get("url")
        if not u or domain(u) in seen:
            continue
        if "news.google.com" in u:
            su = n.get("source_url") or ""
            if not su or domain(su) in seen:
                continue
            seen.add(domain(su))
            tw = {1: 1.0, 2: 0.75, 3: 0.4}[tier(su)]
            checks.append({"url": u, "domain": domain(su), "tier": tier(su), "ok": True,
                           "quality": round(0.5 * tw + 0.25 * 0.6 + 0.15 * 1.0 + 0.1 * 0.3, 2),
                           "title": n.get("title", "")[:140], "note": "graded by publisher, Google News link"})
            continue
        seen.add(domain(u))
        checks.append(check_source(u))
        if len(checks) >= 3:
            break
    good = [c for c in checks if c.get("ok")]
    t["sources_checked"] = checks
    t["best_source"] = max(good, key=lambda c: c["quality"]) if good else None
    q = t["best_source"]["quality"] if t["best_source"] else 0.3
    t["scores"]["source_quality"] = q
    t["score"] += 10 * q
    source_rows += checks

for t in ranked[25:]:
    t["score"] += 10 * 0.3  # unverified: neutral

ranked = sorted(topics.values(), key=lambda x: -x["score"])
for t in ranked:
    t["score"] = round(t["score"], 1)
    t["geos"] = sorted(t["geos"])
    t.pop("text", None)

# ---------- 4. creator momentum: which big-creator uploads are taking off ----------
now = dt.datetime.now(dt.timezone.utc)
vids = []
for v in raw.get("creator_uploads", []):
    try:
        pub = dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))
    except ValueError:
        continue
    hours = max(1.0, (now - pub).total_seconds() / 3600)
    if hours > 24 * 14:
        continue
    v = dict(v, hours=round(hours), views_per_hour=round(v["views"] / hours), niche_fit=niche_fit(v["title"]))
    vids.append(v)
# outlier pace (Viewstats/1of10-style): this video's views per hour vs the creator's median across their feed
by_creator = defaultdict(list)
for v in raw.get("creator_uploads", []):
    try:
        pub = dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))
        by_creator[v["creator"]].append(v["views"] / max(1.0, (now - pub).total_seconds() / 3600))
    except ValueError:
        pass
for v in vids:
    hist = sorted(by_creator.get(v["creator"], [])) or [1]
    med = hist[len(hist) // 2] or 1
    v["pace_x"] = round(v["views_per_hour"] / med, 1)
vids.sort(key=lambda v: -(v["views_per_hour"] * (0.5 + v["niche_fit"])))

# ---------- 5. questions people are typing ----------
qs = defaultdict(lambda: {"count": 0, "best_rank": 9, "gl": set()})
for q in raw.get("google_questions", []):
    e = qs[q["question"]]
    e["count"] += 1
    e["best_rank"] = min(e["best_rank"], q["rank"])
    e["gl"].add(q["gl"])
questions = sorted(({"question": k, "both_countries": len(v["gl"]) > 1, "best_rank": v["best_rank"],
                     "niche_fit": niche_fit(k)} for k, v in qs.items()),
                   key=lambda x: (-x["niche_fit"], -x["both_countries"], x["best_rank"]))

# ---------- write outputs ----------
result = {"steam_top": raw.get("steam_top", [])[:25], "date": day, "topics": ranked, "creator_momentum": vids[:30], "questions": questions[:60],
          "wikipedia_top": raw.get("wikipedia_top", [])[:25], "tiktok_hashtags": raw.get("tiktok_hashtags", []),
          "errors": raw.get("errors", [])}
(OUT / "topics.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))

hist = ROOT / "out" / "sources.csv"
new = not hist.exists()
with hist.open("a", newline="") as f:
    w = csv.writer(f)
    if new:
        w.writerow(["date", "domain", "tier", "ok", "words", "age_days", "outbound_links", "quality", "url"])
    for s in source_rows:
        w.writerow([day, s.get("domain"), s.get("tier"), s.get("ok"), s.get("words"), s.get("age_days"),
                    s.get("outbound_links"), s.get("quality"), s.get("url")])

L = [f"# Trend board {day}", "",
     f"Niche: {CFG['niche']}. Score = attention 35, breadth 25, niche fit 30, source quality 10.", ""]
def row(i, t):
    bs = t.get("best_source")
    src = f"[{bs['domain']}]({bs['url']}) q={bs['quality']}" if bs else "-"
    return (f"| {i} | {t['topic']} | {t['score']} | {', '.join(t['geos'])}"
            f"{' +' + ','.join(t['support']) if t['support'] else ''} | {t['scores']['niche_fit']} | {src} |")


hdr = ["| # | Topic | Score | Where | Niche fit | Best source |", "|---|---|---|---|---|---|"]
breaking = [t for t in ranked if t["kind"] == "google_trend"]
L += ["## Breaking today on Google (US, CA, GB, AU)", ""] + hdr
L += [row(i, t) for i, t in enumerate(breaking[:25], 1)]
L += ["", "## Standing first-world themes (news volume, last 7 days)", ""] + hdr
L += [row(i, t) for i, t in enumerate([t for t in ranked if t["kind"] == "crisis_theme"], 1)]
L += ["", "## Big-creator uploads gaining fastest (clip sources)", "",
      "| Creator | Video | Views | Views/hour | Pace vs creator | Niche fit |", "|---|---|---|---|---|---|"]
for v in vids[:20]:
    L.append(f"| {v['creator']} | [{v['title'][:80]}]({v['url']}) | {v['views']:,} | {v['views_per_hour']:,} | {v.get('pace_x', '-')}x | {v['niche_fit']} |")
L += ["", "## Questions people are typing into Google (on-niche first)", ""]
L += [f"- {q['question']}{'  (US and CA)' if q['both_countries'] else ''}" for q in questions[:30]]
L += ["", "## Most-read Wikipedia articles yesterday", ""]
L += [f"- {a['article']} ({a['views']:,})" for a in raw.get("wikipedia_top", [])[:15]]
if raw.get("steam_top"):
    L += ["", "## Most-played games on Steam right now (gaming niche)", ""]
    L += [f"- {g['game']}: peak {g['peak_today']:,} players today" for g in raw["steam_top"][:15]]
if raw.get("tiktok_hashtags"):
    L += ["", "## TikTok trending hashtags (7 days, Creative Center via Apify)", "",
          "| Region | Hashtag | Industry list | Stage | Views |", "|---|---|---|---|---|"]
    tt = sorted(raw["tiktok_hashtags"], key=lambda h: (h.get("stage") != "rising", -(h.get("views") or 0)))
    L += [f"| {h.get('region','')} | #{h['hashtag']} | {h.get('industry') or ''} | {h.get('stage') or ''} | "
          f"{h['views']:,} |" if isinstance(h.get('views'), (int, float)) else
          f"| {h.get('region','')} | #{h['hashtag']} | {h.get('industry') or ''} | {h.get('stage') or ''} | |" for h in tt[:40]]
if raw.get("errors"):
    L += ["", "## Collector problems this run", ""] + [f"- {e['collector']}: {e['error']}" for e in raw["errors"][:30]]
(OUT / "report.md").write_text("\n".join(L) + "\n")
print("wrote", OUT / "report.md")
