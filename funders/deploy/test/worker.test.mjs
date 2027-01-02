// Local tests for the funders Worker: Stripe webhook signature, repeat safety, dispatch failures,
// OIDC-protected private API, private report serving and the cron sweep.
// Run: cd <dir with miniflare@3 installed> && node /path/to/worker.test.mjs
// Optional: E2E=1 keeps the Worker listening on port 8787 and writes a test OIDC token to $TOKEN_FILE.
import { Miniflare } from 'miniflare';
import { createHmac, generateKeyPairSync, createSign, createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const script = readFileSync(path.join(here, '..', 'worker.js'), 'utf8');
const WHSEC = 'whsec_test_local_only';
const LINK = 'plink_test_funders';
const { privateKey, publicKey } = generateKeyPairSync('rsa', { modulusLength: 2048 });
const jwk = { ...publicKey.export({ format: 'jwk' }), kid: 'k1', alg: 'RS256', use: 'sig' };

let dispatches = [];
let ghStatus = 204;
const b64u = (b) => Buffer.from(b).toString('base64url');
function oidc(claims = {}) {
  const now = Math.floor(Date.now() / 1000);
  const c = { iss: 'https://token.actions.githubusercontent.com', aud: 'funders-worker', repository: 'bilalhussainx/clipradar',
    workflow_ref: 'bilalhussainx/clipradar/.github/workflows/funders-deliver.yml@refs/heads/main', exp: now + 600, ...claims };
  const h = b64u(JSON.stringify({ alg: 'RS256', kid: 'k1', typ: 'JWT' })), p = b64u(JSON.stringify(c));
  const s = createSign('RSA-SHA256').update(`${h}.${p}`).sign(privateKey);
  return `${h}.${p}.${b64u(s)}`;
}

const mf = new Miniflare({
  modules: true, script, compatibilityDate: '2024-09-01',
  kvNamespaces: ['FUNDERS'],
  bindings: { STRIPE_WEBHOOK_SECRET: WHSEC, GH_TOKEN: 'gh_test_token_not_real', FUNDERS_LINKS: LINK },
  ...(process.env.E2E ? { port: 8787 } : {}),
  outboundService: async (req) => {
    const u = new URL(req.url);
    if (u.hostname === 'token.actions.githubusercontent.com') return new Response(JSON.stringify({ keys: [jwk] }));
    if (u.hostname === 'api.github.com') {
      dispatches.push(await req.json());
      return new Response(null, { status: ghStatus });
    }
    if (u.hostname === 'raw.githubusercontent.com') {
      return u.pathname.endsWith('/r/sample/index.html') ? new Response('<h1>sample</h1>') : new Response('nf', { status: 404 });
    }
    return new Response('blocked in test', { status: 599 });
  },
});

const base = 'https://bilalhussain.dev';
function signed(body, { secret = WHSEC, t = Math.floor(Date.now() / 1000) } = {}) {
  const v1 = createHmac('sha256', secret).update(`${t}.${body}`).digest('hex');
  return { 'stripe-signature': `t=${t},v1=${v1}`, 'content-type': 'application/json' };
}
function event(id, session, extra = {}) {
  return JSON.stringify({ id, type: 'checkout.session.completed', livemode: false,
    data: { object: { id: session, payment_link: LINK, payment_status: 'paid', ...extra } } });
}
const post = async (body, headers) => { const r = await mf.dispatchFetch(base + '/funders/stripe-webhook', { method: 'POST', body, headers }); return [r.status, await r.json()]; };
const rid = (s) => createHash('sha256').update(s).digest('hex').slice(0, 24);

let pass = 0, fail = 0;
function check(name, cond, info = '') {
  if (cond) { pass++; console.log('PASS', name); } else { fail++; console.log('FAIL', name, info); }
}

// 1. valid event queues one delivery
let b = event('evt_1', 'cs_test_A');
let [st, j] = await post(b, signed(b));
check('valid signed event is queued', st === 200 && j.queued, JSON.stringify(j));
check('  and dispatches the workflow once with the session', dispatches.length === 1 && dispatches[0].inputs.session_id === 'cs_test_A' && dispatches[0].ref === 'main');
// 2. same event again (Stripe retry)
[st, j] = await post(b, signed(b));
check('repeated event is a no-op', st === 200 && j.duplicate && dispatches.length === 1, JSON.stringify(j));
// 3. new event id, same session (e.g. async_payment_succeeded after completed)
b = event('evt_2', 'cs_test_A');
[st, j] = await post(b, signed(b));
check('second event for the same session is a no-op', st === 200 && j.duplicate && dispatches.length === 1);
// 4. bad signatures
b = event('evt_3', 'cs_test_B');
[st] = await post(b, signed(b, { secret: 'whsec_wrong' }));
check('wrong secret is rejected (400)', st === 400);
[st] = await post(b, signed(b, { t: Math.floor(Date.now() / 1000) - 1000 }));
check('old timestamp is rejected (400)', st === 400);
[st] = await post(b + ' ', signed(b));
check('tampered body is rejected (400)', st === 400);
[st] = await post(b, { 'content-type': 'application/json' });
check('missing signature is rejected (400)', st === 400);
check('  and nothing was dispatched', dispatches.length === 1);
// 5. other products on the same Stripe account
b = event('evt_4', 'cs_test_C', { payment_link: 'plink_other_product' });
[st, j] = await post(b, signed(b));
check('other product is ignored', st === 200 && j.ignored && dispatches.length === 1);
b = event('evt_5', 'cs_test_D', { payment_status: 'unpaid' });
[st, j] = await post(b, signed(b));
check('unpaid session is ignored', st === 200 && j.ignored && dispatches.length === 1);
// 6. GitHub down: 500 so Stripe retries, then the retry succeeds
ghStatus = 500;
b = event('evt_6', 'cs_test_E');
[st, j] = await post(b, signed(b));
const kv = await mf.getKVNamespace('FUNDERS');
let o = await kv.get('order:' + rid('cs_test_E'), 'json');
check('dispatch failure returns 500 and records dispatch-failed', st === 500 && o.status === 'dispatch-failed', JSON.stringify(o));
ghStatus = 204;
[st, j] = await post(b, signed(b));
o = await kv.get('order:' + rid('cs_test_E'), 'json');
check('Stripe retry after failure dispatches again and queues', st === 200 && j.queued && o.status === 'queued' && o.attempts === 2);
// 7. private API needs the Action's OIDC token
const api = (p, init = {}, tok) => mf.dispatchFetch(base + '/funders/_api/' + p, { ...init, headers: { 'content-type': 'application/json', ...(tok ? { authorization: 'Bearer ' + tok } : {}) } });
const R = rid('cs_test_A');
let r = await api('report', { method: 'PUT', body: JSON.stringify({ rid: R, html: '<h1>private report</h1>', csv: 'rank,funder\n1,x\n' }) });
check('API without token is refused (401)', r.status === 401);
r = await api('report', { method: 'PUT', body: JSON.stringify({ rid: R, html: 'x' }) }, oidc({ workflow_ref: 'bilalhussainx/clipradar/.github/workflows/other.yml@refs/heads/main' }));
check('token from another workflow is refused (401)', r.status === 401);
r = await api('report', { method: 'PUT', body: JSON.stringify({ rid: R, html: 'x' }) }, oidc({ repository: 'someone/fork' }));
check('token from a fork is refused (401)', r.status === 401);
r = await api('report', { method: 'PUT', body: JSON.stringify({ rid: R, html: 'x' }) }, oidc({ exp: 1 }));
check('expired token is refused (401)', r.status === 401);
const forged = oidc().split('.'); forged[1] = b64u(JSON.stringify({ iss: 'https://token.actions.githubusercontent.com', aud: 'funders-worker', repository: 'bilalhussainx/clipradar', workflow_ref: 'bilalhussainx/clipradar/.github/workflows/funders-deliver.yml@refs/heads/main', exp: 9e9, evil: 1 }));
r = await api('report', { method: 'PUT', body: JSON.stringify({ rid: R, html: 'x' }) }, forged.join('.'));
check('token with altered claims is refused (401)', r.status === 401);
r = await api('report', { method: 'PUT', body: JSON.stringify({ rid: R, html: '<h1>private report</h1>', csv: 'rank,funder\n1,x\n' }) }, oidc());
check('valid token stores the report', r.status === 200);
// 8. serving
r = await mf.dispatchFetch(`${base}/funders/r/${R}/`);
let t = await r.text();
check('paid report is served from private storage', r.status === 200 && t.includes('private report') && r.headers.get('x-robots-tag').includes('noindex') && r.headers.get('cache-control').includes('no-store'));
r = await mf.dispatchFetch(`${base}/funders/r/${R}/report.csv`);
check('paid CSV is served as a download', r.status === 200 && r.headers.get('content-disposition').includes('attachment'));
r = await mf.dispatchFetch(`${base}/funders/r/${'0'.repeat(24)}/`);
check('unknown report id is 404 and never falls back to the public repo', r.status === 404);
r = await mf.dispatchFetch(`${base}/funders/r/sample/`);
check('public sample report still comes from the repo', r.status === 200 && (await r.text()).includes('sample'));
// 9. cron sweep re-dispatches orders stuck in dispatch-failed
await kv.put('order:' + rid('cs_test_F'), JSON.stringify({ rid: rid('cs_test_F'), session_id: 'cs_test_F', live: false, status: 'dispatch-failed', attempts: 1, updated: new Date(Date.now() - 10 * 60000).toISOString() }));
const before = dispatches.length;
const sch = await mf.getWorker();
await sch.scheduled({ cron: '*/15 * * * *' });
o = await kv.get('order:' + rid('cs_test_F'), 'json');
check('cron sweep re-dispatches a stuck order', dispatches.length === before + 1 && o.status === 'queued', JSON.stringify(o));
// 10. old thanks pages calling /kick get a harmless answer
r = await mf.dispatchFetch(`${base}/funders/kick?s=x`);
check('/funders/kick is a harmless no-op now', r.status === 202);

console.log(`\n${pass} passed, ${fail} failed`);
if (process.env.E2E) {
  writeFileSync(process.env.TOKEN_FILE, oidc({ exp: Math.floor(Date.now() / 1000) + 3600 }));
  console.log('E2E: worker listening on http://127.0.0.1:8787');
} else {
  await mf.dispose();
  process.exit(fail ? 1 : 0);
}
