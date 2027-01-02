// "Which foundations fund food banks?": Funder Finder. Figures from promo/04-food-banks.md (CRA T3010, FY2023-2025).
const P = { bg: "#f3efe6", ink: "#14231c", hot: "#e8542f", good: "#1f8a5b", muted: "#5d6b63", chip: "#14231c", chipInk: "#f3efe6", capBg: "#14231c", capInk: "#ffffff", bar: "#9cc7b1", dot: "#c9d8cf" };
const DUR = +(LINES.b6[1] + 1.6).toFixed(2);
const NAME = "Funder Finder", SRC = "CRA open data, 2023–2025";

// dot grid helper: n dots, cols, area, colour per index
function grid(t, n, cols, x0, y0, step, r, col, appear) {
  for (let i = 0; i < n; i++) {
    const cx = x0 + (i % cols) * step, cy = y0 + Math.floor(i / cols) * step;
    const p = appear ? seg(t, appear + ((i % cols) + Math.floor(i / cols)) * 0.012, appear + 0.25 + ((i % cols) + Math.floor(i / cols)) * 0.012) : 1;
    if (p > 0) disc(g, cx, cy, r * eo(p), col(i));
  }
}
function s1(t) {
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("b1");
  txt(g, fmt(1073 * eo(seg(t, a + 0.2, a + 2.4))), 540, 470, 190, { f: BS, w: 900, c: P.ink, a: "center", ls: 0 });
  txt(g, "foundations gave to", 540, 550, 50, { w: 700, c: P.muted, a: "center" });
  txt(g, "Canadian food banks", 540, 610, 50, { w: 800, c: P.ink, a: "center" });
  grid(t, 1073, 39, 103, 690, 23, 8.5, () => P.good, a + 0.3);
}
function s2(t) { // one foundation, 62 food banks
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("b2"), cx = 540, cy = 900;
  for (let i = 0; i < 62; i++) {
    const ang = (i / 62) * Math.PI * 2 - Math.PI / 2, rad = 330 + (i % 2) * 60;
    const x = cx + Math.cos(ang) * rad, y = cy + Math.sin(ang) * rad, p = seg(t, a + 0.5 + i * 0.03, a + 0.8 + i * 0.03);
    if (p <= 0) continue;
    line([[cx, cy], [lerp(cx, x, eo(p)), lerp(cy, y, eo(p))]], 3, "rgba(31,138,91,.45)");
    const s = pop(t, a + 0.75 + i * 0.03, 0.25); withScale(x, y, s, () => { rr(g, x - 14, y - 14, 28, 28, 5); fill(P.bar); stroke(P.ink, 3); });
  }
  withScale(cx, cy, pop(t, a, 0.4), () => { disc(g, cx, cy, 120, P.good); g.beginPath(); g.arc(cx, cy, 120, 0, 7); stroke(P.ink, 6); txt(g, "RBC", cx, cy - 2, 70, { f: BS, w: 900, c: "#fff", a: "center", ls: 0 }); txt(g, "Foundation", cx, cy + 44, 32, { w: 700, c: "#fff", a: "center" }); });
  const n = Math.round(62 * clamp(seg(t, a + 0.5, a + 0.5 + 62 * 0.03)));
  txt(g, n + " food banks", 540, 420, 90, { f: BS, w: 900, c: P.ink, a: "center", ls: 0 });
}
function s3(t) { // 71% of 738 private foundations gave to one
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("b3"), k = wordAt("71%", a) - 0.1;
  txt(g, "738 private foundations", 540, 420, 64, { w: 800, c: P.ink, a: "center" });
  const one = Math.round(738 * 0.71), p = seg(t, k, k + 0.9);
  grid(t, 738, 30, 100, 520, 30, 11, (i) => (i < one * p ? P.hot : P.dot), a + 0.1);
  if (p > 0) {
    const s = pop(t, k + 0.5, 0.35);
    withScale(540, 1290, s, () => { card(250, 1220, 580, 130, P.hot, { r: 18 }); txt(g, "71% gave to just one", 540, 1305, 56, { w: 800, c: "#fff", a: "center" }); });
  }
}
function s4(t) { // 83% stayed in the province
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("b4"), p = eo(seg(t, a + 0.3, a + 1.8)), cx = 540, cy = 860;
  g.beginPath(); g.arc(cx, cy, 300, 0, 7); stroke(P.dot, 90);
  g.beginPath(); g.arc(cx, cy, 300, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * 0.83 * p); stroke(P.good, 90);
  txt(g, Math.round(83 * p) + "%", cx, cy + 50, 180, { f: BS, w: 900, c: P.ink, a: "center", ls: 0 });
  txt(g, "of private foundation gifts", 540, 1280, 46, { w: 700, c: P.muted, a: "center" });
  txt(g, "stayed in their own province", 540, 1340, 46, { w: 800, c: P.ink, a: "center" });
}
function s5(t) { // not a national top ten: the next town
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("b5"), k = Math.max(wordAt("They're", a) - 0.2, a + 2.9), x1 = S(t, a + 1.2, a + 1.6);
  const out = S(t, k, k + 0.4);
  if (out < 1) {
    g.save(); g.globalAlpha = 1 - out;
    card(190, 380, 700, 760, "#fff", { r: 20 });
    txt(g, "NATIONAL TOP 10", 540, 470, 56, { f: BS, w: 900, c: P.ink, a: "center", ls: 0.02 });
    for (let i = 0; i < 10; i++) { rr(g, 250, 520 + i * 58, 580 - (i * 37) % 200, 26, 13); fill(P.dot); }
    if (x1 > 0) { line([[220, 420], [lerp(220, 860, x1), lerp(420, 1110, x1)]], 16, P.hot); line([[860, 420], [lerp(860, 220, x1), lerp(420, 1110, x1)]], 16, P.hot); }
    g.restore();
  }
  if (out > 0) { // two towns, a road, the funders that already give there
    g.save(); g.globalAlpha = out;
    const A = [270, 900], B = [810, 900];
    line([A, [540, 820], B], 26, P.dot);
    [[A, "Your food bank"], [B, "The next town's"]].forEach(([[x, y], l], i) => {
      withScale(x, y, pop(t, k + 0.1 + i * 0.25, 0.35), () => { g.beginPath(); g.moveTo(x - 90, y + 60); g.lineTo(x - 90, y - 30); g.lineTo(x, y - 100); g.lineTo(x + 90, y - 30); g.lineTo(x + 90, y + 60); g.closePath(); fill(i ? P.good : "#fff"); stroke(P.ink, 6); });
      txt(g, l, x, y + 130, 40, { w: 800, c: P.ink, a: "center" });
    });
    for (let i = 0; i < 4; i++) { // funders drift from the next town toward yours
      const p = seg(t, k + 1.2 + i * 0.3, k + 2.4 + i * 0.3), x = lerp(810, 350 + i * 20, eo(p)), y = 640 - i * 60 + Math.sin(p * Math.PI) * -40;
      if (p > 0) { disc(g, x, y, 30, P.hot); g.beginPath(); g.arc(x, y, 30, 0, 7); stroke(P.ink, 4); txt(g, "$", x, y + 14, 38, { f: BS, w: 900, c: "#fff", a: "center" }); }
    }
    txt(g, "Funders already giving nearby", 540, 1260, 44, { w: 800, c: P.good, a: "center" });
    g.restore();
  }
}
function s6(t) {
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("b6");
  txt(g, "Look up 2 or 3 food banks near you", 540, 360, 46, { w: 800, c: P.ink, a: "center" });
  const out = S(t, a + 4.2, a + 4.7);
  g.save(); g.globalAlpha = 1 - out;
  lookup(t, a, "Greater Vancouver Food Bank", [{ name: "Its funders, years and totals" }, { name: "Beedie Foundation", v: "2023–2025" }, { name: "Vancouver Foundation", v: "2023–2025", hi: 1 }], { y: 460 });
  g.restore();
  if (out > 0) { g.save(); g.globalAlpha = out; endCard(t, a + 4.2, "bilalhussain.dev/funders", ["Note the names that repeat.", "Free lookup, or $49 for 100 new funders ranked for you"], "CRA T3010 open data. Past giving isn't an open call. AI voice."); g.restore(); }
}
const SCENES = [[0, s1], [at("b2") - 0.1, s2], [at("b3") - 0.1, s3], [at("b4") - 0.1, s4], [at("b5") - 0.1, s5], [at("b6") - 0.1, s6]];
function render(u) { setG(document.getElementById("c").getContext("2d")); const t = clamp(u, 0, DUR - 1e-4); play(t, SCENES); if (!window.NOCAPS) caps(t); }
window.render = render; window.DUR = DUR;
