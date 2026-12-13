#!/usr/bin/env python3
"""Rank campaigns and build the static ClipRadar site into site/.

Free board: every campaign older than PRO_DELAY_H hours, fully visible.
Newer campaigns show as locked rows that point to the Pro link (instant alerts).
"""
import html
import json
import math
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SITE = os.path.join(ROOT, "site")
PRO_URL = os.environ.get("CLIPRADAR_PRO_URL", "https://whop.com/")
PRO_DELAY_H = float(os.environ.get("CLIPRADAR_PRO_DELAY_H", "6"))
SITE_URL = os.environ.get("CLIPRADAR_SITE_URL", "")


def parse_t(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return None


def burn_rates(now):
    """$ spent per hour over the last 24h, from history.jsonl."""
    path = os.path.join(DATA, "history.jsonl")
    pts = defaultdict(list)
    if not os.path.exists(path):
        return {}
    cutoff = now - timedelta(hours=26)
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            t = parse_t(r.get("t", ""))
            if t and t >= cutoff and r.get("spent") is not None:
                pts[r["id"]].append((t, r["spent"]))
    out = {}
    for cid, p in pts.items():
        p.sort()
        hours = (p[-1][0] - p[0][0]).total_seconds() / 3600
        if hours >= 1:
            out[cid] = max(p[-1][1] - p[0][1], 0) / hours
    return out


def score(c):
    rate = c.get("rate_per_1k") or 0
    left = c.get("budget_left") or 0
    creators = c.get("creators") or 0
    if c.get("creators") is None:  # unknown crowding: rank on budget left instead
        per_clipper = left / 25
        c["per_clipper_left"] = None
    else:
        per_clipper = left / max(creators, 1)
        c["per_clipper_left"] = round(per_clipper, 2)
    runway = c.get("hours_to_empty")
    runway_s = 1.0 if runway is None else min(runway / 72, 1.0)
    age_h = c.get("age_h") or 999
    fresh = max(0.0, 1 - age_h / 168)
    s = (min(rate / 3, 1.0) * 0.35 + min(math.log10(per_clipper + 1) / 4, 1.0) * 0.35
         + fresh * 0.15 + runway_s * 0.15)
    if left <= 0:
        s *= 0.1
    return round(s * 100, 1)


def fmt_money(v):
    if v is None:
        return "?"
    if v >= 1000:
        return f"${v / 1000:.1f}K"
    return f"${v:,.0f}" if v >= 10 else f"${v:,.2f}"


def main():
    with open(os.path.join(DATA, "campaigns.json"), encoding="utf-8") as f:
        snap = json.load(f)
    now = parse_t(snap["scraped_at"]) or datetime.now(timezone.utc)
    burns = burn_rates(now)
    camps = snap["campaigns"]
    for c in camps:
        fs = parse_t(c.get("launched_at") or "") or parse_t(c.get("first_seen", "")) or now
        c["age_h"] = round((now - fs).total_seconds() / 3600, 1)
        b = burns.get(c["id"])
        c["burn_per_h"] = round(b, 2) if b is not None else None
        left = c.get("budget_left")
        c["hours_to_empty"] = round(left / b, 1) if b and left else None
        c["score"] = score(c)
    camps.sort(key=lambda c: c["score"], reverse=True)
    with open(os.path.join(DATA, "ranked.json"), "w", encoding="utf-8") as f:
        json.dump({"scraped_at": snap["scraped_at"], "campaigns": camps}, f, indent=1)

    os.makedirs(SITE, exist_ok=True)
    live = [c for c in camps if (c.get("budget_left") or 0) > 0 or c.get("budget_left") is None]
    locked = [c for c in live if c["age_h"] < PRO_DELAY_H]
    visible = [c for c in live if c["age_h"] >= PRO_DELAY_H]
    total_left = sum(c.get("budget_left") or 0 for c in live)

    def row(c, i):
        e = html.escape
        plat = c.get("platforms")
        plat = ", ".join(plat) if isinstance(plat, list) else (plat or "")
        runway = f'{c["hours_to_empty"]:.0f}h' if c.get("hours_to_empty") else "–"
        return (f'<tr data-rate="{c.get("rate_per_1k") or 0}" data-left="{c.get("budget_left") or 0}" '
                f'data-pc="{c.get("per_clipper_left") or 0}" data-score="{c["score"]}" data-age="{c["age_h"]}">'
                f'<td>{i}</td><td><a href="{e(c["url"])}" target="_blank" rel="noopener">{e(c.get("title") or "Untitled")}</a>'
                f'<div class="sub">{e(c.get("brand") or "")} · {e(c.get("category") or c.get("type") or "")} · {e(plat)}'
                f'{" · max " + fmt_money(c["max_payout"]) + "/post" if c.get("max_payout") else ""}</div></td>'
                f'<td>{fmt_money(c.get("rate_per_1k"))}</td><td>{fmt_money(c.get("budget_left"))}</td>'
                f'<td>{c.get("creators") if c.get("creators") is not None else "?"}</td>'
                f'<td>{fmt_money(c.get("per_clipper_left"))}</td><td>{runway}</td><td><b>{c["score"]}</b></td></tr>')

    built = []
    updated = now.strftime("%b %d, %Y %H:%M UTC")
    tgp = os.path.join(DATA, "telegram.json")
    tgd = json.load(open(tgp)) if os.path.exists(tgp) else {}
    join = os.environ.get("CLIPRADAR_PRO_JOIN_URL") or tgd.get("pro_join_url", "")
    pro_live = bool(join)
    free_link = (f' <a href="{tgd["free_url"]}">Free daily top 5 on Telegram</a>' if tgd.get("free_url") else "")
    cta = (f'<a class="cta" href="{PRO_URL}">Get new campaigns the minute they launch, $5/mo</a>' if pro_live
           else '<span class="cta" style="opacity:.6">Instant alerts for new campaigns: launching this week</span>')
    cta += free_link
    base = SITE_URL.rstrip("/") + "/" if SITE_URL else ""

    def has_plat(c, p):
        pl = c.get("platforms") or []
        return p in (pl if isinstance(pl, list) else [pl])

    # (path, filter, label, h1, title) -- each page targets its own search phrase
    pages = [("", lambda c: True, "", "ClipRadar", "ClipRadar: highest paying clipping campaigns today")]
    for slug, plat, name in (("tiktok", "tiktok", "TikTok"), ("instagram", "instagram", "Instagram Reels"),
                             ("youtube-shorts", "youtube", "YouTube Shorts"), ("x", "x", "X (Twitter)")):
        pages.append((slug + "/", lambda c, p=plat: has_plat(c, p), name,
                      f"Highest paying {name} clipping campaigns", f"Highest paying {name} clipping campaigns today | ClipRadar"))
    for cat in ("Music", "Entertainment", "Gaming", "Podcasts", "Streamer", "Sports"):
        slug = cat.lower() + "/"
        pages.append((slug, lambda c, k=cat: c.get("category") == k, cat,
                      f"Best {cat.lower()} clipping campaigns", f"Best paying {cat.lower()} clipping campaigns today | ClipRadar"))

    nav = " · ".join(f'<a href="{{root}}{pth}">{lab or "All"}</a>' for pth, _, lab, _, _ in pages)
    for path, keep, label, h1, title in pages:
        sub_live = [c for c in live if keep(c)]
        if path and len(sub_live) < 3:
            continue
        sub_vis = [c for c in sub_live if c["age_h"] >= PRO_DELAY_H]
        sub_lock = [c for c in sub_live if c["age_h"] < PRO_DELAY_H]
        rows = "\n".join(row(c, i + 1) for i, c in enumerate(sub_vis))
        lock_rows = "\n".join(
            f'<tr class="locked"><td>🔒</td><td colspan="7">New campaign, {fmt_money(c.get("rate_per_1k"))}/1K, '
            f'found {c["age_h"]:.0f}h ago. Unlocks on the free board after {int(PRO_DELAY_H)}h.</td></tr>'
            for c in sub_lock)
        left = sum(c.get("budget_left") or 0 for c in sub_live)
        top = sub_vis[0] if sub_vis else None
        desc = (f"{len(sub_live)} live {label + ' ' if label else ''}clipping campaigns with {fmt_money(left)} of budget left, "
                f"ranked by pay per 1K views and money left per clipper. Updated every 30 minutes. Free.")
        summary = (f"Right now there are {len(sub_live)} live {label + ' ' if label else ''}clipping campaigns paying out, "
                   f"with {fmt_money(left)} of budget still unclaimed."
                   + (f" The top pick is <b>{html.escape(top.get('title') or '')}</b> at {fmt_money(top.get('rate_per_1k'))} per 1K views "
                      f"with {fmt_money(top.get('budget_left'))} left." if top else ""))
        url = base + path
        ld = json.dumps({"@context": "https://schema.org", "@type": "ItemList", "name": h1, "url": url,
                         "dateModified": snap["scraped_at"], "numberOfItems": len(sub_vis[:20]),
                         "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": c.get("title") or "Campaign",
                                              "url": c["url"]} for i, c in enumerate(sub_vis[:20])]})
        root = "../" if path else ""
        head = (f'<link rel="canonical" href="{url}">' if base else "") + (
            f'<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">'
            f'<meta property="og:type" content="website"><meta property="og:url" content="{url}">'
            f'<meta name="twitter:card" content="summary"><script type="application/ld+json">{ld}</script>')
        page = TEMPLATE.format(cta=cta, rows=rows, lock_rows=lock_rows, updated=updated, n=len(sub_live), new=len(sub_lock),
                               total_left=fmt_money(left), pro=PRO_URL, delay=int(PRO_DELAY_H), canonical=head, brief=root + "brief/",
                               title=html.escape(title), desc=html.escape(desc), h1=html.escape(h1), summary=summary,
                               nav=nav.replace("{root}", root))
        os.makedirs(os.path.join(SITE, path), exist_ok=True)
        with open(os.path.join(SITE, path, "index.html"), "w", encoding="utf-8") as f:
            f.write(page)
        built.append(path)
    if base:
        with open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                    + "".join(f"<url><loc>{base}{pth}</loc><lastmod>{snap['scraped_at'][:10]}</lastmod>"
                              f"<changefreq>hourly</changefreq></url>\n" for pth in built) + "</urlset>\n")
        with open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8") as f:
            f.write(f"User-agent: *\nAllow: /\nDisallow: /pro-welcome.html\nSitemap: {base}sitemap.xml\n")
    with open(os.path.join(SITE, "campaigns.json"), "w", encoding="utf-8") as f:
        json.dump({"updated": snap["scraped_at"], "campaigns": [
            {k: c.get(k) for k in ("title", "brand", "rate_per_1k", "budget_left", "creators", "score", "url")}
            for c in visible[:25]]}, f)
    with open(os.path.join(SITE, "pro-welcome.html"), "w", encoding="utf-8") as f:
        f.write(WELCOME.format(join=join))
    print(f"built site: {len(visible)} visible, {len(locked)} locked, pages: {built}")
    import blog  # Big Ideas Brief pages, feed and sitemap entries (blog/posts/*.md)
    blog.main()


