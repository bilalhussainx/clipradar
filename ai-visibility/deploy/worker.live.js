// Live check of one website: reads only its public robots.txt and homepage, as a plainly named client.
// It does not pretend to be an AI company's bot, so it cannot see firewall blocks aimed at those bots.
const SEARCH = { "OAI-SearchBot": "ChatGPT search", "Claude-SearchBot": "Claude search", "PerplexityBot": "Perplexity", "Googlebot": "Google", "Bingbot": "Bing and Copilot" };
const UA = "Mozilla/5.0 (compatible; SiteReadinessCheck/0.1)";
const GENERIC = new Set("website webpage breadcrumblist imageobject searchaction readaction listitem person article blogposting collectionpage entrypoint propertyvaluespecification postaladdress organization contactpoint sitenavigationelement wpheader wpfooter wpsidebar question answer faqpage offer offercatalog service geocoordinates openinghoursspecification aggregaterating rating review videoobject creativework country city place state administrativearea geocircle itemlist product brand language quantitativevalue".split(" "));

function cleanHost(input) {
  let h;
  try { h = new URL(/^https?:\/\//i.test(input) ? input : "https://" + input).hostname.toLowerCase().replace(/^www\./, "").replace(/\.$/, ""); } catch { return null; }
  if (h.length > 120 || !/^[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z][a-z0-9-]{1,}$/.test(h)) return null; // no IPs, no bare names
  if (/(^|\.)(localhost|local|internal|lan|home|test|invalid|example|onion|arpa)$/.test(h)) return null;
  return h;
}

// Robots rules for the homepage only (RFC 9309: most specific group, longest match, allow wins ties).
function blocked(txt, bot) {
  const groups = []; let cur = null, inAgents = false;
  for (const raw of txt.split(/\r\n|\r|\n/)) {
    const m = raw.replace(/#.*/, "").match(/^\s*([a-z-]+)\s*:\s*(.*?)\s*$/i);
    if (!m) continue;
    const k = m[1].toLowerCase();
    if (k === "user-agent") { if (!inAgents) groups.push(cur = { agents: [], rules: [] }); cur.agents.push(m[2].toLowerCase()); inAgents = true; }
    else if (k === "allow" || k === "disallow") { inAgents = false; if (cur && m[2]) cur.rules.push([k === "allow", m[2]]); }
  }
  const b = bot.toLowerCase();
  let g = groups.filter(x => x.agents.includes(b));
  if (!g.length) g = groups.filter(x => x.agents.includes("*"));
  let best = [-1, true];
  for (const [allow, path] of g.flatMap(x => x.rules)) {
    const re = new RegExp("^" + path.replace(/[.+?^{}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\$(?!$)/g, "\\$"));
    if (re.test("/") && (path.length > best[0] || (path.length === best[0] && allow))) best = [path.length, allow];
  }
  return !best[1];
}

function pageFacts(html, xr = "") {
  const types = new Set();
  for (const m of html.matchAll(/<script[^>]*ld\+json[^>]*>([\s\S]*?)<\/script>/gi))
    for (const t of m[1].matchAll(/"@type"\s*:\s*(\[[^\]]*\]|"[^"]+")/g))
      for (const x of t[1].matchAll(/"([^"]+)"/g)) types.add(x[1].toLowerCase().split("/").pop());
  for (const m of html.matchAll(/itemtype=["']https?:\/\/schema\.org\/(\w+)/gi)) types.add(m[1].toLowerCase());
  const metas = html.match(/<meta[^>]+>/gi) || [];
  const robots = metas.filter(m => /name=["']?(robots|googlebot|bingbot)["' >]/i.test(m)).join(" ").toLowerCase() + xr.toLowerCase();
  const text = html.replace(/<(script|style|noscript|svg|template|head)\b[^>]*>[\s\S]*?<\/\1>/gi, " ").replace(/<[^>]+>/g, " ");
  return {
    words: (text.match(/[\p{L}\p{N}_]{2,}/gu) || []).length,
    noindex: robots.includes("noindex"),
    title: ((html.match(/<title[^>]*>([\s\S]*?)<\/title>/i) || [, ""])[1]).replace(/\s+/g, " ").trim().slice(0, 160),
    desc: metas.some(m => /name=["']?description["' ]/i.test(m) && /content=["'][^"']{20}/i.test(m)),
    schema: [...types].filter(t => !GENERIC.has(t)).sort().slice(0, 6),
  };
}

async function text(r, cap) {
  const rd = r.body?.getReader(); if (!rd) return "";
  const parts = []; let n = 0;
  while (n < cap) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; }
  rd.cancel().catch(() => {});
  return new TextDecoder().decode(await new Blob(parts).arrayBuffer());
}

async function checkSite(input, f = fetch) {
  const host = cleanHost(String(input || "").trim());
  if (!host) return { error: "Enter a website address such as yourbusiness.ca" };
  const get = p => f(`https://${host}${p}`, { headers: { "User-Agent": UA, Accept: "text/html,text/plain,*/*" }, redirect: "follow", signal: AbortSignal.timeout(9000) });
  const out = { host, checked: new Date().toISOString().slice(0, 10), blocked: [], robots: "unread", page: null };
  const [r, h] = await Promise.allSettled([get("/robots.txt"), get("/")]);
  if (r.status === "fulfilled") {
    if (r.value.status === 200) {
      const t = await text(r.value, 300000);
      if (/<(html|!doctype|head|body)/i.test(t.slice(0, 800))) out.robots = "none";
      else { out.robots = "ok"; out.blocked = Object.keys(SEARCH).filter(b => blocked(t, b)); }
    } else if (r.value.status >= 400 && r.value.status < 500 && ![401, 403, 429].includes(r.value.status)) out.robots = "none";
  }
  if (h.status === "fulfilled" && h.value.status === 200) out.page = pageFacts(await text(h.value, 2500000), h.value.headers.get("X-Robots-Tag") || "");
  else out.pageError = h.status === "fulfilled" ? "status " + h.value.status : "no answer";
  return out;
}
// "ai-visibility" Worker (route bilalhussain.dev/ai-visibility*). Serves the site from one pinned commit of this public repo.
// To publish a change: push it, then bundle and paste as the README says.
// Optional secret STRIPE_KEY (restricted, Checkout Sessions: read). With it, a report opens only for a paid order.
// Without it, any well-formed checkout id opens one: the list behind it is public data, and no buyer details are shown.
const COMMIT = "70405e97348839de0c8a830f3581f21d0759b18b", LINK = "plink_1UtJi8Cvx3JX9BYYM3i4bZsE", RAW = "https://raw.githubusercontent.com/bilalhussainx/clipradar/";
const TYPES = { html: "text/html; charset=utf-8", xml: "application/xml", png: "image/png", css: "text/css", js: "application/javascript; charset=utf-8", json: "application/json; charset=utf-8" };
const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "content-type": TYPES.json, "cache-control": "no-store", "x-robots-tag": "noindex" } });
async function order(s, env, f = fetch) {
  if (!/^cs_live_[A-Za-z0-9]{20,200}$/.test(s || "")) return [404, {}];
  if (!env.STRIPE_KEY) return [200, { ref: null }];
  let r; try { r = await f("https://api.stripe.com/v1/checkout/sessions/" + s, { headers: { authorization: "Bearer " + env.STRIPE_KEY } }); } catch { return [503, {}]; }
  if (r.status === 404) return [404, {}];
  if (!r.ok) return [503, {}];
  const o = await r.json();
  if (o.payment_link !== LINK) return [404, {}];
  return o.payment_status === "paid" ? [200, { ref: o.client_reference_id || null }] : [402, {}];
}
export default {
  async fetch(req, env) {
    const url = new URL(req.url), p = url.pathname, q = url.searchParams;
    if (req.method !== "GET" && req.method !== "HEAD") return new Response("Method not allowed", { status: 405 });
    if (p === "/ai-visibility") return Response.redirect(url.origin + "/ai-visibility/", 301);
    if (p === "/ai-visibility/order") { const [st, o] = await order(q.get("s"), env); return json(o, st); }
    if (p === "/ai-visibility/check") { const [st] = await order(q.get("s"), env); return st === 200 ? json(await checkSite(q.get("site"))) : json({}, st); }
    const miss = () => new Response('<!doctype html><meta charset="utf-8"><title>Not found</title><p>Page not found. <a href="/ai-visibility/">AI Visibility Report</a></p>', { status: 404, headers: { "content-type": TYPES.html, "cache-control": "no-store" } });
    let rel = p.slice("/ai-visibility/".length);
    if (!p.startsWith("/ai-visibility/") || !/^[a-z0-9/._-]*$/.test(rel) || rel.includes("..")) return miss();
    if (rel === "" || rel.endsWith("/")) rel += "index.html";
    else if (!rel.split("/").pop().includes(".")) return Response.redirect(url.origin + p + "/" + url.search, 301);
    const r = await fetch(RAW + COMMIT + "/ai-visibility/site/" + rel, { cf: { cacheEverything: true, cacheTtlByStatus: { "200-299": 86400, "400-599": 0 } } });
    if (r.status === 404) return miss();
    if (!r.ok) return new Response("Temporarily unavailable. Try again in a minute.", { status: 503, headers: { "cache-control": "no-store", "retry-after": "60" } });
    return new Response(r.body, { headers: { "content-type": TYPES[rel.split(".").pop()] || "application/octet-stream", "cache-control": "public, max-age=600", "x-content-type-options": "nosniff" } });
  },
};
