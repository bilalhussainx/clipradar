"""Builds the Big Ideas research hub page (one self-contained HTML file) from the latest workflow outputs.

Usage: python trends/build_hub.py [out.html]
Reads trends/out/<latest>/topics.json, trends/insights.yaml, monetization/options.yaml.
"""
import html
import json
import pathlib
import sys

import yaml

R = pathlib.Path(__file__).resolve().parents[1]
days = sorted(p for p in (R / "trends" / "out").iterdir() if p.is_dir() and (p / "topics.json").exists())
day = days[-1]
T = json.loads((day / "topics.json").read_text())
I = yaml.safe_load((R / "trends" / "insights.yaml").read_text())
M = yaml.safe_load((R / "monetization" / "options.yaml").read_text())
W = M["weights"]
for o in M["options"]:
    o["total"] = round(sum(W[k] * o["scores"][k] / 5 for k in W))
opts = sorted(M["options"], key=lambda o: -o["total"])
e = lambda s: html.escape(str(s if s is not None else ""), quote=True)
BR = "https://github.com/bilalhussainx/clipradar/blob/claude/project-thread-oi8zvg/"
TR = "https://github.com/bilalhussainx/clipradar/tree/claude/project-thread-oi8zvg/"

# platform health from the clipping thread's analyst (median views per post); update in insights.yaml if given
health = I.get("platform_health") or [["TikTok", 455, "working"], ["Instagram Reels", 0, "stalled"],
                                       ["YouTube Shorts", 0, "stalled since Dec 3"]]
hmax = max(h[1] for h in health) or 1

vids = [v for v in T["creator_momentum"] if v["niche_fit"] > 0][:10] or T["creator_momentum"][:10]
breaking = [t for t in T["topics"] if t["kind"] == "google_trend"][:12]
themes = [t for t in T["topics"] if t["kind"] == "crisis_theme"]
qs = T["questions"][:18]


def src(t):
    b = t.get("best_source")
    return f'<a href="{e(b["url"])}">{e(b["domain"])}</a>' if b else "unchecked"


rows_vid = "".join(
    f'<tr><td>{e(v["creator"])}</td><td><a href="{e(v["url"])}">{e(v["title"][:90])}</a></td>'
    f'<td class=n>{v["views"]:,}</td><td class=n>{v["views_per_hour"]:,}</td><td class=n>{v.get("pace_x", "-")}x</td><td class=n>{v["niche_fit"]}</td></tr>'
    for v in vids)
rows_br = "".join(
    f'<tr><td>{e(t["topic"])}</td><td class=n>{t["score"]}</td><td>{e(", ".join(t["geos"]))}</td>'
    f'<td class=n>{t["scores"]["niche_fit"]}</td><td>{src(t)}</td></tr>' for t in breaking)
rows_th = "".join(
    f'<tr><td>{e(t["topic"])}</td><td class=n>{t["score"]}</td><td class=n>{t["traffic"] // 2000}</td>'
    f'<td>{src(t)}</td></tr>' for t in themes)
rows_m = "".join(
    f'<tr><td><b>{e(o["name"])}</b><br><span class=dim>{e(o["verdict"])}</span></td>'
    f'<td class=n><span class=score style="--w:{o["total"]}%">{o["total"]}</span></td>'
    f'<td>{e(o["numbers"])}</td><td>{" ".join(f"<a href=\"{e(u)}\">[{i}]</a>" for i, u in enumerate(o["evidence"], 1) if u.startswith("http"))}</td></tr>'
    for o in opts)
rows_tac = "".join(
    f'<tr><td>{e(t["name"])}</td><td class=n>{t["impact"]}</td><td class=n>{t["effort"]}</td><td>{e(t["how"])}</td></tr>'
    for t in sorted(M["traffic_tactics"], key=lambda t: (-t["impact"], t["effort"])))
bars = "".join(
    f'<div class=bar><span class=lab>{e(n)}</span><span class=track><span class="fill {"ok" if v > 50 else "bad"}" '
    f'style="width:{max(2, round(v / hmax * 100))}%"></span></span><span class=val>{v:,}</span><span class=dim>{e(s)}</span></div>'
    for n, v, s in health)
fixes = "".join(f"<li>{e(f)}</li>" for f in I["fixes"])
ev = "".join(f'<li><a href="{e(u)}">{e(t)}</a></li>' for *t, u in I["evidence"] for t in [", ".join(t)])
qlist = "".join(f'<li>{e(q["question"])}{" <span class=dim>(US and CA)</span>" if q["both_countries"] else ""}</li>' for q in qs)
errs = len(T.get("errors", []))
rows_n = "".join(f'<tr><td>{e(n)}</td><td class=n><span class=score style="--w:{round(sc*4)}%">{sc}/25</span></td><td>{e(v)}</td></tr>'
                 for n, sc, v in I.get("niches", []))
