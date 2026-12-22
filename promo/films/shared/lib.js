// Small drawing kit. Everything is a pure function of time: same t, same frame.
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, p) => a + (b - a) * p;
const seg = (t, a, b) => clamp((t - a) / (b - a));
const eo = (p) => 1 - Math.pow(1 - p, 4);
const ei = (p) => p * p * p;
const eio = (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
// cubic-bezier(.7,0,.2,1): the one precise curve used for every snap
const snap = (p) => {
  p = clamp(p);
  if (p === 0 || p === 1) return p;
  let lo = 0, hi = 1, u = p;
  for (let i = 0; i < 22; i++) {
    const x = 3 * (1 - u) * (1 - u) * u * 0.7 + 3 * (1 - u) * u * u * 0.2 + u * u * u;
    if (x < p) lo = u; else hi = u;
    u = (lo + hi) / 2;
  }
  return 3 * (1 - u) * u * u + u * u * u;
};
const S = (t, a, b) => snap(seg(t, a, b));
const rnd = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
// keyframes: [[time, value], ...] with snapped moves between them
const track = (t, ks) => {
  if (t <= ks[0][0]) return ks[0][1];
  for (let i = 1; i < ks.length; i++) if (t < ks[i][0]) return lerp(ks[i - 1][1], ks[i][1], snap(seg(t, ks[i - 1][0], ks[i][0])));
  return ks[ks.length - 1][1];
};
const font = (g, size, o = {}) => {
  g.font = `${o.w || 800} ${size}px ${o.f || "Archivo"}`;
  g.fontStretch = o.st || "normal";
  g.letterSpacing = `${(o.ls ?? (size >= 60 ? -0.025 : 0)) * size}px`;
};
const width = (g, s, size, o) => { font(g, size, o); return g.measureText(s).width; };
const txt = (g, s, x, y, size, o = {}) => {
  font(g, size, o);
  g.fillStyle = o.c || "#0b0b0b";
  g.textAlign = o.a || "left";
  g.textBaseline = "alphabetic";
  g.fillText(s, x, y);
};
// words rise out of a clip line; out > 0 sends them up and away
const rise = (g, s, x, y, size, p, o = {}, out = 0) => {
  if (p <= 0 || out >= 1) return;
  const h = size * 1.16, w = width(g, s, size, o) + size * 0.3;
  g.save(); g.beginPath();
  g.rect(o.a === "center" ? x - w / 2 : o.a === "right" ? x - w : x - size * 0.08, y - size * 0.9, w + size * 0.1, h); g.clip();
  txt(g, s, x, y + (1 - snap(p)) * h - snap(out) * h, size, o);
  g.restore();
};
const rr = (g, x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };
const disc = (g, x, y, r, c) => { g.fillStyle = c; g.beginPath(); g.arc(x, y, Math.max(0, r), 0, 7); g.fill(); };
