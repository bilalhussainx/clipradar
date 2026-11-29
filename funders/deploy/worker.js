// funders Worker (route bilalhussain.dev/funders*): serves Funder Finder Canada from GitHub raw.
const BASE = 'https://raw.githubusercontent.com/bilalhussainx/clipradar/refs/heads/claude/project-thread-jqp96x/funders/site/';
const TYPES = { html: 'text/html; charset=utf-8', xml: 'application/xml', txt: 'text/plain; charset=utf-8', css: 'text/css', js: 'application/javascript', json: 'application/json; charset=utf-8', csv: 'text/csv; charset=utf-8' };
export default {
  async fetch(req) {
    const url = new URL(req.url);
    const p = url.pathname;
    if (p === '/funders') return Response.redirect(url.origin + '/funders/', 301);
    let rel = decodeURIComponent(p.replace(/^\/funders\//, ''));
    if (rel.includes('..')) return new Response('Not found', { status: 404 });
    if (rel === '' || rel.endsWith('/')) rel += 'index.html';
    else if (!rel.split('/').pop().includes('.')) return Response.redirect(url.origin + p + '/', 301);
    const fresh = rel.startsWith('r/');
    const src = BASE + rel + (fresh ? '?t=' + Date.now() : '?v=2');
    const r = await fetch(src, fresh ? { cf: { cacheTtl: 0 } } : { cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': 600, '404': 0, '500-599': 0 } } });
    if (!r.ok) return new Response('<!doctype html><meta charset="utf-8"><title>Not found</title><p>Page not found. <a href="/funders/">Funder Finder Canada</a></p>', { status: 404, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } });
    const ext = rel.split('.').pop();
    const h = { 'content-type': TYPES[ext] || 'application/octet-stream', 'cache-control': fresh ? 'no-store' : 'public, max-age=600' };
    if (ext === 'csv') h['content-disposition'] = 'attachment; filename="funder-prospects.csv"';
    return new Response(r.body, { headers: h });
  }
};
