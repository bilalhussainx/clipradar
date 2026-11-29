#!/usr/bin/env python3
"""Turn raw CRA T3010 CSVs (funders/raw/<year>/) into compact files in funders/data/ that the site builder uses.

charities.csv  one row per charity (latest year): bn,name,city,prov,cat,sub,des,year,revenue,gifts_out,web,program
gifts.csv      year,giver,donee,amount  (grants from foundations or big givers to other charities; associated gifts dropped)
directors.csv  bn,name,position  (foundations only, latest year)
"""
import csv, os, re, sys
from collections import defaultdict

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(ROOT, "raw"), os.path.join(ROOT, "data")
YEARS = sorted(d for d in os.listdir(RAW) if d.isdigit())


def rows(year, name):
    p = os.path.join(RAW, year, name + ".csv")
    if not os.path.exists(p):
        return
    with open(p, newline="", encoding="utf-8-sig", errors="replace") as f:
        yield from csv.DictReader(f)


def bn9(x):
    m = re.match(r"\s*(\d{9})", x or "")
    return m.group(1) if m else ""


def num(x):
    try:
        return float(str(x).replace(",", "").strip() or 0)
    except ValueError:
        return 0.0


def clean(s, n=None):
    s = re.sub(r"\s+", " ", (s or "").strip())
    return s[:n] if n else s


def main():
    os.makedirs(OUT, exist_ok=True)
    ch = {}
    for y in YEARS:  # later years overwrite
        for r in rows(y, "ident"):
            b = bn9(r["BN"])
            if not b:
                continue
            name = clean(r.get("Account Name") or r.get("Legal Name"))
            if name.isupper():
                name = name.title()
            ch[b] = {"bn": b, "name": name, "city": clean(r.get("City")).title(), "prov": clean(r.get("Province")),
                     "cat": clean(r.get("Category")), "sub": clean(r.get("Sub Category")), "des": clean(r.get("Designation")),
                     "year": y, "revenue": 0, "gifts_out": 0, "web": "", "program": ""}
        fin_d = list(rows(y, "financial_d_and_schedule_6"))
        if fin_d and y == YEARS[0]:
            print("financial_d columns:", list(fin_d[0].keys())[:40])
        for r in fin_d:
            b = bn9(r["BN"])
            if b in ch:
                ch[b]["revenue"] = int(num(r.get("4700")))
                ch[b]["gifts_out"] = int(num(r.get("5050")))
        for r in rows(y, "financial_section_a_b_and_c"):
            b = bn9(r["BN"])
            if b in ch:
                desc = " ".join(clean(r.get(f"Program #{i} Desc")) for i in (1, 2, 3)).strip()
                if desc:
                    ch[b]["program"] = clean(desc, 300)
                for k, v in r.items():
                    if v and re.match(r"^(https?://|www\.)", v.strip(), re.I):
                        ch[b]["web"] = clean(v, 120)
                        break
        progs = defaultdict(str)
        for r in rows(y, "new_ongoing_programs"):
            b = bn9(r["BN"])
            if b in ch and len(progs[b]) < 300:
                progs[b] = clean(progs[b] + " " + clean(r.get("Description")), 300)
        for b, t in progs.items():
            if t and len(t) > len(ch[b]["program"]):
                ch[b]["program"] = t

    cols = ["bn", "name", "city", "prov", "cat", "sub", "des", "year", "revenue", "gifts_out", "web", "program"]
    with open(os.path.join(OUT, "charities.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        for b in sorted(ch):
            w.writerow(ch[b])
    print("charities", len(ch))

    n = 0
    with open(os.path.join(OUT, "gifts.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["year", "giver", "donee", "amount"])
        for y in YEARS:
            agg = defaultdict(float)
            for r in rows(y, "qualified_donees"):
                if (r.get("Associated") or "").strip().upper() == "Y":
                    continue
                g, d = bn9(r["BN"]), bn9(r.get("Donee BN"))
                amt = num(r.get("Total Gifts"))
                if not g or not d or g == d or amt < 250:
                    continue
                gi = ch.get(g)
                if not gi:
                    continue
                if gi["des"] not in ("A", "B") and gi["gifts_out"] < 100000:
                    continue
                agg[(g, d)] += amt
            for (g, d), a in agg.items():
                w.writerow([y, g, d, int(a)])
                n += 1
    print("gifts", n)

    found = {b for b, c in ch.items() if c["des"] in ("A", "B") or c["gifts_out"] >= 100000}
    seen = {}
    for y in YEARS:
        for r in rows(y, "directors"):
            b = bn9(r["BN"])
            if b in found and not (r.get("End Date") or "").strip():
                nm = clean(f'{r.get("First Name","")} {r.get("Last Name","")}').title()
                seen[(b, nm)] = clean(r.get("Position")).title()
    with open(os.path.join(OUT, "directors.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bn", "name", "position"])
        for (b, nm), pos in sorted(seen.items()):
            w.writerow([b, nm, pos])
    print("directors", len(seen))


if __name__ == "__main__":
    main()
