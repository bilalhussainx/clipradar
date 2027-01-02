// "Don't plan around the average": Funder Finder, grant size. Figures from promo/01-grant-size.md (CRA T3010, FY2025).
const P = { bg: "#f3efe6", ink: "#14231c", hot: "#e8542f", good: "#1f8a5b", muted: "#5d6b63", chip: "#14231c", chipInk: "#f3efe6", capBg: "#14231c", capInk: "#ffffff", bar: "#9cc7b1" };
const DUR = +(LINES.a7[1] + 1.6).toFixed(2);
const NAME = "Funder Finder", SRC = "CRA open data";

function s1(t) { // the average, then the stamp
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("a1"), b = at("a2");
  txt(g, "Average foundation grant", 540, 620, 56, { w: 700, c: P.muted, a: "center" });
  txt(g, "in Canada, 2025", 540, 690, 56, { w: 700, c: P.muted, a: "center" });
  const v = 59600 * eo(seg(t, a + 0.6, a + 3.0));
  const sc = 1 + 0.04 * Math.sin(seg(t, a + 3.0, a + 3.4) * Math.PI);
  withScale(540, 900, sc, () => txt(g, money(v), 540, 960, 230, { f: BS, w: 900, c: P.ink, a: "center", ls: 0 }));
  const k = S(t, b + 0.1, b + 0.45); // strike + stamp
  if (k > 0) {
    line([[150, 900], [lerp(150, 930, k), lerp(900, 880, k)]], 18, P.hot);
    const s = pop(t, b + 0.5, 0.3);
    withScale(540, 1160, s, () => {
      g.save(); g.translate(540, 1160); g.rotate(-0.06);
      rr(g, -330, -75, 660, 150, 16); stroke(P.hot, 12);
      txt(g, "DON'T PLAN ON IT", 0, 30, 84, { f: BS, w: 900, c: P.hot, a: "center", ls: 0.02 });
      g.restore();
    });
  }
}
// share of gifts by size, all foundations
const BINS = [["$250+", 12], ["$1K+", 27], ["$5K+", 16], ["$10K+", 19], ["$25K+", 10], ["$50K+", 7], ["$100K+", 9]];
function s2(t) {
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("a3"), b = at("a4");
  txt(g, fmt(76841 * eo(seg(t, a + 0.3, a + 2.2))), 540, 470, 150, { f: BS, w: 900, c: P.ink, a: "center", ls: 0 });
  txt(g, "gifts from foundations, 2025", 540, 540, 46, { w: 700, c: P.muted, a: "center" });
  const X0 = 110, BW = 110, GAP = 17, BASE = 1130, K = 15;
  BINS.forEach(([l, v], i) => {
    const h = v * K * eo(seg(t, a + 0.8 + i * 0.12, a + 1.5 + i * 0.12)), x = X0 + i * (BW + GAP);
    if (h > 0) card(x, BASE - h, BW, h, i === 2 ? P.good : P.bar, { r: 8, sh: 0, lw: 4 });
    txt(g, l, x + BW / 2, BASE + 50, 32, { w: 700, c: P.muted, a: "center" });
    if (h > 20) txt(g, v + "%", x + BW / 2, BASE - h - 16, 34, { w: 800, c: P.ink, a: "center" });
  });
  line([[90, BASE], [990, BASE]], 5, P.ink);
  // average flies off to the right; typical lands in the $5K-10K bar
  const av = S(t, b + 0.2, b + 1.2);
  if (av > 0) {
    const x = lerp(540, 1010, av);
    line([[x, 640], [x, BASE]], 6, P.hot);
    txt(g, "AVERAGE", x - 14, 690, 38, { w: 800, c: P.hot, a: "right" });
    txt(g, "$59,600", x - 14, 740, 48, { f: BS, w: 900, c: P.hot, a: "right", ls: 0 });
    txt(g, "→ off the chart", x - 14, 790, 30, { w: 600, c: P.hot, a: "right" });
  }
  const ty = pop(t, wordAt("$6,500", b) - 0.1, 0.4);
  withScale(X0 + 2 * (BW + GAP) + BW / 2, 705, ty, () => {
    const x = X0 + 2 * (BW + GAP) + BW / 2;
    line([[x, 770], [x, 1130 - 16 * 15]], 5, P.good);
    card(x - 150, 640, 300, 130, P.good, { r: 16 });
    txt(g, "TYPICAL", x, 690, 34, { w: 800, c: "#fff", a: "center" });
    txt(g, "$6,500", x, 750, 60, { f: BS, w: 900, c: "#fff", a: "center", ls: 0 });
  });
}
function s3(t) { // private vs public
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("a5");
  txt(g, "Typical gift", 540, 470, 70, { w: 800, c: P.ink, a: "center" });
  const rows = [["Private foundation", 10000, a + 0.3], ["Community / public", 5000, a + 2.2]];
  rows.forEach(([l, v, a0], i) => {
    const y = 640 + i * 330, p = eo(seg(t, a0, a0 + 0.8));
    if (p <= 0) return;
    txt(g, l, 100, y, 48, { w: 700, c: P.muted });
    card(100, y + 30, 860 * (v / 10000) * p, 150, i ? P.bar : P.good, { r: 14 });
    txt(g, money(v * p), 130, y + 135, 90, { f: BS, w: 900, c: i ? P.ink : "#fff", ls: 0 });
  });
}
function s4(t) { // same food bank, two funders, very different asks
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("a6");
  txt(g, "Two funders of the same food bank", 540, 360, 50, { w: 800, c: P.ink, a: "center" });
  txt(g, "Each one's typical gift, across everything it funds", 540, 420, 34, { w: 600, c: P.muted, a: "center" });
  const BASE = 1250, K = 0.0056; // 125,000 -> 700px
  [["Toronto Foundation", 5000, wordAt("$5,000", a) - 0.1, 270], ["The Sprott Foundation", 125000, wordAt("$125,000", a) - 0.1, 810]].forEach(([n, v, a0, x]) => {
    const p = eo(seg(t, a0, a0 + 1.1)), q = pop(t, a + 0.9 + (x > 500 ? 0.25 : 0), 0.35);
    if (q <= 0) return;
    if (p <= 0) { withScale(x, BASE - 60, q, () => { rr(g, x - 130, BASE - 120, 260, 120, 10); g.setLineDash([14, 12]); stroke(P.muted, 5); g.setLineDash([]); txt(g, "?", x, BASE - 30, 90, { f: BS, w: 900, c: P.muted, a: "center" }); }); wrap(n, 38, 360, { w: 700 }).forEach((l, i) => txt(g, l, x, BASE + 60 + i * 46, 38, { w: 700, c: P.muted, a: "center" })); return; }
    const h = Math.max(12, v * K * p);
    card(x - 130, BASE - h, 260, h, v > 50000 ? P.hot : P.good, { r: 10, sh: 8 });
    txt(g, money(v * p), x, BASE - h - 30, 76, { f: BS, w: 900, c: P.ink, a: "center", ls: 0 });
    wrap(n, 38, 360, { w: 700 }).forEach((l, i) => txt(g, l, x, BASE + 60 + i * 46, 38, { w: 700, c: P.muted, a: "center" }));
  });
  line([[90, BASE], [990, BASE]], 5, P.ink);
}
function s5(t) {
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("a7");
  txt(g, "Free lookup: who funds any charity?", 540, 360, 48, { w: 800, c: P.ink, a: "center" });
  const out = S(t, a + 4.0, a + 4.5);
  g.save(); g.globalAlpha = 1 - out;
  lookup(t, a, "Daily Bread Food Bank", [{ name: "Who funded it, which years, how much" }, { name: "Toronto Foundation", v: "typical $5,000" }, { name: "The Sprott Foundation", v: "typical $125K", hi: 1 }], { y: 460 });
  g.restore();
  if (out > 0) { g.save(); g.globalAlpha = out; endCard(t, a + 4.0, "bilalhussain.dev/funders", ["Check before you ask.", "Free lookup, or $49 for 100 new funders ranked for you"], "Medians from CRA T3010 open data. AI voice."); g.restore(); }
}
const SCENES = [[0, s1], [at("a3") - 0.1, s2], [at("a5") - 0.1, s3], [at("a6") - 0.1, s4], [at("a7") - 0.1, s5]];
function render(u) { setG(document.getElementById("c").getContext("2d")); const t = clamp(u, 0, DUR - 1e-4); play(t, SCENES); if (!window.NOCAPS) caps(t); }
window.render = render; window.DUR = DUR;
