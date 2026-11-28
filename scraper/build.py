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

    rows = "\n".join(row(c, i + 1) for i, c in enumerate(visible))
    lock_rows = "\n".join(
        f'<tr class="locked"><td>🔒</td><td colspan="7">New campaign, {fmt_money(c.get("rate_per_1k"))}/1K, '
        f'found {c["age_h"]:.0f}h ago. Unlocks on the free board after {int(PRO_DELAY_H)}h.</td></tr>'
        for c in locked)
    updated = now.strftime("%b %d, %Y %H:%M UTC")
    tgp = os.path.join(DATA, "telegram.json")
    tgd = json.load(open(tgp)) if os.path.exists(tgp) else {}
    join = os.environ.get("CLIPRADAR_PRO_JOIN_URL") or tgd.get("pro_join_url", "")
    pro_live = bool(join)
    free_link = (f' <a href="{tgd["free_url"]}">Free daily top 5 on Telegram</a>' if tgd.get("free_url") else "")
    cta = (f'<a class="cta" href="{PRO_URL}">Get new campaigns the minute they launch, $5/mo</a>' if pro_live
           else '<span class="cta" style="opacity:.6">Instant alerts for new campaigns: launching this week</span>')
    cta += free_link
    page = TEMPLATE.format(cta=cta, rows=rows, lock_rows=lock_rows, updated=updated, n=len(live), new=len(locked),
                           total_left=fmt_money(total_left), pro=PRO_URL, delay=int(PRO_DELAY_H),
                           canonical=f'<link rel="canonical" href="{SITE_URL}">' if SITE_URL else "")
    with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    with open(os.path.join(SITE, "campaigns.json"), "w", encoding="utf-8") as f:
        json.dump({"updated": snap["scraped_at"], "campaigns": [
            {k: c.get(k) for k in ("title", "brand", "rate_per_1k", "budget_left", "creators", "score", "url")}
            for c in visible[:25]]}, f)
    with open(os.path.join(SITE, "pro-welcome.html"), "w", encoding="utf-8") as f:
        f.write(WELCOME.format(join=join))
    print(f"built site: {len(visible)} visible, {len(locked)} locked")


TEMPLATE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ClipRadar: highest paying clipping campaigns today</title>
<meta name="description" content="Every live Content Rewards clipping campaign ranked by pay per 1K views, budget left and money per clipper. Updated hourly. Free.">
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
details{{margin:24px 0}} footer{{margin:32px 0;color:var(--mut);font-size:13px}}
</style></head><body><main>
<h1>ClipRadar</h1>
<p class="mut">The highest paying clipping campaigns right now, ranked by what is actually left for you. Updated {updated}.</p>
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
<footer>ClipRadar. Data from public campaign pages, refreshed hourly. Always check a campaign's own rules before posting.</footer>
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