TEMPLATE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{canonical}
<style>
:root{{--bg:#0b0d12;--fg:#e8eaf0;--mut:#8a90a2;--card:#141821;--acc:#5ef0a0;--line:#232836}}
@media (prefers-color-scheme: light){{:root:not([data-theme="dark"]){{--bg:#f7f8fa;--fg:#14161c;--mut:#5d6375;--card:#fff;--acc:#0b8a4c;--line:#e3e6ec}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1100px;margin:0 auto;padding:24px 16px}}
h1{{font-size:28px;margin:0 0 4px}} .mut{{color:var(--mut)}}
.stats{{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}}
.stat{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px}}
.stat b{{display:block;font-size:20px}}
.cta{{display:inline-block;background:var(--acc);color:#04130b;padding:10px 16px;border-radius:8px;font-weight:700;text-decoration:none}}
.wrap{{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--card)}}
table{{border-collapse:collapse;width:100%;min-width:720px}}
th,td{{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
th{{cursor:pointer;font-size:13px;color:var(--mut);white-space:nowrap}}
td a{{color:var(--fg);font-weight:600}} .sub{{font-size:12px;color:var(--mut)}}
tr.locked td{{color:var(--mut);background:rgba(94,240,160,.06)}} tr.locked a{{color:var(--acc)}}
.nav{{font-size:13px;color:var(--mut)}} .nav a{{color:var(--mut)}} .cta+a{{margin-left:8px}}
details{{margin:24px 0}} footer{{margin:32px 0;color:var(--mut);font-size:13px}}
</style></head><body><main>
<p class="nav">{nav}</p>
<h1>{h1}</h1>
<p class="mut">The highest paying clipping campaigns right now, ranked by what is actually left for you. Updated {updated}.</p>
<p>{summary}</p>
<div class="stats">
<div class="stat"><b>{n}</b>live campaigns</div>
<div class="stat"><b>{total_left}</b>budget left to earn</div>
<div class="stat"><b>{new}</b>new in the last {delay}h</div>
</div>
<p>{cta}
<span class="mut"> Budgets are first come, first served. Free board shows campaigns after {delay}h.</span></p>
<div class="wrap"><table id="t"><thead><tr>
<th>#</th><th>Campaign</th><th data-k="rate">$/1K views</th><th data-k="left">Budget left</th><th>Clippers</th>
<th data-k="pc">$ left per clipper</th><th>Runs out in</th><th data-k="score">Score</th></tr></thead>
<tbody>{lock_rows}
{rows}</tbody></table></div>
<details><summary><b>How the score works</b></summary>
<p>35% pay per 1K views, 35% budget left divided by clippers already in, 15% freshness, 15% runway (how long the budget lasts at today's spend rate). A $1/1K campaign with $10K left and 9 clippers beats a $3/1K campaign that is 98% spent.</p></details>
<details><summary><b>What is clipping?</b></summary>
<p>Brands and creators fund campaigns that pay you per 1,000 views when you post short clips of their content on TikTok, Instagram, YouTube Shorts or X. Content Rewards reports over 3 million sign-ups and $18M+ paid out. ClipRadar is independent and not affiliated with Content Rewards or Whop.</p></details>
<footer>ClipRadar. Data from public campaign pages, refreshed every 30 minutes. Always check a campaign's own rules before posting. See how we break down the sources behind our own clips on <a href="{brief}" style="color:inherit">Big Ideas Brief</a>.</footer>
</main>
<script>
document.querySelectorAll('th[data-k]').forEach(th=>th.onclick=()=>{{
const k=th.dataset.k,tb=document.querySelector('#t tbody');
const rows=[...tb.querySelectorAll('tr:not(.locked)')];
rows.sort((a,b)=>parseFloat(b.dataset[k])-parseFloat(a.dataset[k])).forEach((r,i)=>{{r.cells[0].textContent=i+1;tb.appendChild(r)}});
}});
</script></body></html>"""

WELCOME = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Welcome to ClipRadar Pro</title><meta name="robots" content="noindex">
<style>:root{{--bg:#0b0d12;--fg:#e8eaf0;--acc:#5ef0a0}}@media (prefers-color-scheme: light){{:root{{--bg:#f7f8fa;--fg:#14161c;--acc:#0b8a4c}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,sans-serif}}main{{max-width:560px;margin:0 auto;padding:48px 16px}}
a.cta{{display:inline-block;background:var(--acc);color:#04130b;padding:12px 18px;border-radius:8px;font-weight:700;text-decoration:none}}</style></head>
<body><main><h1>You're in. Thanks!</h1>
<p>1. Tap the button and request to join the ClipRadar Pro channel on Telegram, using the same Telegram username you typed at checkout.</p>
<p><a class="cta" href="{join}">Request to join ClipRadar Pro</a></p>
<p>2. You'll be approved automatically within 30 minutes. From then on, every new campaign reaches you the minute we find it.</p>
<p>Cancel anytime from the link in your Stripe receipt email.</p></main></body></html>"""

if __name__ == "__main__":
    main()
