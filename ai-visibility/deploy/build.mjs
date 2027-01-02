// Builds the static site. Usage: node build.mjs data_dir titles.json out_dir stripe_link
import fs from "node:fs"; import path from "node:path";
import { rank } from "./rank.js"; import { PROV, cityTable, esc, kind, slug, report } from "./view.js";
const [dir, titles, out, buy] = process.argv.slice(2), T = JSON.parse(fs.readFileSync(titles)), here = import.meta.dirname, BASE = "https://bilalhussain.dev/ai-visibility/";
const put = (p, s) => { const f = path.join(out, p); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, s); };
export const shell = (title, desc, url, body, index = true) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(title)}</title><meta name="description" content="${esc(desc)}">${index ? `<link rel="canonical" href="${BASE}${url}">` : '<meta name="robots" content="noindex">'}<meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="${BASE}${url}"><meta property="og:image" content="https://bilalhussain.dev/ai-visibility/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="AI Visibility Report: see who mentions your competitors, but not you"><meta name="twitter:card" content="summary_large_image"><link rel="stylesheet" href="/ai-visibility/s.css"></head><body><header><a class="logo" href="/ai-visibility/">AI Visibility <span>Report</span></a><nav><a href="/ai-visibility/#lookup">Free lookup</a><a href="/ai-visibility/cities/">By city</a><a href="/ai-visibility/#report">Report</a></nav></header><main>${body}</main><footer>Business list: Overture Maps Foundation (CDLA-Permissive 2.0). Links: Common Crawl web graph, October to December 2026. Made by Bilal Hussain, Toronto. collaboration@bilalhussain.dev</footer></body></html>`;
const trades = [], pages = []; let nb = 0;
for (const f of fs.readdirSync(dir).filter(f => f.endsWith(".json")).sort()) {
  const d = JSON.parse(fs.readFileSync(path.join(dir, f)));
  for (const s of d.src) { const t = T[s[0]]; const ti = (t?.[0] || "").replace(/^(home|homepage|welcome)\s*[-|:–]\s*/i, "").split(/\s[|–—•]\s|\s-\s/)[0].slice(0, 70); s[5] = /^(home|untitled|just a moment|my site|403|404|access denied|index)?$/i.test(ti.trim()) ? "" : ti.trim(); s[6] = kind(s[0], t?.[0], t?.[1]); }
  put(`data/${d.trade}.json`, JSON.stringify(d)); nb += d.biz.length;
  const n = new Map(); for (const b of d.biz) { const k = b[2] + "|" + b[3]; n.set(k, (n.get(k) || 0) + 1); }
  const cities = [];
  for (const [k, v] of [...n].sort((a, b) => b[1] - a[1])) {
    const [c, p] = k.split("|"); if (v < 20 || !c || !PROV[p] || rank(d, c, p).length < 10) continue;
    const t = cityTable(d, c, p), u = `c/${d.trade}-${slug(c)}-${p.toLowerCase()}/`, h = `Websites that mention ${d.many} in ${c}`;
    cities.push([c, p, v]); pages.push([u, h]);
    put(u + "index.html", shell(h, `The 10 websites that link to the most ${d.many} in ${c}, ${PROV[p]}, from public link data for October to December 2026.`, u, `<h1>${esc(h)}</h1><p class="lead">We checked which websites link to the ${v} independent ${esc(d.many)} we list in ${esc(c)}. ${t.total} link to at least two across ${PROV[p]}. These 10 rank highest.</p>${t.html}<p class="small muted">Ranked by how many peers each site links to, weighted toward ${esc(c)} and toward sites that focus on this trade or city.</p><div class="card"><b>Is yours on them?</b> <a class="btn" href="/ai-visibility/?t=${d.trade}#lookup">Check your business free</a></div>`));
  }
  trades.push([d.trade, d.many, d.biz.length, cities]);
}
put("data/trades.json", JSON.stringify(trades));
put("cities/index.html", shell("Websites that mention local businesses, by trade and city", "Pick a trade and a Canadian city.", "cities/", `<h1>By trade and city</h1>${trades.map(([t, m, , c]) => `<h2>${esc(m[0].toUpperCase() + m.slice(1))}</h2><p>${c.map(([x, p]) => `<a class="pill" href="/ai-visibility/c/${t}-${slug(x)}-${p.toLowerCase()}/">${esc(x)}, ${p}</a>`).join("")}</p>`).join("")}`));
const law = JSON.parse(fs.readFileSync(path.join(out, "data/lawyers.json"))), sample = ["Sample Family Law", "samplefamilylaw.example", "Toronto", "ON", 0, []];
const own = { robots: "ok", blocked: [], page: { words: 412, noindex: false } };
put("r/sample/index.html", shell("Sample AI Visibility Report", "A full sample report.", "r/sample/", `<p class="pill">Sample: a made-up Toronto firm that none of these sites link to. The websites and counts are real.</p>${report(law, sample, own)}`, false));
for (const f of ["rank.js", "view.js", "app.js"]) put(f, fs.readFileSync(path.join(here, f), "utf8"));
put("og.png", fs.readFileSync(path.join(here, "og.png")));
put("s.css", fs.readFileSync(path.join(here, "s.css"), "utf8"));
if (!/^https:\/\/buy\.stripe\.com\/\w+$/.test(buy)) throw new Error("need the Stripe link");
put("index.html", fs.readFileSync(path.join(here, "home.html"), "utf8").replace("__BUY__", buy));
put("report/index.html", fs.readFileSync(path.join(here, "report.html"), "utf8"));
put("stats.json", JSON.stringify({ businesses: nb, pages: pages.length }));
put("sitemap.xml", `<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${["", "cities/", ...pages.map(p => p[0])].map(u => `<url><loc>${BASE}${u}</loc></url>`).join("")}</urlset>`);
console.log({ businesses: nb, cityPages: pages.length });
