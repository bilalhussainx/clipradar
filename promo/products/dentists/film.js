// "Where Toronto dentists are mentioned": AI Visibility Report. Figures from bilalhussain.dev/ai-visibility/c/dentists-toronto-on/
// and the BrightLocal study quoted on the product page (800 local searches in US cities, late 2024).
const P = { bg: "#0f1730", ink: "#0f1730", hot: "#ff6b3d", good: "#38d1b5", muted: "#9aa6c4", chip: "#38d1b5", chipInk: "#0f1730", capBg: "#ffffff", capInk: "#0f1730", panel: "#1b2648", line: "#2c3a66", fg: "#f4f6ff" };
const DUR = +(LINES.c6[1] + 1.6).toFixed(2);
const NAME = "AI Visibility Report", SRC = "Common Crawl links, Oct–Dec 2026";
const T = (s, x, y, z, o = {}) => txt(g, s, x, y, z, { c: P.fg, ...o });

function s1(t) { // a chat question and where the answer comes from
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("c1"), q = "Best dentist near me in Toronto?";
  const s = pop(t, a + 0.1, 0.35);
  withScale(800, 470, s, () => { const w = width(g, q, 44, { w: 700 }) + 70; card(1000 - w, 420, w, 100, P.good, { r: 40, sh: 0, lw: 0 }); txt(g, typed(q, seg(t, a + 0.3, a + 1.6)), 1000 - w + 35, 485, 44, { w: 700, c: P.ink }); });
  const r = pop(t, a + 1.9, 0.35);
  withScale(300, 700, r, () => {
    card(80, 580, 760, 560, P.panel, { r: 30, sh: 0, lw: 0 });
    for (let i = 0; i < 4; i++) { rr(g, 130, 640 + i * 52, [620, 560, 640, 380][i] * clamp(seg(t, a + 2.1 + i * 0.15, a + 2.6 + i * 0.15)), 24, 12); fill(P.line); }
    T("Sources", 130, 900, 36, { w: 800, c: P.muted });
    const src = [["clinic site", P.line], ["directory", P.hot], ["clinic site", P.line], ["local listing", P.hot], ["directory", P.hot]];
    let x = 130, y = 940;
    src.forEach(([l, c], i) => {
      const w = width(g, l, 32, { w: 700 }) + 44; if (x + w > 800) { x = 130; y += 80; }
      const k = wordAt("only", a) + i * 0.12, sp = pop(t, k, 0.3);
      withScale(x + w / 2, y + 30, sp, () => { card(x, y, w, 60, c, { r: 30, sh: 0, lw: 0 }); txt(g, l, x + 22, y + 42, 32, { w: 700, c: c === P.hot ? P.ink : P.fg }); });
      x += w + 16;
    });
  });
}
function s2(t) { // 42% of sources
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("c2"), k = wordAt("42%", a) - 0.15, p = eo(seg(t, k, k + 1.4)), cx = 540, cy = 830;
  T("Sources ChatGPT showed", 540, 380, 52, { w: 800, a: "center" });
  T("800 local searches, US cities", 540, 440, 38, { w: 600, c: P.muted, a: "center" });
  g.beginPath(); g.arc(cx, cy, 280, 0, 7); stroke(P.line, 110);
  g.beginPath(); g.arc(cx, cy, 280, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * 0.42 * p); stroke(P.hot, 110);
  T(Math.round(42 * p) + "%", cx, cy + 55, 190, { f: BS, w: 900, a: "center", ls: 0 });
  const l = S(t, wordAt("directories", a) - 0.1, wordAt("directories", a) + 0.3);
  g.save(); g.globalAlpha = l;
  T("directories and other sites", 540, 1250, 46, { w: 800, a: "center", c: P.hot });
  T("that mention businesses", 540, 1310, 46, { w: 800, a: "center", c: P.hot });
  g.restore();
  T("BrightLocal study, late 2024", 540, 1365, 28, { w: 600, c: P.muted, a: "center" });
}
// a fixed random cloud of clinics
const CL = Array.from({ length: 1092 }, (_, i) => { const r = Math.sqrt(rnd(i)) * 400, a = rnd(i + 5000) * Math.PI * 2; return [540 + Math.cos(a) * r * 1.05, 880 + Math.sin(a) * r * 1.15]; });
function s3(t) {
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("c3"), k = a + 0.4;
  T(fmt(1092 * eo(seg(t, k, k + 1.6))), 540, 430, 170, { f: BS, w: 900, a: "center", ls: 0 });
  T("independent dental clinics in Toronto", 540, 500, 42, { w: 700, a: "center", c: P.muted });
  CL.forEach(([x, y], i) => { const p = seg(t, k + rnd(i + 99) * 1.6, k + 0.2 + rnd(i + 99) * 1.6); if (p > 0) disc(g, x, y + 80, 6 * p, P.good); });
}
const SITES = [["DentistFind", 43], ["Canada Dental Network", 33], ["hellodent.com", 32], ["smiledirectory.ca", 31]];
function s4(t) {
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("c4");
  T(fmt(927 * eo(seg(t, a + 0.1, a + 1.5))), 540, 430, 170, { f: BS, w: 900, a: "center", ls: 0 });
  T("websites link to 2+ clinics in Ontario", 540, 500, 42, { w: 700, a: "center", c: P.muted });
  CL.forEach(([x, y], i) => disc(g, x, y + 60, 4.5, i % 3 ? P.line : "#3b4d80"));
  const k = wordAt("DentistFind", a) - 0.2;
  // top site: lines to 43 Toronto clinics
  const hub = [540, 940], p = seg(t, k, k + 1.2);
  if (p > 0) for (let i = 0; i < 43; i++) { const [x, y] = CL[(i * 23) % 1092], q = clamp(p * 1.4 - i / 60); if (q > 0) { line([hub, [lerp(hub[0], x, q), lerp(hub[1], y + 60, q)]], 2.5, "rgba(255,107,61,.7)"); disc(g, x, y + 60, 7 * q, P.hot); } }
  withScale(540, 940, pop(t, k, 0.35), () => { card(330, 895, 420, 90, P.hot, { r: 45, sh: 0, lw: 0 }); txt(g, "DentistFind → 43", 540, 955, 44, { w: 800, c: P.ink, a: "center" }); });
  const l = S(t, k + 1.6, k + 2.0);
  g.save(); g.globalAlpha = l;
  card(140, 1130, 800, 230, P.panel, { r: 20, sh: 0, lw: 0 });
  SITES.slice(1).forEach(([n, v], i) => { T(n, 180, 1190 + i * 62, 38, { w: 700 }); T(v + " in Toronto", 900, 1190 + i * 62, 38, { w: 800, a: "right", c: P.good }); });
  g.restore();
}
function s5(t) { // your clinic, left off
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("c5"), hub = [540, 560];
  withScale(540, 560, pop(t, a, 0.35), () => { card(330, 510, 420, 100, P.panel, { r: 20, sh: 0, lw: 3, ink: P.good }); T("directory", 540, 578, 44, { w: 800, a: "center" }); });
  const peers = [[200, 900], [380, 960], [700, 960], [880, 900]];
  peers.forEach(([x, y], i) => { const p = seg(t, a + 0.4 + i * 0.12, a + 0.8 + i * 0.12); if (p <= 0) return; line([[hub[0], hub[1] + 50], [lerp(hub[0], x, eo(p)), lerp(hub[1] + 50, y - 40, eo(p))]], 5, P.good); disc(g, x, y, 40, P.good); T("clinic", x, y + 90, 32, { w: 700, a: "center", c: P.muted }); });
  const you = pop(t, a + 1.2, 0.4);
  withScale(540, 1230, you, () => { disc(g, 540, 1230, 60, P.hot); T("YOU", 540, 1245, 40, { w: 900, a: "center", c: P.ink }); });
  const d = S(t, wordAt("start", a) - 0.2, wordAt("start", a) + 0.4);
  if (d > 0) { g.setLineDash([18, 16]); line([[540, 1165], [540, lerp(1165, 615, d)]], 6, P.hot); g.setLineDash([]); T("start here", 570, 1100, 40, { w: 800, c: P.hot }); }
}
function s6(t) {
  bg(P.bg); tag(t, NAME, SRC);
  const a = at("c6");
  T("Which sites mention your", 540, 560, 60, { w: 800, a: "center" });
  T("competitors, but not you?", 540, 640, 60, { w: 800, a: "center" });
  const P2 = P; // end card text colours on dark
  const s = pop(t, a + 0.6, 0.4), url = "bilalhussain.dev/ai-visibility";
  withScale(540, 860, s, () => { const w = width(g, url, 46, { w: 800, f: "JetBrains Mono" }) + 80; card(540 - w / 2, 805, w, 110, P2.hot, { r: 55, sh: 0, lw: 0 }); txt(g, url, 540, 876, 46, { w: 800, c: P.ink, a: "center", f: "JetBrains Mono", ls: 0 }); });
  T("Free check for 12 trades across Canada", 540, 1010, 40, { w: 700, a: "center", c: P.muted });
  T("No one can promise AI will name you. AI voice.", 540, 1330, 28, { w: 600, a: "center", c: P.muted });
}
const SCENES = [[0, s1], [at("c2") - 0.1, s2], [at("c3") - 0.1, s3], [at("c4") - 0.1, s4], [at("c5") - 0.1, s5], [at("c6") - 0.1, s6]];
function render(u) { setG(document.getElementById("c").getContext("2d")); const t = clamp(u, 0, DUR - 1e-4); play(t, SCENES); if (!window.NOCAPS) caps(t); }
window.render = render; window.DUR = DUR;
