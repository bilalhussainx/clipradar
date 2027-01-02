// funders Worker (route bilalhussain.dev/funders*): Funder Finder Canada.
//
// Public pages come from GitHub raw (branch claude/project-thread-jqp96x, folder funders/site/).
// Paid reports and orders live only in the private KV namespace bound as FUNDERS, never in the repo.
//
// Order flow:
//   Stripe  --checkout.session.completed-->  POST /funders/stripe-webhook  (signature checked, repeat-safe)
//   Worker  --workflow_dispatch(session_id)-->  GitHub Actions funders-deliver.yml
//   Action  --PUT /funders/_api/report (GitHub OIDC token)-->  KV  --> buyer opens /funders/r/<id>/
//
// Bindings and secrets (Workers > funders > Settings):
//   FUNDERS                  KV namespace
//   STRIPE_WEBHOOK_SECRET    whsec_... of the live webhook endpoint
//   STRIPE_WEBHOOK_SECRET_TEST  whsec_... of the test-mode endpoint (optional)
//   GH_TOKEN                 fine-grained token, repo clipradar only, Actions: read and write
//   FUNDERS_LINKS            optional, comma-separated payment link ids accepted (default: the live $49 link)

const RAW = 'https://raw.githubusercontent.com/bilalhussainx/clipradar/refs/heads/claude/project-thread-jqp96x/funders/site/';
const REPO = 'bilalhussainx/clipradar';
const WORKFLOW = 'funders-deliver.yml';
const OIDC_ISS = 'https://token.actions.githubusercontent.com';
const OIDC_AUD = 'funders-worker';
const DEFAULT_LINKS = 'plink_1Uh2DLCvx3JX9BYYIKEG832d';
const TOLERANCE = 300; // seconds, as Stripe recommends
const TYPES = { html: 'text/html; charset=utf-8', xml: 'application/xml', txt: 'text/plain; charset=utf-8', css: 'text/css', js: 'application/javascript', json: 'application/json; charset=utf-8', csv: 'text/csv; charset=utf-8' };
const enc = new TextEncoder();

const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
export async function reportId(sessionId) {
  return hex(await crypto.subtle.digest('SHA-256', enc.encode(sessionId))).slice(0, 24);
}
function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
}
function safeEqual(a, b) {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

// ---------- Stripe signature (https://docs.stripe.com/webhooks#verify-manually) ----------
export async function verifyStripe(body, header, secrets, now = Math.floor(Date.now() / 1000)) {
  if (!header) return { ok: false, why: 'no signature header' };
  const parts = header.split(',').map((x) => x.trim().split('='));
  const t = Number((parts.find((p) => p[0] === 't') || [])[1]);
  const sigs = parts.filter((p) => p[0] === 'v1').map((p) => p[1]);
  if (!t || !sigs.length) return { ok: false, why: 'malformed signature header' };
  if (Math.abs(now - t) > TOLERANCE) return { ok: false, why: 'timestamp outside tolerance' };
  for (const secret of secrets.filter(Boolean)) {
    const key = await crypto.subtle.importKey('raw', enc.encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
    const mac = hex(await crypto.subtle.sign('HMAC', key, enc.encode(`${t}.${body}`)));
    if (sigs.some((s) => safeEqual(s, mac))) return { ok: true };
  }
  return { ok: false, why: 'no matching signature' };
}

// ---------- GitHub Actions OIDC token check (no shared secret between Action and Worker) ----------
let jwksCache = null;
const b64u = (s) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((s.length + 3) % 4)), (c) => c.charCodeAt(0));
export async function verifyOidc(token, env, now = Math.floor(Date.now() / 1000)) {
  try {
    const [h, p, s] = token.split('.');
    const head = JSON.parse(new TextDecoder().decode(b64u(h)));
    const claims = JSON.parse(new TextDecoder().decode(b64u(p)));
    if (head.alg !== 'RS256') return null;
    if (!jwksCache || jwksCache.exp < now) {
      const r = await fetch((env.OIDC_JWKS_URL || OIDC_ISS + '/.well-known/jwks'));
      jwksCache = { keys: (await r.json()).keys, exp: now + 3600 };
    }
    const jwk = jwksCache.keys.find((k) => k.kid === head.kid);
    if (!jwk) return null;
    const key = await crypto.subtle.importKey('jwk', jwk, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
    if (!(await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, b64u(s), enc.encode(`${h}.${p}`)))) return null;
    const wf = `${REPO}/.github/workflows/${WORKFLOW}@refs/heads/main`;
    if (claims.iss !== (env.OIDC_ISS || OIDC_ISS) || claims.aud !== OIDC_AUD || claims.repository !== REPO) return null;
    if (claims.workflow_ref !== wf || claims.exp < now || (claims.nbf && claims.nbf > now + 60)) return null;
    return claims;
  } catch {
    return null;
  }
}

