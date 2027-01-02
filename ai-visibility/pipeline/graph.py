"""Prepare the Common Crawl domain graph. Two steps, with the edge filter between them (see README).
graph.py match dir   places.jsonl + v.gz -> biz.jsonl, tmap.tsv, targets.txt, n.txt
graph.py load dir    hits.tsv + v.gz     -> a.npy, b.npy, src.tsv"""
import collections, json, subprocess, sys
from facts import domain

rev = lambda d: ".".join(reversed(d.split(".")))


def vertices(d):
    for l in subprocess.Popen(["gzip", "-dc", f"{d}/v.gz"], stdout=subprocess.PIPE, bufsize=1 << 24).stdout:
        yield l.split(b"\t", 2)[1]


def match(d):
    import tldextract
    ex, seen, rows = tldextract.TLDExtract(suffix_list_urls=()), collections.Counter(), {}
    for l in open(f"{d}/places.jsonl"):
        r = json.loads(l)
        h = domain(r["url"])
        k = ex(h).top_domain_under_public_suffix if "." in h else ""
        if not k:
            continue
        seen[k] += 1
        if r["conf"] >= 0.6 and r["cat"] and (k not in rows or r["conf"] > rows[k]["conf"]):
            rows[k] = r | {"domain": k}
    rows = {k: r for k, r in rows.items() if seen[k] <= 3}  # 4+ listings: a chain, portal or directory
    with open(f"{d}/biz.jsonl", "w") as w:
        w.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows.values())
    want, n, hit = {rev(k): k for k in rows}, 0, 0
    with open(f"{d}/targets.txt", "w") as t, open(f"{d}/tmap.tsv", "w") as m:
        for i, v in enumerate(vertices(d)):
            n = i + 1
            k = want.get(v.decode())
            if k:
                hit += 1
                t.write(f"{i}\n")
                m.write(f"{i}\t{k}\n")
    open(f"{d}/n.txt", "w").write(str(n))
    print(len(rows), "independent businesses,", hit, "in the link graph")


def load(d):
    import numpy as np, pyarrow.csv as pc
    t = pc.read_csv(f"{d}/hits.tsv", read_options=pc.ReadOptions(column_names=["a", "b"]), parse_options=pc.ParseOptions(delimiter="\t"))
    a, b = (t[c].to_numpy().astype(np.uint32) for c in "ab")
    np.save(f"{d}/a.npy", a)
    np.save(f"{d}/b.npy", b)
    src = set(np.unique(a).tolist())
    with open(f"{d}/src.tsv", "w") as w:
        w.writelines(f"{i}\t{rev(v.decode())}\n" for i, v in enumerate(vertices(d)) if i in src)
    print(len(a), "links from", len(src), "websites")


if __name__ == "__main__":
    {"match": match, "load": load}[sys.argv[1]](sys.argv[2])
