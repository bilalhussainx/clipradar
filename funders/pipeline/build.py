#!/usr/bin/env python3
"""Build the static Funder Finder Canada site into funders/site/ from funders/data/."""
import json, os, re, shutil, statistics, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import CATS, PROVS, DES, money, slug
from shell import E, page

SITE = lib.SITE


def w(path, text):
    p = os.path.join(SITE, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


ARTICLE = re.compile(r"^(the|la|le|les|an|a)\s+|^l['’]\s*")


def norm_keys(name):
    """Name-file keys for the lookup: first letter of the name, and of the name without a leading article,
    so 'Ottawa Food Bank' finds 'The Ottawa Food Bank' (the page's key() strips the same articles)."""
    n = name.lower().strip()
    return {norm_key(n), norm_key(ARTICLE.sub("", n) or n)}


def norm_key(name):
    for ch in name.lower():
        if ch.isalnum() and ch.isascii():
            return ch
    return "0"


def main():
    ch, gifts, dirs = lib.load()
    ix = lib.Index(ch, gifts, dirs)
    years = sorted({g[0] for g in gifts})
    for sub in ("data", "f", "c", "causes", "h"):
        shutil.rmtree(os.path.join(SITE, sub), ignore_errors=True)

    # ---------- giver pages ----------
    gslug = {}
    stats = {}
    for g in ix.by_giver:
        st = ix.giver_stats(g)
        if st["total"] >= 50000 and g in ch:
            stats[g] = st
    used = set()
    for g in sorted(stats, key=lambda g: -stats[g]["total"]):
        s = slug(ch[g]["name"].split(" / ")[0])
        if s in used:
            s = f"{s}-{g}"
        used.add(s)
        gslug[g] = s

    def glink(g):
        n = E(ch[g]["name"]) if g in ch else g
        return f'<a href="/funders/f/{gslug[g]}/">{n}</a>' if g in gslug else n

    for g, s in gslug.items():
        c, st = ch[g], stats[g]
        top = defaultdict(int)
        for y, d, a in ix.by_giver[g]:
            top[d] += a
        toprec = sorted(top.items(), key=lambda x: -x[1])[:10]
        name = c["name"]
        yr = " · ".join(f"{y}: {money(st['byyear'].get(y, 0))}" for y in years)
        cats = "".join(f'<span class="pill">{E(CATS.get(k, k))} {round(100*v/max(st["total"],1))}%</span>' for k, v in st["cats"][:6])
        provs = ", ".join(f"{PROVS.get(k, k)} {round(100*v/max(st['total'],1))}%" for k, v in st["provs"][:4])
        dl = "".join(f"<li>{E(n)}{(' – ' + E(p)) if p else ''}</li>" for n, p in dirs.get(g, [])[:12])
        rows = "".join(f'<tr><td>{E(ch[d]["name"]) if d in ch else d}<div class="muted small">{E(ch[d]["city"]) if d in ch else ""}{", " + ch[d]["prov"] if d in ch else ""} · {E(CATS.get(ch[d]["cat"], "")) if d in ch else ""}</div></td><td class="n">{money(a)}</td></tr>' for d, a in toprec)
        ded = ('<p class="card small"><b>Note:</b> this foundation gives most of its money to one or a few related charities, so it is unlikely to accept outside requests.</p>' if g in ix.dedicated else "")
        body = f"""<h1>Who does {E(name)} fund?</h1>
<p class="lead">{E(DES.get(c['des'], 'Charity'))} in {E(c['city'])}, {E(PROVS.get(c['prov'], c['prov']))}. It reported {st['n']:,} gifts to {st['recipients']:,} charities, totalling {money(st['total'])} across {years[0]}–{years[-1]}.</p>
{ded}<div class="grid3"><div class="card"><div class="muted small">Typical gift (median)</div><div class="stat">{money(st['median'])}</div></div>
<div class="card"><div class="muted small">Largest gift</div><div class="stat">{money(st['max'])}</div></div>
<div class="card"><div class="muted small">Charities funded</div><div class="stat">{st['recipients']:,}</div></div></div>
<div class="card"><b>Giving by year:</b> {yr}<br><b>Causes funded:</b> {cats}<br><b>Where the money goes:</b> {E(provs)}</div>
<h2>Largest recipients, {years[0]}–{years[-1]}</h2><div class="tablewrap"><table><tr><th>Charity</th><th class="n">Total</th></tr>{rows}</table></div>
{'<h2>Directors and officers</h2><ul class="list">' + dl + '</ul>' if dl else ''}
<div class="card"><h3>Is {E(name)} a good prospect for you?</h3><p>Get a ranked list of the 100 foundations most likely to fund a charity like yours, based on who funded your peers, how recently and how much. Foundations already funding you are listed separately.</p>
<a class="btn" href="/funders/#report">Get my Funder Prospect Report – $49</a> <a class="btn alt" href="/funders/#lookup">Free lookup</a></div>
<p class="muted small">CRA registration number {g}RR. Figures are gifts to qualified donees reported on {E(name)}'s T3010 returns.</p>"""
        title = f"{name} grants: who they fund and how much ({years[0]}–{years[-1]})"
        desc = f"{name} gave {money(st['total'])} to {st['recipients']} charities in {years[0]}–{years[-1]}. Typical gift {money(st['median'])}. See recipients, causes, provinces and directors."
        w(f"f/{s}/index.html", page(title, desc, body, f"f/{s}/", schema={"@context": "https://schema.org", "@type": "Organization", "name": name,
                                                                        "address": {"@type": "PostalAddress", "addressLocality": c["city"], "addressRegion": c["prov"], "addressCountry": "CA"}}))

    # ---------- cause x province pages ----------
    agg = defaultdict(lambda: defaultdict(float))
    cnt = defaultdict(lambda: defaultdict(set))
    amt = defaultdict(lambda: defaultdict(list))
    for y, g, d, a in gifts:
        dc = ch.get(d)
        if not dc or g not in ch or lib.is_conduit(ch[g]) or g in ix.dedicated:
            continue
        k = (dc["cat"], dc["prov"])
        agg[k][g] += lib.YEARW.get(y, .5)
        cnt[k][g].add(d)
        amt[k][g].append(a)
    cause_index = defaultdict(list)
    teaser = {}
    for (cat, prov), gg in agg.items():
        if cat not in CATS or prov not in PROVS or cat == "0210":
            continue
        ranked = []
        for g, r in gg.items():
            fc, fp = ix._profile(g)
            ranked.append((r * (0.25 + fc.get(cat, 0)) * (0.1 + fp.get(prov, 0)), g))
        ranked.sort(reverse=True)
        ranked = ranked[:25]
        if len(ranked) < 5:
            continue
        cs, ps = slug(CATS[cat]), slug(PROVS[prov])
        path = f"c/{cs}-{ps}/"
        cause_index[cat].append((prov, path, len(gg)))
        teaser[f"{cat}-{prov}"] = [[ch[g]["name"], gslug.get(g, ""), len(cnt[(cat, prov)][g]), int(statistics.median(amt[(cat, prov)][g]))] for _, g in ranked[:5]]
        rows = "".join(f'<tr><td>{i+1}</td><td>{glink(g)}<div class="muted small">{E(ch[g]["city"])}, {ch[g]["prov"]} · {E(DES.get(ch[g]["des"], ""))}</div></td><td class="n">{len(cnt[(cat, prov)][g])}</td><td class="n">{money(statistics.median(amt[(cat, prov)][g]))}</td></tr>' for i, (_, g) in enumerate(ranked))
        nm = CATS[cat]
        body = f"""<h1>Foundations that fund {E(nm)} charities in {E(PROVS[prov])}</h1>
<p class="lead">The 25 funders that gave most often to {E(nm)} charities in {E(PROVS[prov])} in {years[0]}–{years[-1]}, weighted toward recent gifts and toward funders that focus on this cause and province. {len(gg):,} funders gave to this group in total.</p>
<div class="tablewrap"><table><tr><th>#</th><th>Funder</th><th class="n">Charities funded</th><th class="n">Typical gift</th></tr>{rows}</table></div>
<div class="card"><h3>Want the list made for your charity?</h3><p>Your Funder Prospect Report ranks 100 foundations by how many charities like yours they funded, how recently and how much, removes the ones already funding you, and adds directors and a spreadsheet.</p>
<a class="btn" href="/funders/#report">Get my report – $49</a></div>"""
        w(path + "index.html", page(f"Foundations that fund {nm} charities in {PROVS[prov]} ({years[-1]})",
                                     f"Top 25 foundations and funders giving to {nm} charities in {PROVS[prov]}, ranked from CRA T3010 data {years[0]}–{years[-1]}, with typical gift sizes.", body, path))
    ci = "".join(f'<h3>{E(CATS[c].capitalize())}</h3><p>' + " · ".join(f'<a href="/funders/{p}">{E(PROVS[pr])}</a>' for pr, p, _ in sorted(v)) + "</p>" for c, v in sorted(cause_index.items(), key=lambda x: CATS[x[0]]))
    w("causes/index.html", page("Canadian foundations by cause and province", "Browse the foundations that fund each type of charity in each province, ranked from CRA data.",
                                f"<h1>Funders by cause and province</h1><p class='lead'>Pick a cause and province to see who funds it.</p>{ci}", "causes/"))

    cpaths = {p for v in cause_index.values() for _, p, _ in v}
    # ---------- "who funds <charity>" pages (charities with 10+ funders) ----------
    hslug, hused = {}, set(used)
    for d, rows in ix.by_donee.items():
        if d not in ch or len({g for _, g, _ in rows}) < 10:
            continue
        s = slug(ch[d]["name"].split(" / ")[0])
        if s in hused:
            s = f"{s}-{d}"
        hused.add(s)
        hslug[d] = s
    for d, s in hslug.items():
        c = ch[d]
        per = defaultdict(lambda: [0, set()])
        for y, g, a in ix.by_donee[d]:
            per[g][0] += a
            per[g][1].add(y)
        fl = sorted(per.items(), key=lambda x: -x[1][0])
        tot = sum(v[0] for _, v in fl)
        nf = sum(1 for g, _ in fl if g in ch and ch[g]["des"] in ("A", "B"))
        rows = "".join(f'<tr><td>{glink(g)}<div class="muted small">{E(ch[g]["city"]) if g in ch else ""}{", " + ch[g]["prov"] if g in ch else ""} · {E(DES.get(ch[g]["des"], "")) if g in ch else ""}</div></td><td>{", ".join(map(str, sorted(ys)))}</td><td class="n">{money(a)}</td></tr>' for g, (a, ys) in fl[:40])
        cat = CATS.get(c["cat"], "")
        cl = f"c/{slug(cat)}-{slug(PROVS.get(c['prov'], ''))}/" if cat and c["prov"] in PROVS else ""
        cl = cl if cl in cpaths else ""
        name = c["name"]
        body = f"""<h1>Who funds {E(name)}?</h1>
<p class="lead">{E(name)} ({E(c['city'])}, {E(PROVS.get(c['prov'], c['prov']))}) received {money(tot)} from {len(fl):,} charities and foundations in {years[0]}–{years[-1]}, {nf:,} of them public or private foundations. Gifts as reported on the givers' CRA T3010 returns.</p>
<div class="tablewrap"><table><tr><th>Funder</th><th>Years</th><th class="n">Total</th></tr>{rows}</table></div>
<div class="card"><h3>Raising money for a charity like {E(name)}?</h3><p>The Funder Prospect Report finds the 100 foundations that fund charities like yours, ranked by how often, how recently and how much, with the ones already funding you removed.</p>
<a class="btn" href="/funders/#report">Get my Funder Prospect Report – $49</a> <a class="btn alt" href="/funders/r/sample/">See a sample</a></div>
{f'<p>More: <a href="/funders/{cl}">foundations that fund {E(cat)} charities in {E(PROVS[c["prov"]])}</a></p>' if cl else ''}
<p class="muted small">CRA registration number {d}RR. Figures exclude gifts between associated charities and gifts under $250.</p>"""
        w(f"h/{s}/index.html", page(f"Who funds {name}? Donors and foundation grants ({years[0]}–{years[-1]})",
                                    f"{len(fl)} foundations and charities gave {money(tot)} to {name} in {years[0]}–{years[-1]}. See each funder, the years and the amounts, from CRA data.", body, f"h/{s}/"))

    # ---------- data for the free lookup ----------
    names = defaultdict(list)
    for b, c in ch.items():
        for k in norm_keys(c["name"]):
            names[k].append([b, c["name"], c["city"], c["prov"], c["cat"]])
    for k, v in names.items():
        v.sort(key=lambda x: x[1].lower())
        w(f"data/n/{k}.json", json.dumps(v, separators=(",", ":"), ensure_ascii=False))
    shards = defaultdict(dict)
    for d, rows in ix.by_donee.items():
        per = defaultdict(lambda: [0, set()])
        for y, g, a in rows:
            per[g][0] += a
            per[g][1].add(y)
        shards[d[:3]][d] = sorted([[ch[g]["name"], gslug.get(g, ""), sorted(ys), tot] for g, (tot, ys) in per.items()], key=lambda x: -x[3])[:60]
    for k, v in shards.items():
        w(f"data/d/{k}.json", json.dumps(v, separators=(",", ":"), ensure_ascii=False))
    w("data/teaser.json", json.dumps(teaser, separators=(",", ":"), ensure_ascii=False))
    w("data/meta.json", json.dumps({"years": years, "charities": len(ch), "gifts": len(gifts), "funders": len(ix.by_giver),
                                     "cats": CATS, "provs": PROVS}, separators=(",", ":")))

    # ---------- home, thanks, sample, sitemap ----------
    import home
    w("index.html", home.render(years, len(ch), len(gifts), len(ix.by_giver), gslug, ch))
    w("thanks/index.html", home.thanks())
    urls = ["", "causes/"] + [p for v in cause_index.values() for _, p, _ in v] + [f"f/{s}/" for s in gslug.values()] + [f"h/{s}/" for s in hslug.values()]
    w("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
      "".join(f"<url><loc>{lib.BASE_URL}/{u}</loc></url>" for u in urls) + "</urlset>")
    from shell import CSS
    w("s.css", CSS)
    w("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {lib.BASE_URL}/sitemap.xml\n")
    print("pages: giver", len(gslug), "charity", len(hslug), "cause", sum(len(v) for v in cause_index.values()))
    if len(sys.argv) > 1 and sys.argv[1] == "--sample":
        import report
        report.build_sample(ix)


if __name__ == "__main__":
    main()
