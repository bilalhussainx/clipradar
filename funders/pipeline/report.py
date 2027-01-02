#!/usr/bin/env python3
"""Funder Prospect Report for one charity: funders/site/r/<id>/index.html + report.csv.
Usage: python report.py <BN or charity name> [<id>]"""
import csv, hashlib, io, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import CATS, PROVS, DES, money
from shell import E, page


def resolve(ix, text, city=""):
    """Find the charity a buyer typed: 9-digit BN, or best name match (optionally helped by city)."""
    text = (text or "").strip()
    m = re.search(r"\b(\d{9})", text.replace(" ", ""))
    if m and m.group(1) in ix.ch:
        return m.group(1)
    def toks(s):
        return [t for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in ("the", "of", "inc", "and", "de", "la", "le", "du", "des", "society", "foundation", "association")]
    q = toks(text)
    if not q:
        return None
    cityl = (city or "").lower()
    best, bs = None, 0
    for b, c in ix.ch.items():
        n = c["name"].lower()
        if q[0] not in n:
            continue
        nt = set(toks(n))
        hit = sum(1 for t in q if t in nt)
        if hit == 0:
            continue
        sc = hit / len(q) - 0.02 * abs(len(nt) - len(q))
        if cityl and c["city"].lower() in cityl:
            sc += 0.15
        if c["revenue"]:
            sc += 0.01
        if sc > bs:
            best, bs = b, sc
    return best if bs >= 0.6 else None


def build(ix, bn, rid, title_suffix="", write=True):
    """Build the report. write=True saves it under site/r/<rid>/ (public sample only);
    write=False returns (html, csv) for private storage."""
    ch = ix.ch
    me = ch[bn]
    res, ex = ix.match(bn, 100)
    out = os.path.join(lib.SITE, "r", rid)
    buf = io.StringIO()
    wr = csv.writer(buf)
    wr.writerow(["rank", "funder", "registration_number", "type", "city", "province", "peers_funded", "grants_to_peers",
                 "typical_gift", "largest_gift_to_peers", "share_to_your_cause", "share_in_your_province", "total_given_all_causes",
                 "directors", "profile"])
    rows = []
    for i, r in enumerate(res, 1):
        g = ch[r["bn"]]
        st = ix.giver_stats(r["bn"])
        dl = "; ".join(f"{n} ({p})" if p else n for n, p in ix.dirs.get(r["bn"], [])[:6])
        sl = lib.slug(g['name'].split(' / ')[0])
        prof = f"{lib.BASE_URL}/f/{sl}/" if os.path.exists(os.path.join(lib.SITE, "f", sl)) else ""
        wr.writerow([i, g["name"], r["bn"] + "RR0001", DES.get(g["des"], ""), g["city"], g["prov"], r["peers"], r["grants"],
                     int(r["median"]), r["max"], f"{r['cat_share']:.0%}", f"{r['prov_share']:.0%}", st["total"], dl, prof])
        rows.append(f"""<tr><td>{i}</td><td><b>{E(g['name'])}</b><div class="muted small">{E(g['city'])}, {g['prov']} · {E(DES.get(g['des'],''))}</div>
<div class="small">{E(dl) if dl else ''}</div></td><td class="n">{r['peers']}</td><td class="n">{money(r['median'])}</td><td class="n">{money(r['max'])}</td>
<td class="n">{r['cat_share']:.0%}</td><td class="n">{r['prov_share']:.0%}</td></tr>""")
    exrows = "".join(f"<tr><td>{E(ch[e['bn']]['name']) if e['bn'] in ch else e['bn']}</td><td>{', '.join(map(str, e['years']))}</td><td class='n'>{money(e['total'])}</td></tr>" for e in ex)
    years = sorted(lib.YEARW)
    body = f"""<p class="muted small">Funder Prospect Report{E(title_suffix)}</p>
<h1>{E(me['name'])}</h1>
<p class="lead">{E(me['city'])}, {E(PROVS.get(me['prov'], me['prov']))} · CRA category: {E(CATS.get(me['cat'], me['cat']))}. The {len(res)} funders below gave to charities like yours in {years[0]}–{years[-1]} and have not funded you in that period.</p>
<p><a class="btn" href="report.csv" download>Download spreadsheet (CSV)</a> <button class="btn alt" onclick="print()">Save as PDF</button></p>
<div class="card small"><b>How to read this.</b> <i>Peers funded</i>: how many charities like yours (same CRA category, or similar programs when your category is a poor fit) this funder gave to, your province first. <i>Typical gift</i>: the median gift to those peers. <i>Cause</i> and <i>province</i>: the share of the funder's giving that goes to your cause and to your province; high numbers mean a better fit. Check each funder's website for guidelines before applying; many private foundations only fund charities they already know, so a warm introduction through a director helps.</div>
<div class="tablewrap"><table><tr><th>#</th><th>Funder and directors</th><th class="n">Peers funded</th><th class="n">Typical gift</th><th class="n">Largest</th><th class="n">Cause</th><th class="n">Province</th></tr>{''.join(rows)}</table></div>
<h2>Funders you already have</h2>{('<div class="tablewrap"><table><tr><th>Funder</th><th>Years</th><th class="n">Total to you</th></tr>' + exrows + '</table></div>') if exrows else '<p class="muted">No foundation or charity gifts to you appear in the CRA data for these years.</p>'}
<p class="muted small">Built from CRA T3010 open data, {years[0]}–{years[-1]}. Questions or a wrong match? Reply to your receipt email or write to collaboration@bilalhussain.dev.</p>"""
    html = page(f"Funder Prospect Report: {me['name']}", "Private report.", body, f"r/{rid}/").replace('<link rel="canonical"', '<meta name="robots" content="noindex,nofollow"><link rel="canonical"')
    if not write:
        return html, buf.getvalue(), len(res)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "report.csv"), "w", newline="", encoding="utf-8") as f:
        f.write(buf.getvalue())
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    return out, len(res)


def rid_for(session_id):
    return hashlib.sha256(session_id.encode()).hexdigest()[:24]


def build_sample(ix):
    """Public sample report for the landing page."""
    b = resolve(ix, "Toronto Consort", "Toronto")
    if b:
        build(ix, b, "sample", " (sample)")


if __name__ == "__main__":
    ch, gifts, dirs = lib.load()
    ix = lib.Index(ch, gifts, dirs)
    b = resolve(ix, sys.argv[1], sys.argv[3] if len(sys.argv) > 3 else "")
    print("resolved", b, ix.ch[b]["name"] if b else None)
    if b:
        print(build(ix, b, sys.argv[2] if len(sys.argv) > 2 else "test"))
