"""Turn the Common Crawl domain graph into one small file per trade: which websites link to which businesses.
Usage: gaps.py graph_dir out_dir   (ranking itself lives in deploy/rank.js, shared by the site and the report)"""
import collections, json, os, re, sys
import numpy as np

TRADES = {  # slug: (Overture categories, plural, singular)
    "lawyers": (["attorney_or_law_firm"], "law firms", "law firm"),
    "dentists": (["dental_clinic", "general_dentistry"], "dental clinics", "dental clinic"),
    "physiotherapists": (["physical_therapy"], "physiotherapy clinics", "physiotherapy clinic"),
    "chiropractors": (["chiropractic"], "chiropractic clinics", "chiropractic clinic"),
    "accountants": (["accountant"], "accounting firms", "accounting firm"),
    "vets": (["veterinarian"], "veterinary clinics", "veterinary clinic"),
    "optometrists": (["optometry"], "optometry clinics", "optometry clinic"),
    "plumbers": (["plumbing"], "plumbing companies", "plumbing company"),
    "roofers": (["roofing"], "roofing companies", "roofing company"),
    "electricians": (["electrician"], "electrical contractors", "electrical contractor"),
    "hvac": (["hvac_service"], "heating and cooling companies", "heating and cooling company"),
    "landscapers": (["landscaping"], "landscaping companies", "landscaping company"),
}
# Hosts where anyone publishes, or that redirect everywhere: a link there says nothing about the trade.
PLATFORMS = set("""blogspot.com wordpress.com wikipedia.org substack.com medium.com constantcontact.com wildapricot.org
eurekster.com feedspot.com github.io weebly.com wixsite.com squarespace.com tumblr.com issuu.com google.com goo.gl
bit.ly mailchi.mp campaign-archive.com facebook.com linkedin.com pinterest.com reddit.com quora.com archive.org
funadvice.com bly.com moneymade.com podbean.com buzzsprout.com libsyn.com simplecast.com hubspotpagebuilder.com
netlify.app vercel.app pages.dev herokuapp.com amazonaws.com cloudfront.net webflow.io godaddysites.com
video-bookmark.com jotform.com typeform.com eventbrite.com eventbrite.ca scribd.com slideshare.net""".split())
GENERIC_TLD = re.compile(r"\.(ca|com|org|net|info|directory|dental|legal|law|health|pro|biz|us|co|care|vet|ai|io)$")
CITY_FIX = {"Montreal": "Montréal", "Quebec": "Québec", "Quebec City": "Québec", "North York": "Toronto", "Scarborough": "Toronto",
            "Etobicoke": "Toronto", "East York": "Toronto", "York": "Toronto", "Nepean": "Ottawa", "Kanata": "Ottawa",
            "Gloucester": "Ottawa", "Orleans": "Ottawa", "Orléans": "Ottawa"}


class Graph:
    def __init__(self, d):
        self.a, self.b = np.load(f"{d}/a.npy"), np.load(f"{d}/b.npy")
        self.deg = np.fromfile(f"{d}/deg.bin", np.uint32)
        self.name = {}
        for l in open(f"{d}/src.tsv"):
            i, n = l.rstrip("\n").split("\t")
            self.name[int(i)] = n
        self.indeg = np.bincount(self.b, minlength=len(self.deg))
        tid = {}
        for l in open(f"{d}/tmap.tsv"):
            i, n = l.rstrip("\n").split("\t")
            tid[n] = int(i)
        cat2 = {c: s for s, (cs, *_) in TRADES.items() for c in cs}
        self.biz, self.ind, citys = {}, collections.defaultdict(list), collections.Counter()
        cats = collections.Counter()
        ct, cc = np.zeros(len(self.deg), np.int16), np.zeros(len(self.deg), np.int32)
        self.cityid, self.tr = {}, {s: i + 1 for i, s in enumerate(TRADES)}
        for l in open(f"{d}/biz.jsonl"):
            r = json.loads(l)
            t = r["tid"] = tid.get(r["domain"])
            r["city"] = CITY_FIX.get(r["city"].strip().title() if r["city"].isupper() else r["city"], r["city"])
            r["trade"] = cat2.get(r["cat"])
            if t is not None and self.indeg[t] > 1500:
                continue  # no local business has this many: the map data names the wrong website
            if r["trade"]:
                self.ind[r["trade"]].append(r)
            if t is not None:
                self.biz[t] = r
                ct[t] = self.tr.get(r["trade"], 0)
                cc[t] = self.cityid.setdefault((r["city"], r["prov"]), len(self.cityid) + 1)
        self.ct, self.cc = ct, cc
        self.src, inv = np.unique(self.a, return_inverse=True)
        self.pos = {int(s): i for i, s in enumerate(self.src)}
        self.hits = np.bincount(inv)
        self.inv = inv

    def trade_sources(self, trade):
        """Per source: links to this trade, for every source with at least 3, after removing noise."""
        m = self.ct[self.b] == self.tr[trade]
        n = np.bincount(self.inv[m], minlength=len(self.src))
        own = {r["domain"] for r in self.ind[trade]}
        keep = {}
        for i in np.nonzero(n >= 3)[0]:
            s = int(self.src[i]); nm = self.name[s]
            tshare, cashare = n[i] / self.hits[i], self.hits[i] / max(int(self.deg[s]), 1)
            if nm in PLATFORMS or nm in own or self.deg[s] < 8:
                continue
            if tshare < 0.35 and (cashare < 0.04 or not GENERIC_TLD.search(nm)):
                continue  # link farms and foreign shops that happen to link to a few Canadian firms
            keep[s] = (int(n[i]), float(tshare), float(cashare))
        return m, keep

    def export(self, trade):
        m, keep = self.trade_sources(trade)
        ids = sorted(keep, key=lambda s: -keep[s][0])
        idx = {s: i for i, s in enumerate(ids)}
        links = collections.defaultdict(list)
        for s, t in zip(self.a[m].tolist(), self.b[m].tolist()):
            if s in idx:
                links[t].append(idx[s])
        return {"trade": trade, "one": TRADES[trade][2], "many": TRADES[trade][1],
                "src": [[self.name[s], int(self.hits[self.pos[s]]), int(self.deg[s]), *map(lambda x: round(x, 3), keep[s][1:])] for s in ids],
                "biz": [[r["name"], r["domain"], r["city"], r["prov"], int(self.indeg[r["tid"]]) if r["tid"] is not None else -1,
                         sorted(links.get(r["tid"], []))] for r in self.ind[trade]]}


if __name__ == "__main__":
    g = Graph(sys.argv[1])
    os.makedirs(sys.argv[2], exist_ok=True)
    for t in TRADES:
        d = g.export(t)
        json.dump(d, open(f"{sys.argv[2]}/{t}.json", "w"), ensure_ascii=False, separators=(",", ":"))
        print(t, len(d["biz"]), "businesses", len(d["src"]), "sources")
