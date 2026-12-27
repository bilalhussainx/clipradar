// The client's own results. Same sums as ../learn.py (test_page.mjs checks that they agree):
// a video's result is log2(views / the account's normal), averaged per choice and pulled to zero when there are few videos.
(function (root) {
  const PULL = 6, MIN_VIDEOS = 5, SURE = 2.3;
  const mean = a => a.reduce((s, x) => s + x, 0) / a.length;
  const median = a => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
  const spread = a => { const m = mean(a); return Math.sqrt(mean(a.map(x => (x - m) ** 2))); };

  // posts: [{platform, views, tags: {hook: 'question', ...}}] from one client
  function learn(posts) {
    const out = [];
    for (const p of [...new Set(posts.map(x => x.platform))].sort()) {
      const same = posts.filter(x => x.platform === p && x.views > 0);
      if (same.length < 2) continue;
      const normal = median(same.map(x => x.views));
      const cut = same.map(x => Math.max(-4, Math.min(4, Math.log2(x.views / normal)))), middle = mean(cut), groups = {};
      same.forEach((x, i) => { for (const [k, v] of Object.entries(x.tags || {})) if (v) (groups[k + '=' + v] ||= []).push(cut[i] - middle); });
      for (const [name, rs] of Object.entries(groups)) {
        const n = rs.length, effect = rs.reduce((s, x) => s + x, 0) / (n + PULL);
        const sure = n > 1 && Math.abs(mean(rs)) > SURE * Math.max(spread(rs), 0.3) / Math.sqrt(n);
        const verdict = n < MIN_VIDEOS ? 'too early' : !sure || Math.abs(effect) < 0.15 ? 'no clear effect' : effect > 0 ? 'do more' : 'do less';
        out.push({ platform: p, name, effect, times: 2 ** effect, videos: n, verdict });
      }
    }
    return out.sort((a, b) => b.effect - a.effect);
  }
  root.deskLearn = { learn, median };
})(typeof globalThis !== 'undefined' ? globalThis : this);