_tt = sorted(T.get("tiktok_hashtags", []), key=lambda h: (h.get("stage") != "rising", -(h.get("views") or 0)))
tiktok = "".join(f'<li>#{e(h["hashtag"])} <span class=dim>{e(h.get("region") or "")} · {e(h.get("industry") or "")} · {e(h.get("stage") or "")}'
                 + (f' · {h["views"]:,} views' if isinstance(h.get("views"), (int, float)) else "") + '</span></li>' for h in _tt[:15])
games = "".join(f'<li>{e(g["game"])} <span class=dim>peak {g["current"]:,} players</span></li>' for g in T.get("steam_top", [])[:10])

page = f"""<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Big Ideas research hub</title>
<link rel=preconnect href=https://fonts.googleapis.com><link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;600;800&display=swap" rel=stylesheet>
<style>
/* VOICE: a newsroom graphics desk briefing a small clip studio; finding first, then what to do.
   IDEA: a metro map of where our views flow; each platform is a line, red where it is blocked.
   PICTURE: platform health bars (median views per post) under the headline.
   COLOUR and TYPE: white, black, metro red #e6261f, blue #0a5cff, green #00a05a; Figtree 800 + Figtree.
   LAYOUT: headline + bars band, fixes, then today's clip targets, trends, money ranking, data links. */
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0e1116);--ink:light-dark(#111,#eef0f3);--dim:light-dark(#5b6270,#9aa3b2);--line:light-dark(#e3e6eb,#252a33);--red:#e6261f;--blue:#0a5cff;--green:#00a05a;--amber:#ffb400}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Figtree,system-ui,sans-serif;overflow-x:clip}}
.band{{padding:clamp(24px,4vw,56px) max(5vw,16px);max-width:1240px;margin:auto}}
h1{{font-weight:800;font-size:clamp(30px,4.4vw,48px);line-height:1.05;text-wrap:balance;margin:.2em 0 .4em}}
h2{{font-weight:800;font-size:26px;line-height:1.1;margin:0 0 .5em;padding-top:8px;border-top:6px solid var(--blue)}}
h2.r{{border-color:var(--red)}}h2.g{{border-color:var(--green)}}h2.a{{border-color:var(--amber)}}
p{{max-width:70ch}}a{{color:var(--blue)}}.dim{{color:var(--dim);font-size:14px}}
.hero{{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:clamp(20px,4vw,56px);align-items:center}}
.bars{{display:grid;gap:18px}}.bar{{display:grid;grid-template-columns:9em minmax(0,1fr) 4em;gap:4px 12px;align-items:center}}
.bar .dim{{grid-column:2/4}}.lab{{font-weight:600}}.val{{text-align:right;font-weight:800;font-size:22px}}
.track{{height:22px;background:var(--line);border-radius:11px;overflow:hidden}}.fill{{display:block;height:100%;border-radius:11px}}
.ok{{background:var(--green)}}.bad{{background:var(--red)}}
.fixes{{columns:2 320px;gap:32px;padding-left:1.2em}}.fixes li{{break-inside:avoid;margin-bottom:10px}}
.nav{{display:flex;gap:16px;flex-wrap:wrap;font-weight:600;padding:12px max(5vw,16px);border-bottom:1px solid var(--line)}}
.nav a{{text-decoration:none}}
table{{width:100%;border-collapse:collapse;font-size:15px}}th{{text-align:left;font-size:13px;color:var(--dim);font-weight:600}}
th,td{{padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}}.n{{text-align:right;white-space:nowrap}}
.score{{display:inline-block;min-width:3.2em;padding:2px 8px;border-radius:12px;color:#fff;font-weight:800;background:linear-gradient(90deg,var(--green) var(--w),var(--red) var(--w))}}
.cols{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:40px}}
.scroll{{overflow-x:auto}}code{{overflow-wrap:anywhere}}
@media(max-width:760px){{.hero,.cols{{grid-template-columns:minmax(0,1fr)}}}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--dim)}}.stack td:empty{{display:none}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>
<nav class="nav scroll"><a href=#fix>Fix the stalled platforms</a><a href=#targets>Today's clip targets</a><a href=#trends>Trends</a><a href=#niches>Niches</a><a href=#money>Ways to earn</a><a href=#tactics>Growth tactics</a><a href=#data>Data for agents</a></nav>
<section class="band hero"><div><div class=dim>Big Ideas Clips research hub · trend data from {e(T["date"])} · findings updated {e(I["updated"])}</div>
<h1>{e(I["headline"])}</h1><p>{e(I["summary"])}</p></div>
<div><div class=bars>{bars}</div><p class=dim>Median views per post, from the clipping thread's analyst.</p></div></section>
<section class=band id=fix><h2 class=r>What to change so Instagram and YouTube show our clips again</h2><ol class=fixes>{fixes}</ol>
<p class=dim>Sources:</p><ul class=dim>{ev}</ul></section>
<section class=band id=targets><h2 class=g>Today's clip targets: big-creator uploads gaining fastest, on our niche</h2>
<table class=stack><thead><tr><th>Creator</th><th>Video</th><th class=n>Views</th><th class=n>Views per hour</th><th class=n>Pace vs creator</th><th class=n>Niche fit</th></tr></thead><tbody>{rows_vid}</tbody></table>
<h2 class=g style="margin-top:32px">Hooks: questions people are typing into Google now</h2><ul class=fixes>{qlist}</ul></section>
<section class=band id=trends><div class=cols><div><h2>Breaking today on Google (US, CA, GB, AU)</h2>
<table class=stack><thead><tr><th>Topic</th><th class=n>Score</th><th>Where</th><th class=n>Niche fit</th><th>Best source</th></tr></thead><tbody>{rows_br}</tbody></table></div>
<div><h2>Standing first-world themes</h2><table class=stack><thead><tr><th>Theme</th><th class=n>Score</th><th class=n>Articles, 7 days</th><th>Best source</th></tr></thead><tbody>{rows_th}</tbody></table></div></div></section>
<section class=band id=niches><h2 class=g>Which niches to run as account sets</h2>
<p class=dim>Updated {e(I.get("niches_updated", ""))}. Full analysis with sources: /mnt/project-files/trend-research/niche-analysis.md</p>
<table class=stack><thead><tr><th>Niche</th><th class=n>Score</th><th>Verdict</th></tr></thead><tbody>{rows_n}</tbody></table>
{"<h2 style='margin-top:32px'>Most-played games on Steam right now</h2><ul class=fixes>" + games + "</ul>" if games else ""}
{"<h2 style='margin-top:32px'>TikTok trending hashtags, Canada and US (rising first)</h2><ul class=fixes>" + tiktok + "</ul>" if tiktok else ""}</section>
<section class=band id=money><h2 class=a>Ways to earn from our views and traffic, ranked</h2>
<p class=dim>Scored for us today: new accounts, Canada, interview clips, no ad budget. Weights: {e(", ".join(f"{k} {v}" for k, v in W.items()))}. {e(I["cross_check"])}</p>
<table class=stack><thead><tr><th>Option</th><th class=n>Score /100</th><th>Key numbers</th><th>Sources</th></tr></thead><tbody>{rows_m}</tbody></table></section>
<section class=band id=tactics><h2>Growth tactics, ranked (genuine engagement only)</h2>
<table class=stack><thead><tr><th>Tactic</th><th class=n>Impact</th><th class=n>Effort</th><th>How</th></tr></thead><tbody>{rows_tac}</tbody></table>
<p class=dim>Bought or botted views and followers are left out on purpose: Vyro bans botted views and Content Rewards reviews every submission, so they cost payouts and accounts.</p></section>
<section class=band id=data><h2>Where the data lives, for people and AI agents</h2><ul>
<li>Today's full trend board: <a href="{BR}trends/out/{e(T["date"])}/report.md">report.md</a>; machine-readable: <a href="{BR}trends/out/{e(T["date"])}/topics.json">topics.json</a> (topics, creator momentum, questions, sources).</li>
<li>All days: <a href="{TR}trends/out">trends/out</a>; source quality history: <a href="{BR}trends/out/sources.csv">sources.csv</a>.</li>
<li>Monetization scores and evidence: <a href="{BR}monetization/options.yaml">options.yaml</a>, ranking <a href="{BR}monetization/ranking.md">ranking.md</a>.</li>
<li>Settings (countries, creators, seed questions, crisis themes): <a href="{BR}trends/config.yaml">config.yaml</a>.</li>
<li>Daily copies for the clipping agents: <code>/mnt/project-files/trend-research/</code> (latest.md, topics.json, brief).</li>
</ul><p class=dim>Collected with Scrapling in GitHub Actions from Google Trends, Google autocomplete, YouTube feeds of 20 big creators, Hacker News, Wikipedia, Google News and TikTok Creative Center. {errs} collector problems logged this run.</p></section>
</body></html>"""
out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else R / "trends" / "hub.html")
out.write_text(page)
print("wrote", out)
