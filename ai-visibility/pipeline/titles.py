"""Homepage titles of the linking websites, from the Common Crawl archive.
Usage: titles.py domains.txt out.json CC-MAIN-YYYY-WW"""
import asyncio, gzip, html, json, os, re, sys
import aiohttp
from cc import CC, Index, lines_for, record, rng, surt


async def title(s, sem, ix, crawl, d):
    key, hits = surt(d), []
    for shard, off, ln in ix.blocks(key):
        hits += lines_for(gzip.decompress(await rng(s, sem, f"cc-index/collections/{crawl}/indexes/{shard}", off, ln)), key)
    ok = [h for h in hits if h["status"] == "200"]
    if not ok:
        return d, None
    t, _ = await record(s, sem, ok[-1])
    g = lambda p: html.unescape(re.sub(r"\s+", " ", (re.findall(p, t) or [""])[0])).strip()[:200]
    return d, [g(r"(?is)<title[^>]*>(.*?)</title>"), g(r'(?is)<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)')]


async def main(src, dst, crawl):
    ix, out = Index(open(f"/tmp/{crawl}.idx", encoding="utf-8", errors="replace").read()), {}
    if os.path.exists(dst):
        out = json.load(open(dst))
    todo = [d for d in open(src).read().split() if not out.get(d)]
    sem = asyncio.Semaphore(8)
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90), trust_env=True) as s:
        for i in range(0, len(todo), 500):
            for r in await asyncio.gather(*(title(s, sem, ix, crawl, d) for d in todo[i:i + 500]), return_exceptions=True):
                if isinstance(r, tuple):
                    out[r[0]] = r[1]
            json.dump(out, open(dst, "w"), ensure_ascii=False)
    print(len(out), "looked up,", sum(bool(v and v[0]) for v in out.values()), "with a title")

asyncio.run(main(*sys.argv[1:]))
