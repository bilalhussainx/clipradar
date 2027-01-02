// Shared kit for the product films. Everything is a pure function of time t (seconds).
// Needs lib.js (clamp, lerp, seg, eo, snap, S, rnd, track, font, width, txt, rise, rr, disc) and caps.js (CAPS, LINES).
const W = 1080, H = 1920, IMG = {};
let g; const setG = (c) => (g = c);
const BS = "BigShoulders";
const at = (id) => LINES[id][0], end = (id) => LINES[id][1];
const fmt = (n) => Math.round(n).toLocaleString("en-CA");
const money = (n) => "$" + fmt(n);
const fill = (c) => { g.fillStyle = c; g.fill(); };
const stroke = (c, w) => { g.strokeStyle = c; g.lineWidth = w; g.lineJoin = "round"; g.lineCap = "round"; g.stroke(); };
const line = (pts, w, c) => { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); stroke(c, w); };
const bg = (c) => { g.fillStyle = c; g.fillRect(0, 0, W, H); };
// flat card with hard offset shadow and ink outline
const card = (x, y, w, h, c, o = {}) => {
  if (o.sh !== 0) { rr(g, x + (o.sh || 10), y + (o.sh || 10), w, h, o.r ?? 18); fill(o.sc || "rgba(0,0,0,.25)"); }
  rr(g, x, y, w, h, o.r ?? 18); fill(c); if (o.lw !== 0) stroke(o.ink || P.ink, o.lw || 5);
};
// scale-pop for an element that appears at time a
const pop = (t, a, d = 0.35) => { const p = seg(t, a, a + d); return p <= 0 ? 0 : p >= 1 ? 1 : 1 + Math.sin(p * Math.PI) * 0.12 * (1 - p) + (eo(p) - 1); };
const withScale = (x, y, s, fn) => { if (s <= 0) return; g.save(); g.translate(x, y); g.scale(s, s); g.translate(-x, -y); fn(); g.restore(); };
// text that types itself
const typed = (s, p) => s.slice(0, Math.round(clamp(p) * s.length));
// wrap words to a width, returns lines
const wrap = (s, size, maxW, o) => { const out = []; let cur = ""; s.split(" ").forEach((w) => { const n = cur ? cur + " " + w : w; if (width(g, n, size, o) > maxW && cur) { out.push(cur); cur = w; } else cur = n; }); if (cur) out.push(cur); return out; };
// small label at the top of the frame: product name + source, so a muted viewer knows what this is
const tag = (t, name, src) => {
  const p = S(t, 0.05, 0.5);
  g.save(); g.globalAlpha = p;
  const w = width(g, name, 34, { w: 800 }) + 60;
  card(60, 150, w, 66, P.chip, { r: 33, sh: 0, lw: 0 });
  txt(g, name, 90, 195, 34, { w: 800, c: P.chipInk });
  txt(g, src, 60 + w + 24, 195, 30, { w: 600, c: P.muted });
  g.restore();
};
// captions: word-by-word chips, low third, above the platform UI
function caps(t) {
  const c = CAPS.find((c) => t >= c.t0 && t < c.t1); if (!c || t < c.words[0][1] - 0.02) return;
  const z = 58, o = { w: 800 }, ws = c.words.map(([w]) => width(g, w + " ", z, o)), all = ws.reduce((a, b) => a + b, 0);
  const n = Math.ceil(all / 900), aim = n > 1 ? all / n + 40 : 1e9; let row = 0, x = 0, bw = 0; const pos = [];
  c.words.forEach(([w], i) => { if (x + ws[i] > aim && row < n - 1) { row++; x = 0; } pos.push([x, row]); x += ws[i]; bw = Math.max(bw, x); });
  const Y = 1400, Hh = 96 + row * 72, X = 540 - (bw + 40) / 2;
  card(X, Y, bw + 40, Hh, P.capBg, { r: 14, sh: 8, lw: 0 });
  c.words.forEach(([w, a], i) => rise(g, w, X + 22 + pos[i][0], Y + 68 + pos[i][1] * 72, z, seg(t, a, a + 0.12), { ...o, c: /[0-9$%]/.test(w) ? P.hot : P.capInk }));
}
// scenes: [[startTime, fn], ...]; a quick push-wipe between them
function play(t, SC) {
  let k = 0; SC.forEach(([a], i) => { if (t >= a - (i ? 0.2 : 0)) k = i; });
  const a = SC[k][0], p = k ? S(t, a - 0.2, a + 0.15) : 1;
  if (p < 1) {
    g.save(); g.translate(-W * p * 0.25, 0); SC[k - 1][1](t); g.restore();
    g.save(); g.beginPath(); g.rect(W * (1 - p), 0, W, H); g.clip(); g.translate(W * (1 - p) * 0.4, 0); SC[k][1](t); g.restore();
    g.fillStyle = P.hot; g.fillRect(W * (1 - p) - 14, 0, 14, H);
  } else SC[k][1](t);
}
// a fake-but-faithful lookup box: types a query, then shows rows
function lookup(t, a, q, rows, o = {}) {
  const X = 90, Y = o.y || 430, Wd = 900;
  card(X, Y, Wd, 120, "#fff", { r: 20 });
  g.save(); g.beginPath(); g.arc(X + 60, Y + 56, 20, 0, 7); stroke(P.muted, 6); line([[X + 75, Y + 71], [X + 92, Y + 88]], 6, P.muted); g.restore();
  const p = seg(t, a + 0.2, a + 0.2 + q.length * 0.045), s = typed(q, p);
  txt(g, s, X + 120, Y + 78, 44, { w: 700, c: P.ink });
  if (p < 1 && Math.floor(t * 3) % 2 === 0) { const cx = X + 124 + width(g, s, 44, { w: 700 }); g.fillStyle = P.ink; g.fillRect(cx, Y + 36, 4, 52); }
  const r0 = a + 0.35 + q.length * 0.045;
  rows.forEach((r, i) => {
    const s2 = pop(t, r0 + 0.12 * i, 0.3); if (s2 <= 0) return;
    const yy = Y + 150 + i * 104;
    withScale(540, yy + 45, s2, () => {
      card(X, yy, Wd, 90, r.hi ? P.hot : "#fff", { r: 14, sh: 6, lw: 4 });
      txt(g, r.name, X + 30, yy + 58, 38, { w: 700, c: r.hi ? "#fff" : P.ink });
      if (r.v) txt(g, r.v, X + Wd - 30, yy + 58, 38, { w: 800, c: r.hi ? "#fff" : P.muted, a: "right" });
    });
  });
}
// closing card with the address
function endCard(t, a, url, lines, foot) {
  const p = S(t, a, a + 0.5);
  txt(g, lines[0], 540, 1000 - (1 - p) * 40, 66, { w: 800, c: P.ink, a: "center" });
  if (lines[1]) txt(g, lines[1], 540, 1080 - (1 - p) * 40, 44, { w: 600, c: P.muted, a: "center" });
  const s = pop(t, a + 0.4, 0.4);
  withScale(540, 1220, s, () => {
    const w = width(g, url, 50, { w: 800, f: "JetBrains Mono" }) + 80;
    card(540 - w / 2, 1165, w, 110, P.hot, { r: 55, sh: 10, lw: 5 });
    txt(g, url, 540, 1236, 50, { w: 800, c: "#fff", a: "center", f: "JetBrains Mono", ls: 0 });
  });
  if (foot) txt(g, foot, 540, 1340, 28, { w: 600, c: P.muted, a: "center" });
}
// time a caption word is heard (first match after time `after`)
const wordAt = (w, after = 0) => { for (const c of CAPS) for (const [x, a] of c.words) if (a >= after && x.replace(/[.,:!?]$/, "") === w) return a; return after; };
