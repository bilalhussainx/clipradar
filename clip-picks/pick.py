"""Daily picks for the clipping workflow: which paid campaigns and which rising topics suit our viewer.

Reads data/campaigns.json, checks the best candidates on their live campaign page, and reads this
week's most viewed YouTube videos on the viewer's topics. It never joins, posts or submits anything.

    python clip-picks/pick.py            # live checks and YouTube
    python clip-picks/pick.py --offline  # ranks the stored data only

Output: clip-picks/out/latest.json and latest.md, and a copy named by UTC date.
"""
import datetime as dt
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "scraper"), str(ROOT / "video-ideas")]
CFG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
KNOWN = json.loads((HERE / "known.json").read_text(encoding="utf-8"))  # campaigns whose rules we have read, by id
OURS = {"tiktok", "instagram", "youtube"}
VIEWS = json.loads((HERE / "our_views.json").read_text(encoding="utf-8"))["views"]  # what our own clips reached, per platform


def has(word, text):
    """Whole-word match, so 'ai' does not match 'captain'."""
    return re.search(r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])", text) is not None


def fit(text):
    """(points, reasons) for how well a text suits the viewer."""
    text = text.lower()
    hits = [g for g in CFG["fit"] if any(has(w, text) for w in g["words"])]
    return min(60, sum(g["points"] for g in hits)), [g["why"] for g in hits]


def campaign_text(c):
    cats = c.get("categories") or [c.get("category")]
    return " ".join(str(x) for x in [c.get("title"), c.get("brand"), c.get("type"), *cats] if x)


def judge(c, now):
    """The campaign with a score and reasons, or None when it is not for us."""
    known = KNOWN.get(c["id"])
    if known and not known["fits"]:
        return None
    text = campaign_text(c).lower()
    rate, left = c.get("rate_per_1k") or 0, c.get("budget_left") or 0
    if rate < CFG["min_rate"] or left < CFG["min_budget_left"]:
        return None
    if c.get("type") not in (None, "cpm", "pool", "clipping") or any(has(w, text) for w in CFG["skip_words"]):
        return None
    platforms = OURS & {str(p).lower() for p in c.get("platforms") or []}
    points, why = fit(text)
    if known:
        points, why = points + 45, [known["why"], *why]
    if not platforms or not points:
        return None
    try:
        age = (now - dt.datetime.fromisoformat(c.get("launched_at") or c.get("first_seen"))).total_seconds() / 3600
    except (TypeError, ValueError):
        age = None
    fresh = 15 if age is not None and age <= 72 else 8 if age is not None and age <= 240 else 0
    score = points + min(rate, 4) / 4 * 15 + min(left, 10000) / 10000 * 10 + fresh
    risks = [] if known else ["rules not read yet: check the audience country rule after joining"]
    if c.get("geo_priced"):
        score -= 10
        risks.append("pay depends on the viewer's country")
    hours = c.get("hours_to_empty")
    if hours is not None and hours < 36:
        score -= 25
        risks.append(f"budget gone in about {hours:.0f} h at the current pace")
    if c.get("requires_application"):
        score -= 8
        risks.append("needs an application")
    keep = ("id", "title", "brand", "url", "rate_per_1k", "budget_left", "max_payout", "creators", "hours_to_empty")
    return {**{k: c.get(k) for k in keep}, "platforms": sorted(platforms), "score": round(score, 1), "why": why, "risks": risks, "rules_read": bool(known), "checked_live": False}


def worth(row):
    """Dollars one clip posted on every allowed platform would have earned on average, going by our own past views."""
    total = 0
    for platform in row["platforms"]:
        seen = VIEWS.get(platform) or []
        pays = [v / 1000 * row["rate_per_1k"] for v in seen]
        pays = [min(x, row.get("max_payout") or x) if x >= (row.get("min_payout") or 0) else 0 for x in pays]
        total += sum(pays) / len(pays) if pays else 0
    return round(total, 2)


def live_facts(page):
    """Status, budget and minimum payout from a /c/campaigns/<id>.md page."""
    from scrape import md_field, money
    if not md_field(page, "Campaign"):
        return None
    mins = [money(x) for x in re.findall(r"min(?:imum)? payout:?\s*\$([\d,.]+)", page, re.I)]
    return {"status": md_field(page, "Status") or "", "budget_left": money(md_field(page, r"Budget left \(estimate\)")), "min_payout": max(mins) if mins else None}


