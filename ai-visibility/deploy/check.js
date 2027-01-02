// Live check of one website: reads only its public robots.txt and homepage, as a plainly named client.
// It does not pretend to be an AI company's bot, so it cannot see firewall blocks aimed at those bots.
export const SEARCH = { "OAI-SearchBot": "ChatGPT search", "Claude-SearchBot": "Claude search", "PerplexityBot": "Perplexity", "Googlebot": "Google", "Bingbot": "Bing and Copilot" };
const UA = "Mozilla/5.0 (compatible; SiteReadinessCheck/0.1)";
const GENERIC = new Set("website webpage breadcrumblist imageobject searchaction readaction listitem person article blogposting collectionpage entrypoint propertyvaluespecification postaladdress organization contactpoint sitenavigationelement wpheader wpfooter wpsidebar question answer faqpage offer offercatalog service geocoordinates openinghoursspecification aggregaterating rating review videoobject creativework country city place state administrativearea geocircle itemlist product brand language quantitativevalue".split(" "));

export function cleanHost(input) {
  let h;
  try { h = new URL(/^https?:\/\//i.test(input) ? input : "https://" + input).hostname.toLowerCase().replace(/^www\./, "").replace(/\.$/, ""); } catch { return null; }
  if (h.length > 120 || !/^[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z][a-z0-9-]{1,}$/.test(h)) return null; // no IPs, no bare names
  if (/(^|\.)(localhost|local|internal|lan|home|test|invalid|example|onion|arpa)$/.test(h)) return null;
  return h;
}

// Robots rules for the homepage only (RFC 9309: most specific group, longest match, allow wins ties).
export function blocked(txt, bot) {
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

export function pageFacts(html, xr = "") {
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

export async function checkSite(input, f = fetch) {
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
