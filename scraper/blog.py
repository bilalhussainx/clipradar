#!/usr/bin/env python3
"""Build the Big Ideas Brief blog into site/brief/ from blog/posts/*.md.

Runs after build.py. No dependencies: posts are a small Markdown subset with a
JSON front matter block. Also writes an RSS feed and adds the pages to sitemap.xml.

Post format:
    ---
    { "title": "...", "dek": "...", "date": "2026-12-13", "source": {...}, "clips": [...] }
    source.seen is optional ("watched end to end" by default; "read end to end" for a repo or document).
    ---
    ## Heading
    Paragraph with **bold**, *italic* and [links](https://...).
    - [29:13] A timeline line. The timestamp links to that moment in the source.
    > A quote.
    :::check
    claim: What was said
    verdict: Close
    found: What we found
    source: Label | https://...
    :::
    ```text
    A prompt or code. Shown exactly as written, with a Copy button.
    ```

Pages that are not posts live in blog/pages/<name>.md in the same format. They are
served at brief/<name>/ and stay out of the home page and the feed. "noindex": true
also keeps a page out of the sitemap and out of search engines.
"""
import html
import json
import os
import re
import shutil
from datetime import datetime, timezone
from email.utils import format_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOG = os.path.join(ROOT, "blog")
SITE = os.path.join(ROOT, "site")
OUT = os.path.join(SITE, "brief")
SITE_URL = os.environ.get("CLIPRADAR_SITE_URL", "")
E = html.escape


def inline(s):
    s = E(s, quote=False)
    codes = []  # `code` is set aside first, so nothing inside it is treated as markup
    s = re.sub(r"`([^`]+)`", lambda m: codes.append(m.group(1)) or f"\0{len(codes) - 1}\0", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![*\w])\*([^*]+)\*(?![*\w])", r"<em>\1</em>", s)
    return re.sub(r"\0(\d+)\0", lambda m: f"<code>{codes[int(m.group(1))]}</code>", s)


def ts_seconds(ts):
    sec = 0
    for part in ts.split(":"):
        sec = sec * 60 + int(part)
    return sec


def ts_link(ts, src):
    url = (src or {}).get("url", "")
    if "youtube.com/watch" in url:
        return f'<a class="ts" href="{E(url)}&t={ts_seconds(ts)}s" rel="noopener">{ts}</a>'
    return f'<span class="ts">{ts}</span>'


def check_block(lines):
    d = {}
    for ln in lines:
        k, _, v = ln.partition(":")
        d[k.strip()] = v.strip()
    label, _, url = d.get("source", "").partition("|")
    src = f'<a href="{E(url.strip())}" rel="noopener">{E(label.strip())}</a>' if url.strip() else E(label.strip())
    tone = re.sub(r"[^a-z]+", "-", d.get("verdict", "").lower()).strip("-")
    return (f'<div class="check"><div class="claim"><span>The claim</span>{inline(d.get("claim", ""))}</div>'
            f'<div class="found"><span class="verdict v-{tone}">{E(d.get("verdict", ""))}</span>'
            f'{inline(d.get("found", ""))}<div class="src">Source: {src}</div></div></div>')


def render(md, src):
    out, lines, i = [], md.strip().split("\n"), 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            i += 1
        elif ln.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            code = E("\n".join(lines[i + 1:j]), quote=False)
            out.append(f'<div class="code"><button type="button" class="copy">Copy</button><pre><code>{code}</code></pre></div>')
            i = j + 1
        elif ln.startswith(":::check"):
            j = i + 1
            while j < len(lines) and lines[j].strip() != ":::":
                j += 1
            out.append(check_block([x for x in lines[i + 1:j] if x.strip()]))
            i = j + 1
        elif ln.startswith("## "):
            text = ln[3:].strip()
            out.append(f'<h2 id="{re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")}">{inline(text)}</h2>')
            i += 1
        elif ln.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].startswith("> "):
                buf.append(lines[i][2:])
                i += 1
            out.append(f"<blockquote>{inline(' '.join(buf))}</blockquote>")
        elif ln.startswith("- "):
            items, timeline = [], True
            while i < len(lines) and lines[i].startswith("- "):
                item = lines[i][2:].strip()
                m = re.match(r"\[(\d+:\d{2}(?::\d{2})?)\]\s*(.*)", item)
                if m:
                    items.append(f"<li>{ts_link(m.group(1), src)}<span>{inline(m.group(2))}</span></li>")
                else:
                    timeline = False
                    items.append(f"<li>{inline(item)}</li>")
                i += 1
            out.append(f'<ol class="timeline">{"".join(items)}</ol>' if timeline else f'<ul>{"".join(items)}</ul>')
        else:
            buf = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(## |> |- |:::|```)", lines[i]):
                buf.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(buf))}</p>")
    return "\n".join(out)


