#!/usr/bin/env python3
"""Print a post as plain HTML for pasting into Medium (or any editor that takes pasted HTML).

Usage: python scraper/medium.py blog/posts/<file>.md > /tmp/post.html
Only tags Medium keeps: h3, p, ul/li, blockquote, a, strong, em. The first h3 is the title.

Medium's "Import a story" page does nothing for our pages, so the post goes in through the
editor: open medium.com/new-story, click the title, then dispatch a paste event carrying this
HTML as text/html on the focused element. Then Story settings > Advanced Settings > Customize
Canonical Link, set to the post's page on our site.
"""
import json
import os
import sys

import blog
from blog import E, inline, ts_seconds

SITE = os.environ.get("CLIPRADAR_SITE_URL", "https://bilalhussainx.github.io/clipradar/").rstrip("/") + "/"


def body_html(md, src):
    out, lines, i = [], md.strip().split("\n"), 0
    url = (src or {}).get("url", "")
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            i += 1
        elif ln.startswith(":::check"):
            d = {}
            i += 1
            while i < len(lines) and lines[i].strip() != ":::":
                k, _, v = lines[i].partition(":")
                d[k.strip()] = v.strip()
                i += 1
            i += 1
            label, _, link = d.get("source", "").partition("|")
            s = f'<a href="{E(link.strip())}">{E(label.strip())}</a>' if link.strip() else E(label.strip())
            out.append(f'<p><strong>The claim:</strong> {inline(d.get("claim", ""))}</p>')
            out.append(f'<p><strong>Verdict: {E(d.get("verdict", ""))}.</strong> {inline(d.get("found", ""))} Source: {s}.</p>')
        elif ln.startswith("## "):
            out.append(f"<h3>{inline(ln[3:])}</h3>")
            i += 1
        elif ln.startswith("> "):
            out.append(f"<blockquote>{inline(ln[2:])}</blockquote>")
            i += 1
        elif ln.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                t = lines[i][2:]
                if t.startswith("[") and "]" in t and t[1:t.index("]")].replace(":", "").isdigit():
                    ts, rest = t[1:t.index("]")], t[t.index("]") + 1:].strip()
                    stamp = f'<a href="{E(url)}&t={ts_seconds(ts)}s">{ts}</a>' if "youtube.com/watch" in url else ts
                    items.append(f"<li><strong>{stamp}</strong> {inline(rest)}</li>")
                else:
                    items.append(f"<li>{inline(t)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
        else:
            out.append(f"<p>{inline(ln)}</p>")
            i += 1
    return "\n".join(out)


def seen_sentence(src):
    """"We watched all of it." only when the post says end to end; otherwise say exactly what was read."""
    seen = src.get("seen", "watched end to end")
    if "end to end" in seen:
        return f"We {E(seen.split()[0])} all of it."
    return f"We {E(seen.replace(',', ''))}."


def main(path):
    raw = open(path, encoding="utf-8").read()
    _, fm, md = raw.split("---", 2)
    meta = json.loads(fm)
    slug = os.path.basename(path)[11:-3]
    page = f"{SITE}brief/{slug}/"
    cfg = json.load(open(os.path.join(blog.BLOG, "config.json"), encoding="utf-8"))
    src = meta.get("source", {})
    parts = [f'<h3>{E(meta.get("title", ""), quote=False)}</h3>',
             f'<p><em>{E(meta.get("dek", ""), quote=False)}</em></p>']
    if src.get("url"):
        parts.append(f'<p>Source: <a href="{E(src["url"])}">{E(src.get("title", ""))}</a>, {E(src.get("channel", ""))}, {E(src.get("length", ""))}. {seen_sentence(src)}</p>')
    for c in meta.get("clips", []):
        links = ", ".join(f'<a href="{E(u)}">{E(k)}</a>' for k, u in c.get("links", {}).items())
        parts.append(f'<p><strong>The clip:</strong> {E(c.get("title", "").rstrip("."))}. Watch it on {links}.</p>')
    parts.append(body_html(md, src))
    sub = cfg.get("newsletter", {}).get("url", "")
    tail = f'<p><em>Originally published at <a href="{page}">{E(cfg.get("name", ""))}</a>.'
    if sub:
        tail += f' Get each breakdown by email: <a href="{E(sub)}">subscribe free</a>.'
    parts.append(tail + "</em></p>")
    print("\n".join(parts))


if __name__ == "__main__":
    main(sys.argv[1])
