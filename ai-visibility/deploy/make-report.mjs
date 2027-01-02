// One paid report as HTML and CSV. Usage: node make-report.mjs site_dir trade domain out_dir [--no-live]
import fs from "node:fs"; import path from "node:path";
import { checkSite } from "./check.js"; import { csv, report } from "./view.js"; import { gaps } from "./rank.js";
const [site, trade, domain, out, flag] = process.argv.slice(2);
const d = JSON.parse(fs.readFileSync(path.join(site, "data", trade + ".json"))), me = d.biz.find(b => b[1] === domain);
if (!me) { console.error("Not in the list: match this order by hand"); process.exit(2); }
const n = gaps(d, me).missing.length;
if (n < 25) { console.error(`Only ${n} websites found: refund this order`); process.exit(3); }
const own = flag === "--no-live" ? null : await checkSite(domain);
fs.mkdirSync(out, { recursive: true });
fs.writeFileSync(path.join(out, "index.html"), `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>AI Visibility Report</title><link rel="stylesheet" href="/ai-visibility/s.css"></head><body><main>${report(d, me, own)}<p><a href="sites.csv">Download the spreadsheet</a></p></main></body></html>`);
fs.writeFileSync(path.join(out, "sites.csv"), "\ufeff" + csv(d, me));
console.log(Math.min(n, 100), "websites");
