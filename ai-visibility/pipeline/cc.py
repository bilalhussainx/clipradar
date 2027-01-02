"""Read homepages and robots.txt from the Common Crawl archive, so no business site is contacted.
Usage: cc.py places.jsonl out.jsonl CC-MAIN-YYYY-WW per_category cat,cat,..."""
import asyncio, bisect, collections, gzip, io, json, os, random, sys
import aiohttp
from warcio.archiveiterator import ArchiveIterator
from facts import domain, page_facts, robots_facts

CC = "https://data.commoncrawl.org/"


def surt(d):
    return ",".join(reversed(d.split("."))) + ")/"


class Index:
    """cluster.idx lists the first key of every compressed index block; bisect finds a key's block."""
    def __init__(self, text):
        self.keys, self.loc = [], []
        for l in text.splitlines():
            k, shard, off, ln = l.split("\t")[:4]
            self.keys.append(k)
            self.loc.append((shard, int(off), int(ln)))

    def blocks(self, prefix):
        a = max(bisect.bisect_left(self.keys, prefix + " ") - 1, 0)
        b = bisect.bisect_right(self.keys, prefix + " ~")
        return self.loc[a:max(b, a + 1)][:4]


def lines_for(block, key):
    out = []
    for l in block.decode("utf-8", "replace").splitlines():
        if l.startswith(key + " "):
            out.append(json.loads(l.split(" ", 2)[2]) | {"ts": l.split(" ")[1]})
    return out


async def rng(s, sem, path, off, ln):
    for t in range(4):
        try:
            async with sem, s.get(CC + path, headers={"Range": f"bytes={off}-{off + ln - 1}"}) as r:
                if r.status == 206:
                    return await r.read()
                if r.status not in (429, 500, 502, 503, 504):
                    raise RuntimeError(r.status)
        except (aiohttp.ClientError, asyncio.TimeoutError):
            pass
        await asyncio.sleep(2 ** t)
    raise RuntimeError("archive read failed")


async def record(s, sem, rec):
    raw = await rng(s, sem, rec["filename"], int(rec["offset"]), int(rec["length"]))
    for r in ArchiveIterator(io.BytesIO(raw)):
        if r.rec_type == "response":
            return r.content_stream().read(3_000_000).decode("utf-8", "replace"), r.http_headers.get_header("X-Robots-Tag") or ""
    return "", ""


async def one(s, sem, ix, crawl, p):
    d = p["domain"]
    out = dict(p)
    for what, key in (("robots", surt(d) + "robots.txt"), ("home", surt(d))):
        hits = []
        for shard, off, ln in ix.blocks(key):
            hits += lines_for(gzip.decompress(await rng(s, sem, f"cc-index/collections/{crawl}/indexes/{shard}", off, ln)), key)
        if not hits:
            continue
        ok = [h for h in hits if h["status"] == "200"]
        h = (ok or hits)[-1]
        out[what + "_status"], out["seen"] = h["status"], h["ts"][:8]
        if not ok:
            continue
        txt, xr = await record(s, sem, h)
        if what == "robots":
            out["robots"] = robots_facts(txt, f"https://{d}/")
        else:
            out["page"] = page_facts(txt, xr, p["phone"])
    return out


def sample(src, per, cats):
    rows, seen = collections.defaultdict(dict), collections.Counter()
    for l in open(src):
        r = json.loads(l)
        d = r["domain"] = domain(r["url"])
        seen[d] += 1
        if r["cat"] in cats and r["conf"] >= 0.7 and "." in d:
            rows[r["cat"]].setdefault(d, r)
    random.seed(7)
    out = []
    for c in cats:
        ind = [r for d, r in sorted(rows[c].items()) if seen[d] <= 3]  # 4+ listings: chain, portal or directory
        out += random.sample(ind, min(per, len(ind)))
    return out


async def main(src, dst, crawl, per, cats):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120), trust_env=True) as s:
        cache = f"/tmp/{crawl}.idx"
        if not os.path.exists(cache):
            async with s.get(f"{CC}cc-index/collections/{crawl}/indexes/cluster.idx", timeout=aiohttp.ClientTimeout(total=600)) as r:
                r.raise_for_status()
                open(cache, "wb").write(await r.read())
        ix, sem = Index(open(cache, encoding="utf-8", errors="replace").read()), asyncio.Semaphore(8)
        todo, bad = sample(src, per, cats), 0
        with open(dst, "w") as w:
            for f in asyncio.as_completed([one(s, sem, ix, crawl, p) for p in todo]):
                try:
                    w.write(json.dumps(await f, ensure_ascii=False) + "\n")
                except Exception as e:
                    bad += 1
                    print("skip", type(e).__name__, e, file=sys.stderr) if bad < 6 else None
    print(f"{len(todo)} sites looked up, {bad} failed")


if __name__ == "__main__":
    a = sys.argv
    asyncio.run(main(a[1], a[2], a[3], int(a[4]), a[5].split(",")))
