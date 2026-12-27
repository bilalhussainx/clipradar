#!/usr/bin/env python3
"""Cross-post one Brief post to Bluesky and dev.to from the cloud, so the daily post no longer needs the laptop.

Usage:
  python scraper/crosspost.py blog/posts/<file>.md            # post to every outlet that has its secret set
  python scraper/crosspost.py blog/posts/<file>.md --dry-run  # print what would be sent, send nothing

Outlets and the secrets they need (an outlet whose secret is missing is skipped, not failed):
  Bluesky  BSKY_HANDLE, BSKY_APP_PASSWORD  (an app password from Bluesky Settings > Privacy and security)
  dev.to   DEVTO_API_KEY                   (dev.to Settings > Extensions > DEV Community API Keys)

Both are idempotent: before posting, each checks the account for a post that already links to this page
and does nothing if it finds one, so a re-run never posts twice.

The Bluesky text comes from the post's front matter "social" field when present (keep it under 300
characters including the link); otherwise it is the title plus the link.

Medium and beehiiv are not here: Medium issues no new API tokens, and beehiiv's Create Post endpoint needs
its Pro plan. Those two stay in the browser (Medium through its import tool, which sets the canonical link).
"""
import json
import os
import sys
from datetime import datetime, timezone
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blog  # noqa: E402
import medium  # noqa: E402

SITE = medium.SITE
BSKY = "https://bsky.social/xrpc/"
UA = "big-ideas-brief-crosspost/1.0"


def call(url, data=None, headers=None, method=None, raw=False):
    h = {"User-Agent": UA, **(headers or {})}
    body = None
    if data is not None:
        body = data if raw else json.dumps(data).encode()
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            txt = r.read().decode()
            return json.loads(txt) if txt else {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method or ('POST' if body else 'GET')} {url} -> {e.code}: {e.read().decode()[:400]}")


def load(path):
    raw = open(path, encoding="utf-8").read()
    _, fm, md = raw.split("---", 2)
    meta = json.loads(fm)
    slug = os.path.basename(path)[11:-3]
    meta["slug"], meta["md"] = slug, md
    meta["page"] = f"{SITE}brief/{slug}/"
    card = os.path.join(blog.BLOG, "assets", f"{slug}.png")
    meta["card_path"] = card if os.path.exists(card) else None
    meta["card_url"] = f"{SITE}brief/assets/{slug}.png" if meta["card_path"] else None
    return meta


def bluesky_text(meta):
    link = meta["page"]
    text = meta.get("social") or meta.get("title", "")
    if link not in text:
        room = 300 - len(link) - 1
        if len(text) > room:
            text = text[: room - 3].rsplit(" ", 1)[0] + "..."
        text = f"{text} {link}"
    if len(text) > 300:
        raise SystemExit(f"Bluesky text is {len(text)} characters; the limit is 300. Shorten the 'social' field.")
    return text


def to_bluesky(meta, dry):
    handle, pw = os.environ.get("BSKY_HANDLE"), os.environ.get("BSKY_APP_PASSWORD")
    text = bluesky_text(meta)
    if dry or not (handle and pw):
        print(f"[bluesky] {'dry run' if dry else 'skipped (no BSKY_HANDLE / BSKY_APP_PASSWORD)'}: {text}")
        return
    s = call(BSKY + "com.atproto.server.createSession", {"identifier": handle, "password": pw})
    auth = {"Authorization": f"Bearer {s['accessJwt']}"}
    feed = call(BSKY + f"app.bsky.feed.getAuthorFeed?actor={s['did']}&limit=30", headers=auth)
    for item in feed.get("feed", []):
        ext = (item.get("post", {}).get("record", {}).get("embed") or {}).get("external") or {}
        if ext.get("uri") == meta["page"]:
            print(f"[bluesky] already posted: {item['post']['uri']}")
            return
    b = text.encode()
    start = b.index(meta["page"].encode())
    external = {"uri": meta["page"], "title": meta.get("title", ""), "description": meta.get("dek", "")[:300]}
    if meta["card_path"]:
        img = open(meta["card_path"], "rb").read()
        if len(img) < 1_000_000:
            external["thumb"] = call(BSKY + "com.atproto.repo.uploadBlob", img, raw=True,
                                     headers={**auth, "Content-Type": "image/png"})["blob"]
    record = {
        "$type": "app.bsky.feed.post", "text": text, "langs": ["en"],
        "createdAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "facets": [{"index": {"byteStart": start, "byteEnd": start + len(meta["page"].encode())},
                    "features": [{"$type": "app.bsky.richtext.facet#link", "uri": meta["page"]}]}],
        "embed": {"$type": "app.bsky.embed.external", "external": external},
    }
    r = call(BSKY + "com.atproto.repo.createRecord", {"repo": s["did"], "collection": "app.bsky.feed.post", "record": record}, headers=auth)
    print(f"[bluesky] posted: {r.get('uri')}")


def devto_body(meta):
    """dev.to takes markdown with inline HTML; reuse the Medium HTML so both outlets read the same."""
    src = meta.get("source", {})
    parts = [f'<p><em>{blog.E(meta.get("dek", ""), quote=False)}</em></p>']
    if src.get("url"):
        parts.append(f'<p>Source: <a href="{blog.E(src["url"])}">{blog.E(src.get("title", ""))}</a>, '
                     f'{blog.E(src.get("channel", ""))}, {blog.E(src.get("length", ""))}.</p>')
    for c in meta.get("clips", []):
        links = ", ".join(f'<a href="{blog.E(u)}">{blog.E(k)}</a>' for k, u in c.get("links", {}).items())
        parts.append(f'<p><strong>The clip:</strong> {blog.E(c.get("title", ""))}. Watch it on {links}.</p>')
    parts.append(medium.body_html(meta["md"], src))
    parts.append(f'<p><em>Originally published at <a href="{meta["page"]}">Big Ideas Brief</a>, '
                 f'where every claim links to its source.</em></p>')
    return "\n\n".join(parts)


def devto_tags(meta):
    base = [meta.get("topic", "")] + ["science", "ai", "factcheck"]
    tags = []
    for t in base:
        t = "".join(ch for ch in t.lower() if ch.isalnum())
        if t and t not in tags:
            tags.append(t)
    return tags[:4]


def to_devto(meta, dry):
    key = os.environ.get("DEVTO_API_KEY")
    article = {"title": meta.get("title", "")[:128], "body_markdown": devto_body(meta), "published": True,
               "canonical_url": meta["page"], "description": meta.get("dek", "")[:150], "tags": devto_tags(meta)}
    if meta["card_url"]:
        article["main_image"] = meta["card_url"]
    if dry or not key:
        print(f"[dev.to] {'dry run' if dry else 'skipped (no DEVTO_API_KEY)'}: {article['title']} | tags {article['tags']} "
              f"| canonical {article['canonical_url']} | body {len(article['body_markdown'])} chars")
        return
    auth = {"api-key": key, "Accept": "application/vnd.forem.api-v1+json"}
    for a in call("https://dev.to/api/articles/me/all?per_page=100", headers=auth):
        if a.get("canonical_url") == meta["page"]:
            print(f"[dev.to] already posted: {a.get('url')}")
            return
    r = call("https://dev.to/api/articles", {"article": article}, headers=auth)
    print(f"[dev.to] posted: {r.get('url')}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        raise SystemExit(__doc__)
    m = load(args[0])
    dry = "--dry-run" in sys.argv
    to_bluesky(m, dry)
    to_devto(m, dry)