def load_posts(folder="posts"):
    posts = []
    pdir = os.path.join(BLOG, folder)
    if not os.path.isdir(pdir):
        return posts
    for name in sorted(os.listdir(pdir)):
        if not name.endswith(".md"):
            continue
        with open(os.path.join(pdir, name), encoding="utf-8") as f:
            raw = f.read()
        _, fm, body = raw.split("---\n", 2)
        meta = json.loads(fm)
        meta["slug"] = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", name[:-3])
        meta["body"] = body
        meta["words"] = len(body.split())
        if not meta.get("draft"):
            posts.append(meta)
    posts.sort(key=lambda p: (p.get("date", ""), p["slug"]), reverse=True)
    return posts


def nice_date(d):
    return datetime.strptime(d, "%Y-%m-%d").strftime("%B %-d, %Y")


def follow_html(cfg):
    return "".join(f'<a class="chip" href="{E(c["url"])}" rel="noopener">{E(c["name"])}</a>' for c in cfg["channels"])


def subscribe_html(cfg, over=None):
    n = {**(cfg.get("newsletter") or {}), **(over or {})}
    if n.get("url") and n.get("utm"):
        n["url"] += f'?utm_source=brief&utm_medium=page&utm_campaign={n["utm"]}'
    if n.get("embed_url"):
        form = (f'<iframe class="nl" src="{E(n["embed_url"])}" title="Subscribe to {E(cfg["name"])}" '
                f'loading="lazy" frameborder="0" scrolling="no"></iframe>')
    elif n.get("url"):
        form = f'<a class="btn" href="{E(n["url"])}" rel="noopener">{E(n.get("button", "Subscribe free"))}</a>'
    else:
        form = ""
    return (f'<aside class="sub"><h3>{E(n.get("headline", "Get the next breakdown"))}</h3>'
            f'<p>{E(n.get("pitch", ""))}</p>{form}'
            f'<p class="follow">Watch the clips: {follow_html(cfg)}</p></aside>')


def clip_html(post):
    clips = post.get("clips") or []
    if not clips:
        return ""
    c = clips[0]
    links = "".join(f'<a class="chip" href="{E(u)}" rel="noopener">{E(k)}</a>' for k, u in (c.get("links") or {}).items())
    frame = (f'<div class="short"><iframe src="https://www.youtube-nocookie.com/embed/{E(c["youtube_id"])}" '
             f'title="{E(c["title"])}" loading="lazy" allow="accelerometer; encrypted-media; picture-in-picture" '
             f'allowfullscreen></iframe></div>') if c.get("youtube_id") else ""
    more = "".join(f'<li><a href="{E(x["url"])}" rel="noopener">{E(x["title"])}</a></li>' for x in clips[1:])
    return (f'<section class="clip">{frame}<div><span class="eyebrow">The clip</span><h3>{E(c["title"])}</h3>'
            f'<p>{E(c.get("note", ""))}</p><p class="follow">{links}</p>'
            + (f'<p class="eyebrow">More clips from this source</p><ul>{more}</ul>' if more else "") + "</div></section>")


