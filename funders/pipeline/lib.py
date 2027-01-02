"""Shared data loading and funder matching for Funder Finder Canada."""
import csv, math, os, re, statistics
from collections import defaultdict

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SITE = os.path.join(ROOT, "site")
BASE_URL = "https://bilalhussain.dev/funders"
PAY_URL = "https://buy.stripe.com/eVqbJ020kaqZ8GD8po6oo06"

CATS = {
    "0001": "poverty relief", "0002": "poverty relief (foundations)", "0010": "schools and colleges",
    "0011": "support of schools and education", "0012": "arts education", "0013": "education",
    "0014": "research", "0015": "education (foundations)", "0030": "Christian ministries", "0040": "Islamic organizations",
    "0050": "Jewish organizations", "0060": "other faith organizations", "0070": "support of religion",
    "0080": "interfaith organizations", "0090": "religion (foundations)", "0100": "hospitals and core health care",
    "0110": "supportive health care", "0120": "health protection and prevention", "0130": "health care products",
    "0140": "complementary health care", "0150": "seniors and relief of the aged", "0155": "human rights",
    "0160": "community resources", "0170": "environment", "0175": "agriculture", "0180": "animal welfare",
    "0190": "arts and culture", "0200": "public amenities, sports and recreation", "0210": "foundations",
    "0215": "national arts service organizations",
}
PROVS = {"ON": "Ontario", "QC": "Quebec", "BC": "British Columbia", "AB": "Alberta", "MB": "Manitoba",
         "SK": "Saskatchewan", "NS": "Nova Scotia", "NB": "New Brunswick", "NL": "Newfoundland and Labrador",
         "PE": "Prince Edward Island", "YT": "Yukon", "NT": "Northwest Territories", "NU": "Nunavut"}
DES = {"A": "Public foundation", "B": "Private foundation", "C": "Charity"}
# donor-advised-fund platforms and payment conduits: they pass donors' money through, nobody can apply to them
CONDUIT = re.compile(r"canadahelps|paypal giving|benevity|charitable impact|chimp foundation|strategic charitable|"
                     r"aqueduct foundation|gift funds canada|fidelity|private giving foundation|donor.advised|"
                     r"amazonsmile|united charitable|charities aid foundation|canadian online giving|benefaction foundation|"
                     r"abundance canada|raymond james canada foundation|link charity canada|^canada gives|blue sea philanthropy|"
                     r"giving fund|gift fund|givewell|endaoment|national philanthropic trust", re.I)
YEARW = {}


def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower().replace("&", " and ")).strip("-")
    return s[:80] or "x"


def money(x):
    x = int(round(x))
    if x >= 1_000_000:
        return f"${x/1_000_000:.1f}M"
    if x >= 10_000:
        return f"${x/1000:.0f}K"
    return f"${x:,}"


def load():
    ch = {r["bn"]: r for r in csv.DictReader(open(os.path.join(DATA, "charities.csv"), newline=""))}
    for r in ch.values():
        r["revenue"] = int(r["revenue"] or 0)
        r["gifts_out"] = int(r["gifts_out"] or 0)
    gifts = []
    for r in csv.DictReader(open(os.path.join(DATA, "gifts.csv"), newline="")):
        gifts.append((int(r["year"]), r["giver"], r["donee"], int(r["amount"])))
    years = sorted({g[0] for g in gifts})
    for i, y in enumerate(reversed(years)):
        YEARW[y] = [1.0, 0.8, 0.6, 0.5][min(i, 3)]
    dirs = defaultdict(list)
    for r in csv.DictReader(open(os.path.join(DATA, "directors.csv"), newline="")):
        dirs[r["bn"]].append((r["name"], r["position"]))
    return ch, gifts, dirs


def is_conduit(c):
    return bool(c and CONDUIT.search(c["name"]))


STOP = set("""the and for with from that this are was were have has had its our their they them into onto over under about also such other
which who whom whose all any each more most some than then there these those been being will would can could may might
inc ltd society foundation association canada canadian charity charitable organization organisation program programs
programme provide provides provided providing support supports supported supporting services service through
community communities people persons individuals activities activity operate operates operated operating including
include includes year years fund funds funding raise raised raising donations donation donors work works working
help helps helping local regional national well based various area areas related purpose purposes mission new
act income tax taxes section exempt registered thus while dates core promote promotes encourage benefit benefits members gain
skills primary study general public receipts qualified donees gifts grants granted""".split())


