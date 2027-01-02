"""Canadian businesses with a website, from Overture Maps Places (CDLA-Permissive-2.0).
Reads only the row groups that touch Canada (about a minute). Usage: places.py out.jsonl"""
import json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import fsspec, pyarrow.parquet as pq

BASE = "https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/"
COLS = ["id", "confidence", "websites", "phones", "addresses", "names.primary",
        "operating_status", "taxonomy.primary"]


def listing(q):
    return urllib.request.urlopen(BASE + "?list-type=2&" + q, timeout=60).read().decode()


def open_pq(key, block):
    return pq.ParquetFile(fsspec.filesystem("http").open(BASE + key, block_size=block))


def groups(key):
    m = open_pq(key, 2**20).metadata
    ix = {m.row_group(0).column(i).path_in_schema: i for i in range(m.num_columns)}
    st = lambda r, n: m.row_group(r).column(ix[n]).statistics
    return key, [r for r in range(m.num_row_groups) if st(r, "bbox.xmax").max > -141
                 and st(r, "bbox.xmin").min < -52 and st(r, "bbox.ymax").max > 41.6]


def read(job):
    key, rgs = job
    f, out = open_pq(key, 2**22), []
    for r in rgs:
        for d in f.read_row_group(r, columns=COLS).to_pylist():
            a = (d["addresses"] or [{}])[0] or {}
            if a.get("country") != "CA" or not d["websites"] or "closed" in (d["operating_status"] or ""):
                continue
            out.append({"id": d["id"], "name": d["names"]["primary"],
                        "cat": (d["taxonomy"] or {}).get("primary"), "url": d["websites"][0],
                        "phone": (d["phones"] or [""])[0], "street": a.get("freeform") or "",
                        "city": a.get("locality") or "", "prov": (a.get("region") or "").replace("CA-", ""),
                        "conf": round(d["confidence"] or 0, 3)})
    return out


def main(path):
    rel = sorted(re.findall(r"<Prefix>release/([^/<]+)/</Prefix>", listing("prefix=release/&delimiter=/")))[-1]
    keys = re.findall(r"<Key>([^<]+)", listing(f"prefix=release/{rel}/theme=places/type=place/"))
    with ThreadPoolExecutor(8) as ex, open(path, "w") as w:
        jobs = [(k, g[i::6]) for k, g in ex.map(groups, keys) for i in range(6) if g[i::6]]
        n = 0
        for rows in ex.map(read, jobs):
            n += len(rows)
            w.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(f"Overture {rel}: {n} Canadian places with a website")


if __name__ == "__main__":
    main(sys.argv[1])