def check_live(rows):
    """Drop what is closed or paused, and add the views needed before anything is paid."""
    from scrape import fetch
    out = []
    for r in rows:
        facts = live_facts(fetch(f"https://contentrewards.com/c/campaigns/{r['id']}.md", tries=2))
        if facts:
            if "accepting" not in facts["status"].lower():
                print(f"dropped {r['title']}: {facts['status']}")
                continue
            if facts["budget_left"] is not None:
                r["budget_left"] = facts["budget_left"]
                if r["budget_left"] < CFG["min_budget_left"]:
                    print(f"dropped {r['title']}: ${r['budget_left']:.0f} left")
                    continue
            r["checked_live"] = True
            r["min_payout"] = facts["min_payout"]
            if facts["min_payout"]:
                r["views_to_get_paid"] = round(facts["min_payout"] / r["rate_per_1k"] * 1000)
                if r["views_to_get_paid"] > 5000:
                    r["score"] = round(r["score"] - 20, 1)
                    r["risks"].append(f"pays nothing below {r['views_to_get_paid']:,} views")
        r["worth_per_clip"] = worth(r) if r["checked_live"] else None
        r["score"] = round(r["score"] + min(r["worth_per_clip"] or 0, 2) * 10, 1)
        out.append(r)
    return sorted(out, key=lambda r: -r["score"])


def rising_videos():
    """This week's most viewed videos on the viewer's topics. They steer topics; we hold no rights to them."""
    import collect
    collect.CFG["youtube"]["queries"] = CFG["youtube_queries"]
    best = {}
    for v in collect.youtube():
        if not v.get("views") or not v.get("hours"):
            continue
        if v["views"] < CFG["min_video_views"] or v["hours"] > CFG["max_video_age_hours"]:
            continue
        points, why = fit(v["text"])
        if not points:
            continue
        row = {k: v.get(k) for k in ("url", "text", "author", "views", "hours", "query")}
        best[v["url"]] = {**row, "views_per_hour": round(v["views"] / v["hours"]), "why": why}
    return sorted(best.values(), key=lambda v: -v["views_per_hour"])[: CFG["keep_videos"]]


def markdown(result):
    cell = lambda s: str(s).replace("|", "/").replace("\n", " ")
    lines = [f"# Clip picks, {result['made']}", "", f"Viewer: {CFG['viewer']}.", "",
             "Read each campaign's own rules before cutting; this list only sees the public page.", "",
             "| Score | Campaign | $/1K | Left | Views before pay | Worth to us per clip | Why | Watch out |", "|---|---|---|---|---|---|---|---|"]
    for c in result["campaigns"]:
        need = f"{c['views_to_get_paid']:,}" if c.get("views_to_get_paid") else "none shown" if c["checked_live"] else "not checked"
        ours = f"${c['worth_per_clip']:.2f}" if c.get("worth_per_clip") is not None else "not checked"
        lines.append(f"| {c['score']} | [{cell(c['title'])}]({c['url']}) | {c['rate_per_1k']} | ${c['budget_left']:,.0f} | {need} | {ours} | {cell('; '.join(c['why']))} | {cell('; '.join(c['risks']) or '-')} |")
    lines += ["", "## Rising on YouTube this week (topics only, no rights to the footage)", "", "| Views/h | Views | Age h | Video | Why |", "|---|---|---|---|---|"]
    for v in result["videos"]:
        lines.append(f"| {v['views_per_hour']:,} | {v['views']:,} | {v['hours']:.0f} | [{cell(v['text'])}]({v['url']}) by {cell(v['author'])} | {cell('; '.join(v['why']))} |")
    if result["problems"]:
        lines += ["", "Problems: " + "; ".join(result["problems"])]
    return "\n".join(lines) + "\n"


def main():
    offline = "--offline" in sys.argv
    now = dt.datetime.now(dt.timezone.utc)
    snapshot = json.loads((ROOT / "data" / "ranked.json").read_text(encoding="utf-8"))
    campaigns = snapshot["campaigns"] if isinstance(snapshot, dict) else snapshot
    rows = sorted(filter(None, (judge(c, now) for c in campaigns)), key=lambda r: -r["score"])
    print(f"{len(campaigns)} campaigns, {len(rows)} suit us")
    problems, videos = [], []
    if not offline:
        rows = check_live(rows[: CFG["check_live"]])
        if rows and not any(r["checked_live"] for r in rows):
            problems.append("no campaign page could be read, so status and budgets are from the last scrape")
        try:
            videos = rising_videos()
            import collect
            problems += collect.problems
        except Exception as e:  # noqa: BLE001 - the campaign list is still useful without videos
            problems.append(f"YouTube: {e}")
    result = {"made": now.strftime("%Y-%m-%d %H:%M UTC"), "campaigns": rows[: CFG["keep_campaigns"]], "videos": videos, "problems": problems}
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    for name in ("latest", now.strftime("%Y-%m-%d")):
        (out / f"{name}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
        (out / f"{name}.md").write_text(markdown(result), encoding="utf-8")
    print(markdown(result))
    if not result["campaigns"]:
        sys.exit("no campaign passed, check the scrape")


if __name__ == "__main__":
    main()
