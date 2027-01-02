// Everything the visitor sees: shared by the static build, the browser lookup and the paid report.
import { rank, gaps } from "./rank.js";
export const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const slug = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
export const PROV = { ON: "Ontario", QC: "Quebec", BC: "British Columbia", AB: "Alberta", MB: "Manitoba", SK: "Saskatchewan", NS: "Nova Scotia", NB: "New Brunswick", NL: "Newfoundland and Labrador", PE: "Prince Edward Island", YT: "Yukon", NT: "Northwest Territories", NU: "Nunavut" };

// A guess from the site's own title and address, shown as such. Unknown stays unknown.
export function kind(domain, title = "", desc = "") {
  const t = `${domain} ${title}`.toLowerCase(), all = `${t} ${desc}`.toLowerCase();
  if (/\b(university|université|school|college (?!of)|academy)\b|^(yorku|utoronto|ubc|torontomu|osgoodepd)\./.test(t)) return "School";
  if (/\b(association|society|college of|chamber of commerce|board of trade|federation|institute|council|bar association)\b|^(cba|oba|cdhp)\.|^downtown/.test(t)) return "Association";
  if (/director(y|ies)|listing|\bfind (a|an|the|your)\b|near (me|you)|\bbest\b|top \d+|top rated|compare|lawlist|lawyerslist|\bdirectory\b|^best|^yelp|threebest|local\.ca|biz/.test(t) || /\b(business directory|directory of|find trusted|find the best|find local)\b/.test(all)) return "Directory";
  if (/\b(magazine|news|podcast|journal|blog|gazette|times)\b|blogs?\.|podcast|mag\./.test(t)) return "Publication";
  return "";
}
export const ADVICE = {
  Directory: "Look for “add your business” or “claim listing”. Use the same name, address and phone as on your own site. Skip any that charge before you can see what you get.",
  Association: "Usually members only. Check whether you already belong and your profile is missing its website link, then ask the office to add it.",
  Publication: "These link when they write about someone. Offer a comment or a short local story on something you know first-hand.",
  School: "Mostly alumni, placement, clinic or partner pages. Worth a note only if you have a real tie.",
  "": "Open the site and see why your peers are on it: a supplier, a client, an event, a charity. If you have the same tie, ask for the same link.",
};
const site = s => `<b>${esc(s[5] || s[0])}</b><div class="muted small">${esc(s[0])}${s[6] ? ` <span class="pill">${esc(s[6])}</span>` : ""}</div>`;
const num = n => Number(n).toLocaleString("en-CA");

export function cityTable(data, city, prov, n = 10) {
  const R = rank(data, city, prov);
  return { total: R.length, html: `<div class="tablewrap"><table><tr><th>#</th><th>Website</th><th class="n">In ${esc(city)}</th><th class="n">In ${esc(PROV[prov] || prov)}</th></tr>${R.slice(0, n).map((r, i) => `<tr><td>${i + 1}</td><td>${site(data.src[r.s])}</td><td class="n">${r.city}</td><td class="n">${r.prov}</td></tr>`).join("")}</table></div>` };
}

export function lookup(data, me, buy) {
  const g = gaps(data, me), top = g.missing.slice(0, 5), more = Math.min(g.missing.length, 100);
  const found = me[4] < 0 ? "We found no website linking to this one in the last three months of crawl data."
    : `${num(me[4])} website${me[4] === 1 ? " links" : "s link"} to ${esc(me[1])}. ${g.have.length} of them also link${g.have.length === 1 ? "s" : ""} to other ${esc(data.many)} nearby.`;
  return `<h3>${esc(me[0])}</h3><p>${found}</p>` +
    (g.have.length ? `<p class="small"><b>Already on:</b> ${g.have.slice(0, 12).map(r => esc(data.src[r.s][5] || data.src[r.s][0])).join(" · ")}</p>` : "") +
    (top.length ? `<h3>They link to your peers, not to you</h3><div class="tablewrap"><table><tr><th>Website</th><th class="n">In ${esc(me[2])}</th><th class="n">In ${esc(PROV[me[3]] || me[3])}</th></tr>${top.map(r => `<tr><td>${site(data.src[r.s])}</td><td class="n">${r.city}</td><td class="n">${r.prov}</td></tr>`).join("")}</table></div>` : "") +
    (more >= 30 ? `<div class="card"><b>${more > 5 ? `${more - 5} more in the full report.` : ""}</b> Every site ranked, which peers are on each, what kind of site it is and how to get on it. ${buy}</div>`
      : `<p class="muted">We only found ${g.missing.length} useful sites for this business, so we wouldn't sell you a report for it.</p>`);
}