def tokens(text):
    return {t for t in re.findall(r"[a-z]{3,}", (text or "").lower()) if t not in STOP}


class Index:
    def __init__(self, ch, gifts, dirs):
        self.ch, self.dirs = ch, dirs
        self.by_donee = defaultdict(list)   # donee -> [(year, giver, amt)]
        self.by_giver = defaultdict(list)   # giver -> [(year, donee, amt)]
        for y, g, d, a in gifts:
            if g not in ch or is_conduit(ch[g]):
                continue
            self.by_donee[d].append((y, g, a))
            self.by_giver[g].append((y, d, a))
        self.dedicated = set()  # gives (almost) everything to one or two related charities, e.g. a hospital foundation
        for g, rows in self.by_giver.items():
            tot = sum(a for _, _, a in rows) or 1
            per = defaultdict(int)
            for _, d, a in rows:
                per[d] += a
            if len(per) <= 3 or max(per.values()) / tot >= 0.85:
                self.dedicated.add(g)
        self._prof = {}
        self.peers_cat = defaultdict(list)
        for b, c in ch.items():
            self.peers_cat[(c["cat"], c["prov"])].append(b)
        # program-text index over charities that received funder gifts, used when the CRA category misleads
        self._tok, self._post = {}, defaultdict(list)
        for d in self.by_donee:
            c = ch.get(d)
            if not c:
                continue
            tk = tokens(c["name"] + " " + c.get("program", ""))
            if tk:
                self._tok[d] = tk
                for t in tk:
                    self._post[t].append(d)
        n = len(self._tok) or 1
        self._idf = {t: math.log(n / len(v)) for t, v in self._post.items()}

    def _theme_share(self, g, theme):
        rows = self.by_giver.get(g, [])
        tot = sum(a for _, _, a in rows)
        return sum(a for _, d, a in rows if d in theme) / tot if tot else 0.0

    def giver_stats(self, g):
        rows = self.by_giver.get(g, [])
        amts = [a for _, _, a in rows]
        byyear = defaultdict(int)
        cats = defaultdict(int)
        provs = defaultdict(int)
        for y, d, a in rows:
            byyear[y] += a
            dc = self.ch.get(d)
            if dc:
                cats[dc["cat"]] += a
                provs[dc["prov"]] += a
        return {"total": sum(amts), "n": len(rows), "median": statistics.median(amts) if amts else 0,
                "max": max(amts) if amts else 0, "byyear": dict(byyear), "recipients": len({d for _, d, _ in rows}),
                "cats": sorted(cats.items(), key=lambda x: -x[1]), "provs": sorted(provs.items(), key=lambda x: -x[1])}

    def _profile(self, g):
        p = self._prof.get(g)
        if p is None:
            cat, prov, cnt = defaultdict(float), defaultdict(int), 0
            tot = 0.0
            for _, d, a in self.by_giver.get(g, []):
                dc = self.ch.get(d)
                if not dc:
                    continue
                cat[dc["cat"]] += a
                prov[dc["prov"]] += 1
                tot += a
                cnt += 1
            p = self._prof[g] = ({k: v / tot for k, v in cat.items()} if tot else {}, {k: v / cnt for k, v in prov.items()} if cnt else {})
        return p

    def similar(self, bn, k=300):
        """Charities whose name and program text are closest to `bn`'s (IDF-weighted overlap), any category."""
        me = self.ch[bn]
        q = tokens(me["name"] + " " + me.get("program", ""))
        q = {t for t in q if t in self._idf and self._idf[t] > 1.5}
        if not q:
            return []
        qn = math.sqrt(sum(self._idf[t] ** 2 for t in q))
        score = defaultdict(float)
        for t in q:
            w = self._idf[t] ** 2
            for d in self._post[t]:
                score[d] += w
        strong = {t for t in q if self._idf[t] > 3}
        out = []
        for d, sc in score.items():
            if d == bn or self.ch[d]["cat"] == "0210" or len(strong & self._tok[d]) < 2:
                continue
            dn = math.sqrt(sum(self._idf.get(t, 0) ** 2 for t in self._tok[d])) or 1
            out.append((sc / (qn * dn), d))
        out.sort(reverse=True)
        return [(s, d) for s, d in out[:k] if s >= 0.15]

    def category_check(self, bn, sim):
        """Is the CRA category misleading? Yes when the closest program-text neighbours mostly sit in one other
        category. Returns (category weight, dominant other category or None)."""
        me = self.ch[bn]
        top = [d for _, d in sim[:50]]
        if len(top) < 10:
            return 1.0, None
        cnt = defaultdict(int)
        for d in top:
            cnt[self.ch[d]["cat"]] += 1
        own = cnt.get(me["cat"], 0) / len(top)
        c2, n2 = max(((c, n) for c, n in cnt.items() if c != me["cat"]), key=lambda x: x[1], default=(None, 0))
        if c2 and n2 / len(top) >= 0.25 and n2 / len(top) >= 2 * own:
            return 0.2, c2
        return 1.0, None

    def match(self, bn, limit=100):
        """Rank funders for charity `bn`: funded similar charities, recently, and focus on this cause and region.
        'Similar' = same CRA category (same province first) plus charities with similar program text. When few
        text-neighbours share the CRA category (the category is misleading, e.g. a water and sanitation charity
        filed as supportive health care), category peers are down-weighted and text peers carry the ranking.
        Skips conduits and single-recipient foundations."""
        me = self.ch[bn]
        city = (me["city"] or "").lower()
        sim = self.similar(bn)
        cat_w, alt = self.category_check(bn, sim)
        self.last_cat_weight, self.last_alt_cat = cat_w, alt
        tw = 1.2 if alt else 0.4
        rel = defaultdict(float)
        peers_hit = defaultdict(set)
        amts = defaultdict(list)

        def add(p, w):
            for y, g, a in self.by_donee.get(p, []):
                rel[g] += w * YEARW.get(y, 0.5)
                peers_hit[g].add(p)
                amts[g].append(a)
        for (cat, prov), plist in self.peers_cat.items():
            if cat != me["cat"]:
                continue
            w0 = (1.0 if prov == me["prov"] else 0.15) * cat_w
            for p in plist:
                if p == bn:
                    continue
                pc = self.ch[p]
                add(p, w0 * (1.6 if city and prov == me["prov"] and pc["city"].lower() == city else 1.0))
        if sim:
            smax = sim[0][0]
            for s_, p in sim:
                if self.ch[p]["cat"] == me["cat"]:
                    continue  # already counted above
                add(p, tw * (s_ / smax) * (1.0 if self.ch[p]["prov"] == me["prov"] else 0.6))
        theme = {d for _, d in sim}
        existing = {g for _, g, _ in self.by_donee.get(bn, [])}
        out = []
        for g, r in rel.items():
            gc = self.ch.get(g)
            if not gc or g == bn or g in self.dedicated or g in existing:
                continue
            fc, fp = self._profile(g)
            focus = cat_w * fc.get(me["cat"], 0) + (1 - cat_w) * (self._theme_share(g, theme) + 0.5 * fc.get(alt, 0))
            s = r * ((0.05 if alt else 0.25) + focus) * (0.1 + fp.get(me["prov"], 0)) * (1.25 if gc["des"] in ("A", "B") else 1.0)
            out.append((s, g))
        out.sort(reverse=True)
        res = []
        for s, g in out[:limit]:
            a = amts[g]
            fc, fp = self._profile(g)
            res.append({"bn": g, "score": round(s, 3), "peers": len(peers_hit[g]), "median": statistics.median(a),
                        "max": max(a), "grants": len(a), "cat_share": cat_w * fc.get(me["cat"], 0) + (1 - cat_w) * min(1.0, self._theme_share(g, theme) + 0.5 * fc.get(alt, 0)),
                        "prov_share": fp.get(me["prov"], 0)})
        ex = []
        for g in existing:
            rows = [(y, a) for y, gg, a in self.by_donee[bn] if gg == g]
            ex.append({"bn": g, "years": sorted({y for y, _ in rows}), "total": sum(a for _, a in rows)})
        ex.sort(key=lambda x: -x["total"])
        return res, ex