def page(cfg, title, desc, path, body, extra_head="", root="../"):
    base = SITE_URL
    url = base + "brief/" + path
    canon = f'<link rel="canonical" href="{url}">' if base else ""
    feed = f'<link rel="alternate" type="application/rss+xml" title="{E(cfg["name"])}" href="{base}brief/feed.xml">' if base else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
{canon}{feed}
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:site_name" content="{E(cfg["name"])}"><meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary">{extra_head}
<style>{CSS}</style></head><body>
<header class="top"><a class="brand" href="{root}brief/">{E(cfg["name"])}</a>
<nav><a href="{root}brief/about/">How we do it</a><a href="{root}brief/#subscribe">Subscribe</a></nav></header>
<main>{body}</main>
<footer><p>{E(cfg["name"])} is written by the team behind Big Ideas Clips. {follow_html(cfg)}</p>
<p>We quote short passages for commentary and link every source. Clippers: see live paid campaigns on <a href="{root}">ClipRadar</a>. <a href="{root}brief/feed.xml">RSS</a></p></footer>
</body></html>"""


def main():
    with open(os.path.join(BLOG, "config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    posts = load_posts()
    os.makedirs(OUT, exist_ok=True)
    if os.path.isdir(os.path.join(BLOG, "assets")):
        shutil.copytree(os.path.join(BLOG, "assets"), os.path.join(OUT, "assets"), dirs_exist_ok=True)
    base = SITE_URL
    urls = ["brief/", "brief/about/"]

    for p in posts:
        src = p.get("source") or {}
        mins = max(1, round(p["words"] / 220))
        srcline = (f'<p class="source">Source: <a href="{E(src.get("url", ""))}" rel="noopener">{E(src.get("title", ""))}</a>'
                   f' · {E(src.get("channel", ""))} · {E(src.get("length", ""))} {E(src.get("seen", "watched end to end"))}</p>') if src else ""
        ld = json.dumps({"@context": "https://schema.org", "@type": "Article", "headline": p["title"],
                         "description": p["dek"], "datePublished": p["date"], "dateModified": p.get("updated", p["date"]),
                         "author": {"@type": "Organization", "name": "Big Ideas Clips"},
                         "publisher": {"@type": "Organization", "name": cfg["name"]},
                         "mainEntityOfPage": base + f"brief/{p['slug']}/",
                         "isBasedOn": src.get("url")})
        body = (f'<article><p class="eyebrow">{E(p.get("topic", "Breakdown"))} · {nice_date(p["date"])} · {mins} min read</p>'
                f'<h1>{E(p["title"])}</h1><p class="dek">{E(p["dek"])}</p>{srcline}{clip_html(p)}'
                f'{render(p["body"], src)}</article><div id="subscribe">{subscribe_html(cfg)}</div>')
        img = f"brief/assets/{p['slug']}.png"
        has_img = os.path.exists(os.path.join(BLOG, "assets", p["slug"] + ".png"))
        os.makedirs(os.path.join(OUT, p["slug"]), exist_ok=True)
        with open(os.path.join(OUT, p["slug"], "index.html"), "w", encoding="utf-8") as f:
            f.write(page(cfg, f'{p["title"]} | {cfg["name"]}', p["dek"], p["slug"] + "/", body,
                         f'<meta property="og:type" content="article"><script type="application/ld+json">{ld}</script>'
                         + (f'<meta property="og:image" content="{base}{img}"><meta name="twitter:card" content="summary_large_image">'
                            f'<meta name="twitter:image" content="{base}{img}">' if has_img else ""),
                         root="../../"))
        urls.append(f"brief/{p['slug']}/")

    for p in load_posts("pages"):
        body = (f'<article><p class="eyebrow">{E(p.get("eyebrow", ""))}</p><h1>{E(p["title"])}</h1>'
                f'<p class="dek">{E(p["dek"])}</p>{render(p["body"], None)}</article>'
                f'<div id="subscribe">{"" if p.get("noindex") else subscribe_html(cfg, p.get("subscribe"))}</div>'
                f'<script>{COPY_JS}</script>')
        os.makedirs(os.path.join(OUT, p["slug"]), exist_ok=True)
        with open(os.path.join(OUT, p["slug"], "index.html"), "w", encoding="utf-8") as f:
            f.write(page(cfg, f'{p["title"]} | {cfg["name"]}', p["dek"], p["slug"] + "/", body,
                         '<meta name="robots" content="noindex">' if p.get("noindex") else "", root="../../"))
        if not p.get("noindex"):
            urls.append(f"brief/{p['slug']}/")

    cards = "".join(
        f'<a class="card" href="{E(p["slug"])}/"><span class="eyebrow">{E(p.get("topic", "Breakdown"))} · {nice_date(p["date"])}</span>'
        f'<h2>{E(p["title"])}</h2><p>{E(p["dek"])}</p>'
        f'<span class="source">{E((p.get("source") or {}).get("channel", ""))} · {E((p.get("source") or {}).get("length", ""))} {E((p.get("source") or {}).get("seen", "watched").split()[0])}</span></a>'
        for p in posts)
    home = (f'<section class="hero"><p class="eyebrow">{E(cfg["kicker"])}</p><h1>{E(cfg["tagline"])}</h1>'
            f'<p class="dek">{E(cfg["description"])}</p></section><div class="cards">{cards}</div>'
            f'<div id="subscribe">{subscribe_html(cfg)}</div>')
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(page(cfg, f'{cfg["name"]}: {cfg["tagline"]}', cfg["description"], "", home,
                     '<meta property="og:type" content="website">'))

    with open(os.path.join(BLOG, "about.md"), encoding="utf-8") as f:
        about = f'<article><h1>How we do it</h1>{render(f.read(), None)}</article><div id="subscribe">{subscribe_html(cfg)}</div>'
    os.makedirs(os.path.join(OUT, "about"), exist_ok=True)
    with open(os.path.join(OUT, "about", "index.html"), "w", encoding="utf-8") as f:
        f.write(page(cfg, f'How we do it | {cfg["name"]}', "How Big Ideas Brief breaks down a source: watch all of it, "
                     "map it, check the numbers, link everything.", "about/", about, root="../../"))

    items = "".join(
        f"<item><title>{E(p['title'])}</title><link>{base}brief/{p['slug']}/</link>"
        f"<guid>{base}brief/{p['slug']}/</guid><description>{E(p['dek'])}</description>"
        f"<pubDate>{format_datetime(datetime.strptime(p['date'], '%Y-%m-%d').replace(hour=17, tzinfo=timezone.utc))}</pubDate></item>\n"
        for p in posts)
    with open(os.path.join(OUT, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{E(cfg["name"])}</title>'
                f'<link>{base}brief/</link><description>{E(cfg["description"])}</description>\n{items}</channel></rss>\n')

    sm = os.path.join(SITE, "sitemap.xml")
    if base and os.path.exists(sm):
        with open(sm, encoding="utf-8") as f:
            xml = f.read()
        dates = {f"brief/{p['slug']}/": p.get("updated", p["date"]) for p in posts}
        latest = posts[0]["date"] if posts else datetime.now(timezone.utc).strftime("%Y-%m-%d")
        add = "".join(f"<url><loc>{base}{u}</loc><lastmod>{dates.get(u, latest)}</lastmod></url>\n"
                      for u in urls if f"<loc>{base}{u}</loc>" not in xml)
        with open(sm, "w", encoding="utf-8") as f:
            f.write(xml.replace("</urlset>", add + "</urlset>"))
    print(f"built brief: {len(posts)} posts")


COPY_JS = """
document.querySelectorAll('.copy').forEach(b => b.addEventListener('click', async () => {
  const text = b.parentNode.querySelector('code').textContent;
  try { await navigator.clipboard.writeText(text); }
  catch (e) { // apps' built-in browsers often block the clipboard API
    const t = document.createElement('textarea'); t.value = text; document.body.append(t); t.select();
    document.execCommand('copy'); t.remove();
  }
  b.textContent = 'Copied'; setTimeout(() => b.textContent = 'Copy', 1800);
}));
"""

CSS = """
:root{--bg:#0d0f14;--fg:#eceef3;--mut:#9aa1b3;--card:#151922;--acc:#f2b84b;--line:#252b3a;--ok:#5ef0a0;--warn:#f2b84b;--bad:#ff8577}
@media (prefers-color-scheme: light){:root{--bg:#faf8f4;--fg:#16181d;--mut:#5f6577;--card:#fff;--acc:#9a5b00;--line:#e6e1d8;--ok:#0b7a43;--warn:#9a5b00;--bad:#b3261e}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:18px/1.65 Georgia,'Iowan Old Style','Times New Roman',serif}
a{color:inherit;text-decoration-color:var(--acc);text-underline-offset:3px}
.top,main,footer{max-width:720px;margin:0 auto;padding:0 20px}
.top{display:flex;justify-content:space-between;align-items:center;padding-top:20px;padding-bottom:20px;font:600 15px/1 system-ui,sans-serif}
.brand{text-decoration:none;letter-spacing:.02em} .brand::before{content:"";display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--acc);margin-right:8px}
.top nav a{margin-left:16px;color:var(--mut);text-decoration:none}
.eyebrow{font:600 12px/1.4 system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}
h1{font-size:clamp(30px,6vw,44px);line-height:1.12;margin:0 0 14px;letter-spacing:-.01em;text-wrap:balance}
h2{font-size:26px;line-height:1.2;margin:44px 0 10px} h3{font:700 18px/1.3 system-ui,sans-serif;margin:0 0 6px}
.dek{font-size:21px;color:var(--mut);margin:0 0 14px} .source{font:14px/1.5 system-ui,sans-serif;color:var(--mut)}
.hero{padding:36px 0 12px} .cards{display:grid;gap:16px;margin:20px 0 40px}
.card{display:block;text-decoration:none;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px}
.card:hover{border-color:var(--acc)} .card h2{margin:0 0 8px;font-size:24px} .card p{margin:0 0 10px;color:var(--mut);font-size:17px}
article{padding-top:28px}
blockquote{margin:22px 0;padding:2px 0 2px 18px;border-left:3px solid var(--acc);font-style:italic;font-size:20px}
.clip{display:flex;gap:20px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin:26px 0;font:15px/1.5 system-ui,sans-serif}
.clip ul{margin:4px 0 0;padding-left:18px} .short{flex:0 0 200px;aspect-ratio:9/16;border-radius:10px;overflow:hidden;background:#000}
.short iframe{width:100%;height:100%;border:0}
@media (max-width:560px){.clip{flex-direction:column;align-items:stretch}.short{flex:none;width:min(260px,100%);margin:0 auto}}
.chip{display:inline-block;font:600 13px/1 system-ui,sans-serif;border:1px solid var(--line);border-radius:999px;padding:7px 12px;margin:4px 6px 0 0;text-decoration:none}
.chip:hover{border-color:var(--acc)} .follow{margin:10px 0 0}
.timeline{list-style:none;padding:0;margin:16px 0;border-left:2px solid var(--line)}
.timeline li{display:flex;gap:14px;padding:7px 0 7px 16px;font-size:17px;line-height:1.5}
.ts{flex:0 0 52px;font:600 13px/1.9 ui-monospace,Menlo,monospace;color:var(--acc);text-decoration:none}
.check{display:grid;grid-template-columns:1fr 1.3fr;gap:0;border:1px solid var(--line);border-radius:12px;overflow:hidden;margin:14px 0;font:15px/1.5 system-ui,sans-serif}
.check>div{padding:14px 16px} .claim{background:var(--card);border-right:1px solid var(--line)}
.claim span{display:block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);margin-bottom:4px}
.verdict{display:table;font-weight:700;font-size:12px;letter-spacing:.04em;text-transform:uppercase;border:1px solid currentColor;border-radius:6px;padding:2px 7px;margin:0 0 8px;color:var(--warn)}
.v-close,.v-holds-up,.v-confirmed{color:var(--ok)} .v-overstated,.v-not-a-ban,.v-out-of-date{color:var(--bad)}
.src{font-size:13px;color:var(--mut);margin-top:8px}
@media (max-width:560px){.check{grid-template-columns:1fr}.claim{border-right:0;border-bottom:1px solid var(--line)}}
.sub{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px;margin:44px 0;font:16px/1.5 system-ui,sans-serif}
.sub p{color:var(--mut);margin:0 0 12px} .nl{width:100%;height:60px;border:0}
.btn{display:inline-block;background:var(--acc);color:var(--bg);font-weight:700;padding:11px 18px;border-radius:9px;text-decoration:none}
code{font:.86em/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;overflow-wrap:anywhere}
.code{position:relative;background:var(--card);border:1px solid var(--line);border-radius:12px;margin:16px 0 26px}
.code pre{margin:0;padding:58px 18px 18px;max-height:440px;overflow:auto;white-space:pre-wrap} .code code{font-size:14px;line-height:1.6}
.copy{position:absolute;top:10px;right:10px;min-height:40px;padding:0 18px;border:0;border-radius:9px;background:var(--acc);color:var(--bg);font:700 15px/1 system-ui,sans-serif;cursor:pointer}
footer{padding-top:8px;padding-bottom:40px;font:13px/1.6 system-ui,sans-serif;color:var(--mut);border-top:1px solid var(--line);margin-top:20px}
"""

if __name__ == "__main__":
    main()