// ---------- dispatch the delivery workflow ----------
async function dispatch(env, inputs) {
  if (!env.GH_TOKEN) return { ok: false, status: 0, why: 'GH_TOKEN secret missing' };
  const r = await fetch(`${env.GH_API || 'https://api.github.com'}/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, {
    method: 'POST',
    headers: { authorization: 'Bearer ' + env.GH_TOKEN, accept: 'application/vnd.github+json', 'user-agent': 'funders-worker', 'content-type': 'application/json' },
    body: JSON.stringify({ ref: 'main', inputs }),
  });
  return { ok: r.status === 204, status: r.status };
}

const orderKey = (rid) => `order:${rid}`;
async function getOrder(env, rid) {
  return env.FUNDERS.get(orderKey(rid), 'json');
}
async function putOrder(env, rid, order) {
  order.updated = new Date().toISOString();
  await env.FUNDERS.put(orderKey(rid), JSON.stringify(order));
  return order;
}

// ---------- webhook ----------
const DONE = new Set(['queued', 'building', 'delivered', 'unmatched']);
async function webhook(req, env) {
  const body = await req.text();
  const v = await verifyStripe(body, req.headers.get('stripe-signature'), [env.STRIPE_WEBHOOK_SECRET, env.STRIPE_WEBHOOK_SECRET_TEST]);
  if (!v.ok) return json({ error: 'bad signature' }, 400);
  let event;
  try {
    event = JSON.parse(body);
  } catch {
    return json({ error: 'bad json' }, 400);
  }
  if (!['checkout.session.completed', 'checkout.session.async_payment_succeeded'].includes(event.type)) return json({ ignored: event.type });
  const s = event.data && event.data.object;
  const links = (env.FUNDERS_LINKS || DEFAULT_LINKS).split(',').map((x) => x.trim());
  if (!s || !links.includes(s.payment_link)) return json({ ignored: 'other product' });
  if (s.payment_status !== 'paid') return json({ ignored: 'not paid yet' });

  const rid = await reportId(s.id);
  const seen = await env.FUNDERS.get(`event:${event.id}`);
  const existing = await getOrder(env, rid);
  if (seen || (existing && DONE.has(existing.status))) return json({ duplicate: true, rid, status: existing && existing.status });

  const order = existing || { rid, session_id: s.id, live: !!event.livemode, created: new Date().toISOString(), attempts: 0 };
  order.attempts = (order.attempts || 0) + 1;
  order.status = 'queued';
  await putOrder(env, rid, order);
  const d = await dispatch(env, { session_id: s.id, livemode: String(!!event.livemode) });
  if (!d.ok) {
    order.status = 'dispatch-failed';
    order.last_error = `dispatch ${d.status}${d.why ? ' ' + d.why : ''}`;
    await putOrder(env, rid, order);
    return json({ error: 'dispatch failed, Stripe will retry', rid }, 500); // Stripe retries with backoff for up to 3 days
  }
  await env.FUNDERS.put(`event:${event.id}`, rid, { expirationTtl: 60 * 60 * 24 * 30 });
  return json({ queued: true, rid });
}

// ---------- private API for the delivery Action ----------
async function api(req, env, path) {
  const tok = (req.headers.get('authorization') || '').replace(/^Bearer /, '');
  if (!(await verifyOidc(tok, env))) return json({ error: 'unauthorized' }, 401);
  const url = new URL(req.url);
  if (path === 'order' && req.method === 'GET') {
    const o = await getOrder(env, url.searchParams.get('rid') || '');
    return o ? json(o) : json({ error: 'not found' }, 404);
  }
  if (path === 'order' && req.method === 'POST') {
    const b = await req.json();
    if (!/^[0-9a-f]{24}$/.test(b.rid || '')) return json({ error: 'bad rid' }, 400);
    const o = (await getOrder(env, b.rid)) || { rid: b.rid, created: new Date().toISOString(), attempts: 0 };
    return json(await putOrder(env, b.rid, Object.assign(o, b.patch || {})));
  }
  if (path === 'report' && req.method === 'PUT') {
    const b = await req.json();
    if (!/^[0-9a-f]{24}$/.test(b.rid || '') || typeof b.html !== 'string') return json({ error: 'bad report' }, 400);
    await env.FUNDERS.put(`report:${b.rid}:index.html`, b.html);
    if (typeof b.csv === 'string') await env.FUNDERS.put(`report:${b.rid}:report.csv`, b.csv);
    return json({ stored: b.rid });
  }
  if (path === 'orders' && req.method === 'GET') {
    const out = [];
    let cursor;
    do {
      const l = await env.FUNDERS.list({ prefix: 'order:', cursor });
      for (const k of l.keys) out.push(await env.FUNDERS.get(k.name, 'json'));
      cursor = l.list_complete ? null : l.cursor;
    } while (cursor);
    return json(out);
  }
  return json({ error: 'not found' }, 404);
}

// ---------- re-dispatch orders that never started (runs from the cron trigger) ----------
async function sweep(env) {
  const l = await env.FUNDERS.list({ prefix: 'order:' });
  const now = Date.now();
  for (const k of l.keys) {
    const o = await env.FUNDERS.get(k.name, 'json');
    if (!o || !o.session_id) continue;
    const age = now - Date.parse(o.updated || o.created);
    const stuck = (o.status === 'dispatch-failed' && age > 2 * 60 * 1000) || (['queued', 'building'].includes(o.status) && age > 20 * 60 * 1000);
    if (stuck && (o.attempts || 0) < 6) {
      o.attempts = (o.attempts || 0) + 1;
      const d = await dispatch(env, { session_id: o.session_id, livemode: String(!!o.live) });
      o.status = d.ok ? 'queued' : 'dispatch-failed';
      if (!d.ok) o.last_error = `dispatch ${d.status}`;
      await putOrder(env, o.rid, o);
    }
  }
}

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(sweep(env));
  },
  async fetch(req, env) {
    const url = new URL(req.url);
    const p = url.pathname;
    if (p === '/funders/stripe-webhook') return req.method === 'POST' ? webhook(req, env) : json({ error: 'POST only' }, 405);
    if (p.startsWith('/funders/_api/')) return api(req, env, p.slice('/funders/_api/'.length));
    if (p === '/funders/kick') return new Response('ok', { status: 202, headers: { 'cache-control': 'no-store' } }); // old thanks pages still call this
    if (p === '/funders') return Response.redirect(url.origin + '/funders/', 301);
    let rel = decodeURIComponent(p.replace(/^\/funders\//, ''));
    if (rel.includes('..')) return new Response('Not found', { status: 404 });
    if (rel === '' || rel.endsWith('/')) rel += 'index.html';
    else if (!rel.split('/').pop().includes('.')) return Response.redirect(url.origin + p + '/', 301);
    const ext = rel.split('.').pop();
    const m = rel.match(/^r\/([0-9a-f]{24})\/(index\.html|report\.csv)$/);
    if (m) {
      const v = await env.FUNDERS.get(`report:${m[1]}:${m[2]}`);
      if (v !== null) return paid(v, ext);
      // paid reports are served only from private storage, never from the public repo
      return new Response('<!doctype html><meta charset="utf-8"><title>Not ready</title><p>This report is not ready yet, or the link is wrong. Questions: collaboration@bilalhussain.dev</p>', { status: 404, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } });
    }
    const fresh = rel.startsWith('r/');
    const r = await fetch(RAW + rel + (fresh ? '?t=' + Date.now() : '?v=3'), fresh ? { cf: { cacheTtl: 0 } } : { cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': 600, '404': 0, '500-599': 0 } } });
    if (!r.ok) return new Response('<!doctype html><meta charset="utf-8"><title>Not found</title><p>Page not found. <a href="/funders/">Funder Finder Canada</a></p>', { status: 404, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } });
    const h = { 'content-type': TYPES[ext] || 'application/octet-stream', 'cache-control': fresh ? 'no-store' : 'public, max-age=600' };
    if (ext === 'csv') h['content-disposition'] = 'attachment; filename="funder-prospects.csv"';
    return new Response(r.body, { headers: h });
  },
};

function paid(body, ext) {
  const h = { 'content-type': TYPES[ext], 'cache-control': 'private, no-store', 'x-robots-tag': 'noindex, nofollow' };
  if (ext === 'csv') h['content-disposition'] = 'attachment; filename="funder-prospects.csv"';
  return new Response(body, { headers: h });
}