export function report(data, me, own = null, hidePeers = false) {
  const g = gaps(data, me), miss = g.missing.slice(0, 100), all = [...g.have, ...g.missing].sort((a, b) => b.score - a.score).slice(0, 100);
  const on = all.filter(r => me[5].includes(r.s)).length;
  const groups = Object.entries(miss.reduce((a, r) => { const k = data.src[r.s][6] || ""; (a[k] ||= []).push(r); return a; }, {})).sort((a, b) => (a[0] === "") - (b[0] === "") || b[1].length - a[1].length);
  const ownHtml = own && `<h2>Can AI search read your own site?</h2><ul class="list"><li>${own.robots === "unread" ? "We couldn't read your robots.txt, so check it by hand." : own.blocked.length ? `<b>Your robots.txt blocks ${esc(own.blocked.join(", "))}.</b> Remove that rule. OpenAI says sites that opt out of OAI-SearchBot are not shown in ChatGPT search answers.` : "Your robots.txt doesn't block the search crawlers of ChatGPT, Claude, Perplexity, Google or Bing."}</li>${own.page ? `<li>Homepage: ${num(own.page.words)} words readable without running scripts${own.page.words < 80 ? ", which is very little. Put your services, area and contact details in the page itself." : "."}</li>${own.page.noindex ? "<li><b>Your homepage tells search engines not to index it.</b> Fix this first.</li>" : ""}` : "<li>Your homepage didn't answer our check.</li>"}<li class="muted">We can't see blocks made by a firewall that target those crawlers by name. Your web host can check.</li></ul>`;
  return `<h1>Where ${esc(me[2])} ${esc(data.many)} are mentioned, and ${esc(me[0])} isn't</h1>
<p class="lead">${on} of the 100 websites that matter most for your peers link to you. Here are the ${miss.length} best ones that don't.</p>
<h2>Start here</h2><div class="grid3">${groups.slice(0, 3).map(([k, v]) => `<div class="card"><div class="stat">${v.length}</div><b>${k === "" ? "Other websites" : { Directory: "Directories", Association: "Associations", Publication: "Publications", School: "Schools" }[k]}</b><p class="small">${ADVICE[k]}</p></div>`).join("")}</div>
<h2>The ${miss.length} websites, best first</h2><div class="tablewrap"><table><tr><th>#</th><th>Website</th><th class="n">${esc(me[2])}</th><th class="n">${esc(PROV[me[3]] || me[3])}</th>${hidePeers ? "" : "<th>Peers on it</th>"}</tr>${miss.map((r, i) => `<tr><td>${i + 1}</td><td>${site(data.src[r.s])}</td><td class="n">${r.city}</td><td class="n">${r.prov}</td>${hidePeers ? "" : `<td class="small">${r.peers.map(esc).join(", ")}</td>`}</tr>`).join("")}</table></div>
${g.have.length ? `<h2>Already linking to you</h2><p>${g.have.slice(0, 40).map(r => `<span class="pill">${esc(data.src[r.s][0])}</span>`).join("")}</p>` : ""}${ownHtml || ""}
<h2>What this can and can't tell you</h2><ul class="list"><li>The counts are websites with at least one link to a peer's site, from Common Crawl's public link data for October to December 2026. A mention without a link isn't counted, and sites that block crawlers or hide links, such as Yelp, Google and Facebook, are missing. Do those first if you haven't.</li><li>AI answers draw on third-party sites as well as your own. Nobody can promise that a new listing makes an assistant name you, and answers change from one question to the next.</li><li>Website types are our reading of each site's title. Open a site before you pay it anything.</li></ul>`;
}
const cell = v => { v = String(v ?? ""); if (/^[=+\-@\t\r]/.test(v)) v = "'" + v; return `"${v.replace(/"/g, '""')}"`; };
export function csv(data, me) {
  return [["Rank", "Website", "Title", "Type", "Peers in city", "Peers in province", "Example peers"], ...gaps(data, me).missing.slice(0, 100).map((r, i) => { const s = data.src[r.s]; return [i + 1, s[0], s[5], s[6], r.city, r.prov, r.peers.join("; ")]; })].map(r => r.map(cell).join(",")).join("\r\n");
}
