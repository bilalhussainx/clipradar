// Render share images for blog posts: blog/assets/<slug>.png (1200x630) and <slug>-pin.png (1000x1500).
// Run locally before committing a new post: node scraper/cards.js  (needs Playwright; not run in CI).
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const root = path.join(__dirname, '..', 'blog');
const esc = s => s.replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
const html = (p, w, h, pin) => `<html><body style="margin:0;width:${w}px;height:${h}px;background:#0B1026;color:#fff;font-family:Georgia,serif;display:flex;flex-direction:column;justify-content:space-between;padding:${pin ? 90 : 64}px;box-sizing:border-box">
<div style="font:700 ${pin ? 30 : 24}px system-ui,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:#FBBF24">${esc(p.topic || 'Breakdown')} · ${esc(p.source.length)} ${esc(p.source.seen || 'watched end to end')}</div>
<div><div style="font-size:${pin ? 84 : 60}px;line-height:1.1;font-weight:700">${esc(p.card || p.title)}</div>
<div style="margin-top:28px;font:${pin ? 36 : 28}px/1.4 system-ui,sans-serif;color:#b9c2dc">${esc(p.card_sub || 'What was actually said, in order, and whether the numbers hold up.')}</div></div>
<div style="display:flex;align-items:center;gap:14px;font:700 ${pin ? 34 : 26}px system-ui,sans-serif"><span style="width:18px;height:18px;border-radius:50%;background:#22D3EE;display:inline-block"></span>Big Ideas Brief</div></body></html>`;
(async () => {
  const b = await chromium.launch();
  for (const f of fs.readdirSync(path.join(root, 'posts')).filter(f => f.endsWith('.md'))) {
    const slug = f.replace(/^\d{4}-\d{2}-\d{2}-/, '').replace(/\.md$/, '');
    const meta = JSON.parse(fs.readFileSync(path.join(root, 'posts', f), 'utf8').split('---\n')[1]);
    for (const [suffix, w, h] of [['', 1200, 630], ['-pin', 1000, 1500]]) {
      const out = path.join(root, 'assets', slug + suffix + '.png');
      if (fs.existsSync(out)) continue;
      const pg = await b.newPage({ viewport: { width: w, height: h } });
      await pg.setContent(html(meta, w, h, !!suffix));
      await pg.screenshot({ path: out });
      await pg.close();
      console.log('wrote', out);
    }
  }
  await b.close();
})();
