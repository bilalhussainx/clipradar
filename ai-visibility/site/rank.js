// Ranks the websites that link to a business's peers. Shared by the site build, the report and the live lookup.
// data.src rows: [domain, links to any Canadian business, links out in total, share to this trade, share to Canadian businesses, title?, kind?]
// data.biz rows: [name, domain, city, province, websites linking to it (-1: not in the link data), source indexes]
export function rank(data, city, prov, me = null) {
  const per = new Map();
  for (const b of data.biz) {
    if (b === me) continue;
    const p = b[3] === prov, c = p && b[2] === city;
    for (const s of b[5]) {
      let r = per.get(s); if (!r) per.set(s, r = { s, city: 0, prov: 0, all: 0, peers: [] });
      r.all++; if (p) r.prov++; if (c) { r.city++; if (r.peers.length < 3) r.peers.push(b[0]); }
    }
  }
  const out = [];
  for (const r of per.values()) {
    const [, hits, , ts, ca] = data.src[r.s];
    const rel = Math.max(ts, Math.min(1, r.city / hits * 3));
    if (r.prov < 2 || (rel < 0.2 && ca < 0.15)) continue;
    const reach = r.city + 0.35 * (r.prov - r.city) + 0.05 * Math.min(r.all - r.prov, 40);
    r.score = Math.log1p(reach) * (0.35 + 0.65 * rel) * (0.5 + 0.5 * Math.min(1, ca * 4));
    out.push(r);
  }
  return out.sort((a, b) => b.score - a.score);
}
// For one business: the ranked sites that already link to it, and those that link to peers but not to it.
export function gaps(data, me) {
  const have = new Set(me[5]), all = rank(data, me[2], me[3], me);
  return { have: all.filter(r => have.has(r.s)), missing: all.filter(r => !have.has(r.s)) };
}
