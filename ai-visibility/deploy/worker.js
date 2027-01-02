// "ai-visibility" Worker (route bilalhussain.dev/ai-visibility*). Serves the site from one pinned commit of this public repo.
// To publish a change: push it, then bundle and paste as the README says.
// Optional secret STRIPE_KEY (restricted, Checkout Sessions: read). With it, a report opens only for a paid order.
// Without it, any well-formed checkout id opens one: the list behind it is public data, and no buyer details are shown.
import { checkSite } from "./check.js";
const COMMIT = "__COMMIT__", LINK = "__PLINK__", RAW = "https://raw.githubusercontent.com/bilalhussainx/clipradar/";
const TYPES = { html: "text/html; charset=utf-8", xml: "application/xml", png: "image/png", css: "text/css", js: "application/javascript; charset=utf-8", json: "application/json; charset=utf-8" };
const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "content-type": TYPES.json, "cache-control": "no-store", "x-robots-tag": "noindex" } });
export async function order(s, env, f = fetch) {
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
