// "283 agents, 17 toolboxes": 50 s vertical film, second cut drawn as a factory cut open in elevation.
const PAPER = "#dfe9e6", INK = "#1d2030", GROUND = "#2c2a52", WALL = "#f6f8f4", RED = "#ea4b2d", SUN = "#f7b733", TEAL = "#1fa08f", BODY = "#9db4c9", SLAB = "#6f7ea3", GREY = "#b9c4cb";
const DUR = 50.4, IMG = {};
const BS = "BigShoulders";
let g; const setG = (c) => (g = c);
const LW = 6;
const ink = (w = LW) => { g.strokeStyle = INK; g.lineWidth = w; g.lineJoin = "round"; g.lineCap = "round"; g.stroke(); };
const fill = (c) => { g.fillStyle = c; g.fill(); };
const box = (x, y, w, h, c, o = {}) => { // flat shape, hard offset shadow, ink outline
  if (o.sh) { rr(g, x + o.sh, y + o.sh, w, h, o.r || 0); fill(o.sc || "rgba(29,32,48,.22)"); }
  rr(g, x, y, w, h, o.r || 0); fill(c); if (o.lw !== 0) ink(o.lw || LW);
};
const line = (pts, w, c) => { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.strokeStyle = c; g.lineWidth = w; g.lineJoin = "round"; g.lineCap = "round"; g.stroke(); };
const limb = (x0, y0, x1, y1, w, c, bend = 1) => { // two-bone arm or leg with an outlined sleeve
  const d = Math.hypot(x1 - x0, y1 - y0), L = Math.max(w * 2.6, d * 0.53), m = Math.sqrt(Math.max(0, L * L - (d / 2) ** 2)), nx = -(y1 - y0) / (d || 1), ny = (x1 - x0) / (d || 1);
  const p = [[x0, y0], [(x0 + x1) / 2 + nx * m * bend, (y0 + y1) / 2 + ny * m * bend], [x1, y1]];
  line(p, w + 9, INK); line(p, w, c);
};
// A faceless worker, 200 units tall, feet on (x, y).
const worker = (x, y, s, o = {}) => {
  g.save(); g.translate(x, y); g.scale(s * (o.flip ? -1 : 1), s);
  const c = o.c || TEAL, step = o.walk ? Math.sin(o.walk) * 20 : 0, bob = o.bob || 0;
  limb(-15, -78, -17 + step, -8, 17, INK, 0.0); limb(15, -78, 17 - step, -8, 17, INK, 0);
  g.translate(0, bob);
  const L = o.l || [-52, -78], R = o.r || [52, -78];
  if (o.back) limb(-30, -140, L[0], L[1], 15, c, -1);
  g.beginPath(); g.moveTo(-34, -150); g.quadraticCurveTo(0, -164, 34, -150); g.lineTo(38, -70); g.lineTo(-38, -70); g.closePath(); fill(c); ink(5);
  if (o.apron) { rr(g, -22, -132, 44, 60, 6); fill(WALL); ink(4); }
  g.beginPath(); g.arc(0, -182, 27, 0, 7); fill("#f3c9a8"); ink(5);
  g.beginPath(); g.arc(0, -188, 28, Math.PI, 0); g.lineTo(44, -186); g.lineTo(-28, -186); g.closePath(); fill(o.cap || SUN); ink(5);
  if (!o.back) limb(-30, -140, L[0], L[1], 15, c, -1);
  limb(30, -140, R[0], R[1], 15, c, 1);
  [L, R].forEach(([a, b]) => { g.beginPath(); g.arc(a, b, 9, 0, 7); fill("#f3c9a8"); ink(4); });
  if (o.hold) o.hold(L, R);
  g.restore();
};
const plaque = (s, x, y, z, o = {}) => { // enamel sign; hangs on chains when it drops in
  const w = width(g, s, z, { f: BS, w: 900, ls: 0.01 }) + z * 0.6 + (o.n ? z * 1.05 : 0), h = z * 1.26, drop = o.p === undefined ? 1 : o.p;
  if (drop <= 0) return w;
  const yy = y - (1 - eo(drop)) * 260 + Math.sin(clamp(drop) * 9) * 10 * (1 - drop), X = o.a === "center" ? x - w / 2 : x;
  if (o.chain) { line([[X + 30, yy - 900], [X + 30, yy]], 5, INK); line([[X + w - 30, yy - 900], [X + w - 30, yy]], 5, INK); }
  box(X, yy, w, h, o.c || WALL, { r: 8, sh: 9 });
  if (o.n) { g.beginPath(); g.arc(X + z * 0.68, yy + h / 2, z * 0.42, 0, 7); fill(o.nc || SUN); ink(5); txt(g, o.n, X + z * 0.68, yy + h / 2 + z * 0.24, z * 0.68, { f: BS, w: 900, a: "center", c: INK, ls: 0 }); }
  txt(g, s, X + z * 0.3 + (o.n ? z * 1.05 : 0), yy + h / 2 + z * 0.355, z, { f: BS, w: 900, c: o.tc || INK, ls: 0.01 });
  return w;
};
const pipe = (pts, w, c) => { line(pts, w + 12, INK); line(pts, w, c); g.save(); g.translate(-w * 0.2, -w * 0.2); line(pts, w * 0.16, "rgba(255,255,255,.55)"); g.restore(); };
const crate = (x, y, s, o = {}) => { g.save(); g.translate(x, y); g.rotate(o.rot || 0); box(-s / 2, -s, s, s, o.c || SUN, { lw: 5, r: 4 }); line([[-s / 2 + 8, -s + 8], [s / 2 - 8, -8]], 5, INK); line([[s / 2 - 8, -s + 8], [-s / 2 + 8, -8]], 5, INK); g.restore(); };
const belt = (x, y, w, t) => { box(x, y, w, 34, SLAB, { r: 17 }); for (let i = 0; i < w / 60; i++) { const X = x + 20 + ((i * 60 + t * 130) % (w - 40)); g.beginPath(); g.arc(X, y + 17, 7, 0, 7); fill(INK); } };
const lamp = (x, y, on) => { line([[x, y - 60], [x, y]], 5, INK); g.beginPath(); g.moveTo(x - 38, y + 26); g.lineTo(x - 14, y); g.lineTo(x + 14, y); g.lineTo(x + 38, y + 26); g.closePath(); fill(on ? SUN : SLAB); ink(5); };

// ---------- A. the crowd: every sign is that agent's real emoji ----------
const COLS = 19, PX = 52.5, PY = 52, CX0 = 67, CY0 = 588;
const seat = (i) => [CX0 + (i % COLS) * PX, CY0 + Math.floor(i / COLS) * PY];
const TOOLED = AGENTS.map((a, i) => (a[1] ? i : -1)).filter((i) => i >= 0);
const HERO = 41; // the Frontend Developer file
function crowd(t, z = 1) {
  const emo = seg(t, 4.95, 5.35), pick = S(t, 6.0, 6.45);
  for (let i = 0; i < AGENTS.length; i++) {
    const [x, y] = seat(i), has = AGENTS[i][1], k = has ? TOOLED.indexOf(i) : 0;
    const wave = Math.max(0, Math.sin(t * 5 - (x + y * 0.6) / 105)) * 7, dim = has ? 0 : pick * (1 - S(t, 7.75, 8));
    const up = has ? S(t, 6.02 + k * 0.02, 6.3 + k * 0.02) : 0, pop = 1 + 0.35 * Math.sin(clamp(emo * 1.6 - (x + y) / 3400) * Math.PI);
    g.save(); g.translate(x, y - wave - up * 6); g.scale(0.9, 0.9); if (up > 0) g.scale(1 + up * 0.22, 1 + up * 0.22);
    g.globalAlpha = 1 - dim * 0.72;
    // shoulders and cap peeking over the sign
    g.beginPath(); g.arc(0, -27, 11, 0, 7); fill("#f3c9a8"); ink(3.4);
    g.beginPath(); g.arc(0, -29, 12, Math.PI, 0); g.closePath(); fill(has && up > 0 ? RED : [TEAL, SUN, BODY][i % 3]); ink(3.4);
    g.scale(pop, pop); rr(g, -21, -21, 42, 40, 4); fill(up > 0 ? SUN : "#fff"); ink(3.4);
    g.font = "27px 'Noto Color Emoji'"; g.letterSpacing = "0px"; g.textAlign = "center"; g.textBaseline = "alphabetic"; g.fillStyle = INK; g.fillText(AGENTS[i][0], 0, 10);
    g.restore();
    if (up > 0) { g.save(); g.translate(x + 18, y + 10 - up * 6); g.scale(up, up); box(-13, -9, 28, 20, RED, { lw: 3.4, r: 3 }); g.beginPath(); g.arc(1, -10, 6, Math.PI, 0); ink(3.4); g.restore(); }
  }
}
function sceneA(t) {
  g.fillStyle = PAPER; g.fillRect(0, 0, 1080, 1920);
  const push = S(t, 7.75, 8.35), [hx, hy] = seat(HERO); // dive into one of them
  const z = lerp(1 + 0.035 * seg(t, 0, 7.7), 15, push * push), fx = lerp(540, hx, S(t, 7.75, 8.1)), fy = lerp(1000, hy, S(t, 7.75, 8.1));
  const near = 1 - S(t, 0.25, 2.5), zz = z * (1 + 3.4 * near);
  g.save(); g.translate(540, lerp(1000, 900, push)); g.scale(zz, zz); g.translate(-lerp(fx, 540, near), -lerp(fy, 990, near)); crowd(t); g.restore();
  if (push > 0) return;
  g.fillStyle = PAPER; g.fillRect(0, 0, 1080, 545); g.fillStyle = INK; g.fillRect(0, 541, 1080, 7 * near);
  txt(g, "Are they really agents?", 70, 268, 104, { f: BS, w: 900, ls: 0 });
  const b = t < 4.95 ? 0 : t < 6.02 ? 1 : 2, at = [0, 4.95, 6.02][b];
  const big = ["283", "283", "17"][b], sub = ["AI agents", "have an emoji", "list their tools"][b], p = b ? seg(t, at, at + 0.22) : 1;
  g.save(); g.translate(70, 505); g.scale(lerp(0.86, 1, eo(p)), lerp(0.86, 1, eo(p)));
  box(0, -208, 940, 190, b === 2 ? RED : b ? SUN : WALL, { r: 12, sh: 12, lw: 8 });
  txt(g, big, 30, -44, 200, { f: BS, w: 900, c: b === 2 ? "#fff" : INK, ls: 0 });
  const bw = width(g, big, 200, { f: BS, w: 900, ls: 0 });
  let z2 = 150; const o2 = { f: BS, w: 900, c: b === 2 ? "#fff" : INK, ls: 0 }; while (width(g, sub, z2, o2) > 940 - bw - 100) z2 -= 2;
  txt(g, sub, 30 + bw + 32, -46, z2, o2);
  g.restore();
}

// ---------- B. one agent, opened ----------
function sceneB(t) {
  g.fillStyle = PAPER; g.fillRect(0, 0, 1080, 1920);
  const inn = eo(seg(t, 8.0, 8.5)), side = S(t, 11.6, 12.1), stamp = seg(t, 14.55, 14.75);
  // the sheet: words copied from engineering-frontend-developer.md (MIT)
  const sx = lerp(70, 70, side), sy = lerp(1100, 300, inn), sh = lerp(960, 500, side);
  g.save(); g.beginPath(); g.rect(0, 0, 1080, 1340); g.clip();
  box(sx, sy, 940, sh, "#fff", { r: 10, sh: 14, lw: 8 });
  g.beginPath(); g.rect(sx, sy, 940, sh); g.clip();
  g.font = "120px 'Noto Color Emoji'"; g.letterSpacing = "0px"; g.textAlign = "left"; g.fillStyle = INK; g.fillText(AGENTS[HERO][0], sx + 40, sy + 150);
  txt(g, "Frontend", sx + 220, sy + 100, 96, { f: BS, w: 900, ls: 0 }); txt(g, "Developer", sx + 220, sy + 190, 96, { f: BS, w: 900, ls: 0 });
  const m = S(t, 9.55, 9.9), my = sy + 262;
  g.fillStyle = SUN; g.fillRect(sx + 30, my, 880 * m, 208);
  txt(g, "Memory: You remember", sx + 46, my + 84, 72, { w: 800 }); txt(g, "successful UI patterns", sx + 46, my + 172, 72, { w: 800 });
  [["Personality: Detail-oriented", 0], ["Experience: You've seen", 1], ["applications succeed", 2]].forEach(([s, i]) => txt(g, s, sx + 46, sy + 580 + i * 100, 66, { w: 600, c: "#6b7480" }));
  g.restore();
  if (side > 0) { // the memory drawer
    const y = lerp(1900, 850, eo(seg(t, 11.65, 12.1))), open = S(t, 12.35, 12.85) ;
    worker(860, y + 470, 1.75, { c: TEAL, cap: SUN, l: [lerp(-60, -128, open), lerp(-90, -112, open)], r: [54, -80], back: 0 });
    box(110, y, 520, 470, SLAB, { r: 10, sh: 14, lw: 8 });
    box(140, y + 250, 460, 190, BODY, { r: 6 }); box(320, y + 325, 100, 26, INK, { r: 8, lw: 0 });
    const ox = 0, dy = open * 38; // drawer front slides out and down, showing an empty tray
    box(140, y + 30, 460, 190, INK, { r: 6 });
    if (open > 0) { txt(g, "0 saved", 370, y + 122 , 86, { f: BS, w: 900, a: "center", c: SUN, ls: 0 }); }
    box(140, y + 30 + open * 112, 460, 190 - open * 84, BODY, { r: 6 });
    plaque("MEMORY", 370, y + 52 + open * 104, 60, { a: "center" });
    if (open > 0.5) for (let i = 0; i < 3; i++) { const q = seg(t, 12.7 + i * 0.35, 14.9 + i * 0.3); if (q <= 0 || q >= 1) continue; const X = 300 + i * 80 + Math.sin(q * 9 + i * 2) * 46, Y = y + 20 - q * 150, fl = Math.abs(Math.sin(t * 22 + i)) * 34 + 10; g.beginPath(); g.ellipse(X - fl / 2, Y, fl / 2, 22, 0.5, 0, 7); fill("#fff"); ink(4); g.beginPath(); g.ellipse(X + fl / 2, Y, fl / 2, 22, -0.5, 0, 7); fill("#fff"); ink(4); }
  }
  if (stamp > 0) { const s = lerp(1.7, 1, eo(stamp)); g.save(); g.translate(550, 640); g.rotate(-0.07); g.scale(s, s); g.globalAlpha = clamp(stamp * 3); box(-430, -150, 860, 260, TEAL, { r: 14, lw: 10, sh: 12 }); txt(g, "A GOOD PROMPT", 0, -20, 136, { f: BS, w: 900, a: "center", c: "#fff", ls: 0 }); txt(g, "with a job title", 0, 76, 88, { f: BS, w: 800, a: "center", c: "#fff", ls: 0 }); g.restore(); }
}

// ---------- C + D. Superpowers as a cut-away factory ----------
// World: one tower, four floors of 760, x 0..1080. Camera rides the job down.
const FH = 800, fy = (n) => 120 + n * FH;
const room = (n, c, lit) => {
  const y = fy(n); box(74, y, 932, FH - 70, lit ? WALL : "#8d93b4", { lw: 0 }); g.fillStyle = lit ? "#dfe6ea" : "#7b81a6"; g.fillRect(74, y + FH - 160, 932, 90);
  g.beginPath(); g.rect(74, y, 932, FH - 70); g.strokeStyle = c; g.lineWidth = 16; g.stroke(); g.beginPath(); g.rect(64, y - 10, 952, FH - 50); ink(6);
  g.fillStyle = SLAB; g.fillRect(52, y + FH - 58, 976, 46); g.beginPath(); g.rect(52, y + FH - 58, 976, 46); ink(6);
  for (let i = 0; i < 14; i++) { g.beginPath(); g.arc(90 + i * 69, y + FH - 35, 6, 0, 7); fill(INK); }
};
const sheetPaper = (x, y, w, h, rows, done = 0) => { box(x, y, w, h, "#fff", { r: 6, lw: 5 }); for (let i = 0; i < rows; i++) { const Y = y + 34 + i * ((h - 40) / rows); g.beginPath(); g.rect(x + 20, Y, 22, 22); fill(i < done ? TEAL : "#fff"); ink(4); g.fillStyle = INK; g.fillRect(x + 58, Y + 6, (w - 88) * [0.95, 0.7, 0.85, 0.6, 0.9][i % 5], 10); } };
const floorY = (n) => fy(n) + FH - 74;
function tower(t) {
  const lit = [t > 16.2, t > 21.3 || t < 18.75, t > 23.7 || t < 18.75, t > 25.9 || t < 18.75];
  g.fillStyle = GROUND; g.fillRect(-20, 20, 1120, FH * 5 + 60); box(-6, 34, 1092, FH * 5 + 30, "rgba(0,0,0,0)", { lw: 44 }); g.strokeStyle = BODY; g.lineWidth = 30; g.strokeRect(-6, 34, 1092, FH * 5 + 30);
  // 1 ASK
  room(0, SUN, lit[0]); let y = floorY(0);
  const ask = seg(t, 19.0, 19.4), ans = seg(t, 20.2, 20.6);
  worker(300, y, 1.9, { c: TEAL, cap: SUN, r: [70, lerp(-90, -150, S(t, 19, 19.4))], l: [-50, -80] });
  worker(800, y, 1.9, { c: RED, cap: INK, flip: 1, r: [60, lerp(-80, -140, S(t, 20.1, 20.4))], l: [-50, -78] });
  if (ask > 0) { g.save(); g.translate(410, y - 420); g.scale(back(ask), back(ask)); bubble(0, -180, 300, 150, WALL); txt(g, "What for?", 150, -80, 68, { f: BS, w: 900, a: "center", ls: 0 }); g.restore(); }
  if (ans > 0) { g.save(); g.translate(990, y - 420); g.scale(back(ans), back(ans)); bubble(-262, -240, 262, 170, SUN, 1); txt(g, "This.", -131, -122, 104, { f: BS, w: 900, a: "center", ls: 0 }); g.restore(); }
  plaque("ASK", 110, fy(0) + 26, 100, { n: "1" });
  // 2 PLAN
  room(1, TEAL, lit[1]); y = floorY(1); lamp(300, fy(1) + 210, lit[1]);
  const pr = seg(t, 22.0, 23.3);
  g.save(); g.beginPath(); g.rect(480, y - 560, 420, 560 - 250 + 20); g.clip(); sheetPaper(520, y - 250 - 330 * pr, 340, 360, 5, 0); g.restore();
  box(440, y - 250, 500, 160, RED, { r: 14 }); box(470, y - 262, 440, 30, INK, { r: 8, lw: 0 }); txt(g, "plan.md", 690, y - 142, 100, { f: BS, w: 900, a: "center", c: "#fff", ls: 0 }); box(480, y - 90, 420, 88, SLAB, { r: 6 });
  const tap = t > 21.9 && t < 23.4 ? Math.sin(t * 26) * 12 : 0;
  worker(300, y, 1.9, { c: TEAL, cap: SUN, r: [88, -112 + tap], l: [76, -104 - tap] });
  plaque("PLAN", 110, fy(1) + 26, 100, { n: "2" });
  // 3 BUILD: a new worker drops in for every task
  room(2, SUN, lit[2]); y = floorY(2);
  [210, 540, 870].forEach((x, i) => {
    const d = seg(t, 24.0 + i * 0.32, 24.4 + i * 0.32), yy = lerp(y - 1000, y, eo(d)); if (d <= 0) return;
    const hit = d >= 1 ? Math.max(0, Math.sin((t - i * 0.17) * Math.PI * 4)) : 0;
    if (d < 1) line([[x, yy - 1000], [x, yy - 400]], 6, INK);
    box(x + 26, y - 118, 130, 116, SLAB, { r: 4 }); const bad = i === 1 && t > 27.5; if (!(i === 1 && t > 25.7 && t < 28.7)) crate(x + 91, y - 118, 92, { c: [SUN, RED, TEAL][i] });
    worker(x - 40, yy, 1.5, { c: [TEAL, BODY, SUN][i], cap: [RED, SUN, INK][i], r: [lerp(64, 84, hit), lerp(-190, -120, hit)], l: [40, -100], hold: (l, r) => { line([[r[0], r[1]], [r[0] + 30, r[1] - 34]], 9, INK); g.save(); g.translate(r[0] + 32, r[1] - 36); g.rotate(-0.8); box(-11, -24, 22, 48, GREY, { lw: 4 }); g.restore(); } });
  });
  plaque("BUILD", 110, fy(2) + 26, 100, { n: "3" });
  // 4 CHECK
  room(3, RED, lit[3]); y = floorY(3); belt(110, y - 120, 860, t);
  const verdict = seg(t, 27.55, 27.8), backUp = t > 28.35;
  worker(250, y, 2.0, { c: RED, cap: INK, r: [lerp(62, 92, S(t, 26.6, 26.9)), -128], l: [-50, -80], hold: (l, r) => { g.beginPath(); g.arc(r[0] + 34, r[1] - 26, 26, 0, 7); g.fillStyle = "rgba(255,255,255,.75)"; g.fill(); ink(8); line([[r[0], r[1]], [r[0] + 15, r[1] - 9]], 10, INK); } });
  // the return pipe, up the right side
  plaque("CHECK", 110, fy(3) + 26, 100, { n: "4" });
  // the job that fails: falls from BUILD, gets checked, goes back up
  if (t > 25.7 && t < 28.75) {
    const fall = Math.pow(seg(t, 25.7, 26.15), 2), roll = seg(t, 26.15, 26.7), up = S(t, 28.2, 28.7);
    let X = lerp(631, 560, roll), Y = lerp(floorY(2) - 118, y - 124, fall);
    const out = S(t, 28.0, 28.2); // pushed right, up the return pipe, back onto the bench
    if (out > 0) { X = lerp(560, 1020, out); Y = lerp(y - 124, y - 330, out); }
    if (up > 0) { const q = clamp(up * 1.6), r = clamp((up - 0.6) / 0.4); X = lerp(1020, 631, r); Y = lerp(lerp(y - 330, floorY(2) - 330, q), floorY(2) - 118, r); }
    crate(X, Y, 110, { c: RED });
    if (verdict > 0) { g.save(); g.translate(X, Y - 55); g.scale(back(verdict), back(verdict)); line([[-44, -44], [44, 44]], 34, INK); line([[44, -44], [-44, 44]], 34, INK); line([[-44, -44], [44, 44]], 20, "#fff"); line([[44, -44], [-44, 44]], 20, "#fff"); g.restore(); }
  }
}
const back = (p) => { const c = 1.9; p = clamp(p) - 1; return 1 + (c + 1) * p * p * p + c * p * p; };
const bubble = (x, y, w, h, c, right) => { rr(g, x, y, w, h, 26); fill(c); ink(7); g.beginPath(); const X = right ? x + w - 90 : x + 60; g.moveTo(X, y + h - 5); g.lineTo(X + 10, y + h + 48); g.lineTo(X + 54, y + h - 5); g.closePath(); fill(c); g.beginPath(); g.moveTo(X, y + h); g.lineTo(X + 10, y + h + 48); g.lineTo(X + 54, y + h); ink(7); };
const returnPipe = (t, glow) => { const a = floorY(3) - 330, b = floorY(2) - 330; pipe([[1006, a], [1062, a], [1062, b], [1006, b]], 40, glow ? RED : SLAB); };
function shredder(t) { // floor 5: code with no test
  room(4, TEAL, t > 29.0);
  const Y = floorY(4), p = seg(t, 30.0, 31.95), W = 420, X = 540;
  g.save(); g.beginPath(); g.rect(200, Y - 720, 700, 720 - 300); g.clip();
  const sy = lerp(-555, -290, p); box(X - 150, Y + sy, 300, 340, "#fff", { r: 6, lw: 6 }); txt(g, "code", X, Y + sy + 120, 110, { f: BS, w: 900, a: "center", ls: 0 }); txt(g, "no test yet", X, Y + sy + 200, 62, { f: BS, w: 900, a: "center", c: RED, ls: 0 }); g.restore();
  for (let i = 0; i < 11; i++) { const L = 210 * seg(p, 0.05, 1) + Math.sin(t * 20 + i * 2) * 6; if (p > 0.05) { g.save(); g.beginPath(); g.rect(200, Y - 170, 700, 170); g.clip(); box(X - 150 + i * 27.5, Y - 176, 20, Math.min(165, L), "#fff", { lw: 4 }); g.restore(); } }
  const sh = p > 0 && p < 1 ? Math.sin(t * 70) * 3 : 0;
  box(X - W / 2 + sh, Y - 330, W, 160, INK, { r: 14 }); box(X - 170 + sh, Y - 318, 340, 20, RED, { r: 6, lw: 0 }); txt(g, "DELETED", X + sh, Y - 212, 96, { f: BS, w: 900, a: "center", c: p > 0.9 ? RED : "#59608a", ls: 0.02 });
  line([[X - W / 2 + 14, Y - 170], [X - W / 2 + 14, Y - 6]], 16, INK); line([[X + W / 2 - 14, Y - 170], [X + W / 2 - 14, Y - 6]], 16, INK);
  worker(880, Y, 1.9, { c: SUN, cap: RED, flip: 1, r: [62, -150 + (p > 0 && p < 1 ? Math.sin(t * 12) * 8 : 0)], l: [-48, -80] });
  plaque("TEST FIRST", 110, fy(4) + 26, 100, { n: "!" , nc: RED });
}
function sceneC(t) {
  g.fillStyle = PAPER; g.fillRect(0, 0, 1080, 1920);
  // camera: floor by floor, then the great pull-back
  const top = 345; // where a floor's top sits on screen
  const cam = t < 18.7 ? lerp(3, 0, eio(seg(t, 16.45, 18.6))) : track(t, [[18.7, 0], [21.2, 0], [21.75, 1], [23.6, 1], [24.1, 2], [25.75, 2], [26.2, 3], [28.15, 3], [28.65, 2], [29.0, 2], [29.55, 4]]);
  const wide = S(t, 32.3, 33.1), z0 = lerp(1.045, 1, S(t, 16.3, 18.5)), near = S(t, 34.4, 35.0), z = lerp(lerp(z0, 0.232, wide), 0.58, near);
  const ty = lerp(lerp(top - fy(cam) * z0, 392, wide), 400 - (fy(2) - 14) * 0.58, near), tx = lerp(lerp(540 - 540 * z0, 670, wide), 540 - 540 * 0.58, near);
  const again = t > 34.4 ? 26.7 + (t - 34.95) * 0.8 : t; // the failed job, a second time
  g.save(); if (near > 0) { g.beginPath(); g.rect(0, lerp(0, 396, clamp(near * 4)), 1080, lerp(1920, 940, clamp(near * 4))); g.clip(); }
  g.translate(tx, ty); g.scale(z, z);
  g.save(); if (wide > 0 || t > 28.9) { g.fillStyle = GROUND; } tower(again); if (t > 28.4) shredder(t); returnPipe(t, again > 28.1); g.restore();
  g.restore();
  if (wide <= 0) { g.fillStyle = PAPER; g.fillRect(0, 1345, 1080, 575); g.fillRect(0, 0, 1080, 300); g.fillStyle = INK; g.fillRect(0, 1339, 1080, 9); g.fillRect(0, 297, 1080, 9); if (t < 32.5) plaque("superpowers", 70, 176, 86, { c: INK, tc: SUN }); }
  // D: one worker with a sheet on the left, the whole line on the right
  if (wide > 0) {
    const a = eo(seg(t, 32.6, 33.0)), go = 760 * near;
    worker(lerp(-260, 290, a) - go, 1325, 3.6, { c: TEAL, cap: SUN, l: [-38, -96], r: [40, -96], hold: () => { box(-48, -144, 96, 110, "#fff", { lw: 5, r: 4 }); g.font = "46px 'Noto Color Emoji'"; g.textAlign = "center"; g.fillText("🖥️", 0, -74); } });
    plaque("WHO", 290 - go, 232, 118, { a: "center", p: seg(t, 33.35, 33.7), c: SUN });
    plaque("WHAT NEXT", 540, 214, 128, { a: "center", p: seg(t, 34.85, 35.2), c: TEAL, tc: "#fff" });
  }
}

// ---------- E. your own line: a storyboard you can press ----------
const CARD = [[70, 330], [405, 330], [740, 330], [70, 775], [405, 775], [740, 775]], CW = 270, CH = 350;
function art(k, x, y, w, h, v = 0, q = 1) { // tiny scenes, all built from one sun and one hill
  g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
  const sky = [["#bfe0ea", SUN, TEAL], ["#f7d9a0", RED, "#2f6f78"], [GROUND, WALL, "#454283"], ["#bfe0ea", SUN, TEAL], [v ? "#f7d9a0" : "#aeb7bd", v ? RED : "#8d979e", v ? TEAL : "#737e86"], ["#f3c3b4", SUN, GROUND]][k];
  g.fillStyle = sky[0]; g.fillRect(x, y, w, h);
  const s = [[.5, .42, .2], [.3, .62, .3], [.7, .32, .14], [.5, .3, .12], v ? [.5, .52, .34] : [.82, .2, .08], [.5, .75, .4]][k];
  g.beginPath(); g.arc(x + s[0] * w, y + s[1] * h, s[2] * w * q, 0, 7); fill(sky[1]); ink(5);
  g.beginPath(); g.moveTo(x - 10, y + h + 10); g.lineTo(x - 10, y + h * .72); g.quadraticCurveTo(x + w * [.3, .7, .5, .2, v ? .5 : .2, .5][k], y + h * [.45, .5, .62, .55, v ? .62 : .8, .8][k], x + w + 10, y + h * [.8, .66, .7, .6, .74, .9][k]); g.lineTo(x + w + 10, y + h + 10); fill(sky[2]); ink(5);
  g.restore();
}
function sceneE(t) {
  g.fillStyle = PAPER; g.fillRect(0, 0, 1080, 1920);
  const own = seg(t, 40.28, 40.5);
  if (t < 40.45) { // prompts walk onto an empty belt
    g.save(); g.translate(0, -1500 * S(t, 40.12, 40.45));
    plaque("YOUR LINE", 540, 330, 190, { a: "center", c: SUN, p: seg(t, 37.7, 38.15), chain: 1 });
    belt(-40, 1090, 1160, t); [180, 540, 900].forEach((x) => { box(x - 20, 1127, 40, 150, SLAB); }); g.fillStyle = INK; g.fillRect(0, 1277, 1080, 9);
    for (let i = 0; i < 4; i++) { const x = -140 + ((t - 37.2) * 250 + i * 330) % 1400; box(x, 860, 190, 226, "#fff", { r: 6, sh: 8 }); g.font = "92px 'Noto Color Emoji'"; g.letterSpacing = "0px"; g.textAlign = "center"; g.fillStyle = INK; g.fillText(["🖥️", "🔍", "🎨", "🧪"][i], x + 95, 980); g.fillStyle = GREY; g.fillRect(x + 30, 1016, 130, 12); g.fillRect(x + 30, 1042, 92, 12); }
    g.restore();
  }
  if (own <= 0) return;
  const press = S(t, 47.0, 47.12) - S(t, 47.2, 47.4), run = seg(t, 47.25, 48.6), only = S(t, 47.9, 48.2);
  // the real editor first, then the drawn board takes over to explain it
  const drop = eo(seg(t, 40.3, 40.75)), away = S(t, 41.95, 42.25);
  if (away < 1) {
    const k = S(t, 40.75, 41.35), sw = lerp(1000, 600, k), sx = lerp(0, 0, k), sy = lerp(100, 255, k), X = 60, Y = 340 - 1300 * (1 - drop) - 1700 * away, W = 960, H = 960;
    line([[X + 60, Y - 1500], [X + 60, Y]], 6, INK); line([[X + W - 60, Y - 1500], [X + W - 60, Y]], 6, INK);
    box(X, Y, W, H, INK, { r: 14, sh: 14, lw: 10 }); g.save(); rr(g, X + 5, Y + 5, W - 10, H - 10, 10); g.clip(); g.imageSmoothingQuality = "high"; g.drawImage(IMG.editor, sx, sy, sw, sw, X, Y, W, H); g.restore(); rr(g, X, Y, W, H, 14); ink(10);
  }
  plaque("STORYBOARD", 70, 200, 88, { c: INK, tc: SUN, p: own });
  // links grow from the first asset to the ones made from it
  const lk = [[0, 1], [1, 2], [0, 3], [3, 4]];
  lk.forEach(([a, b], i) => { const p = S(t, 43.55 + i * 0.32, 43.95 + i * 0.32); if (p <= 0) return; const A = CARD[a], B = CARD[b], h = A[1] === B[1]; const s = h ? [A[0] + CW, A[1] + 150] : [A[0] + 135, A[1] + CH], e = h ? [B[0], B[1] + 150] : [B[0] + 135, B[1]]; pipe([s, [lerp(s[0], e[0], p), lerp(s[1], e[1], p)]], 26, RED); });
  CARD.forEach(([x, y], i) => {
    const p = seg(t, 41.95 + i * 0.05, 42.35 + i * 0.05); if (p <= 0) return;
    const grown = i === 0 ? seg(t, 42.5, 42.8) : i < 5 ? seg(t, 43.95 + (i - 1) * 0.32, 44.35 + (i - 1) * 0.32) : seg(t, 45.0, 45.3), dy = -1100 * (1 - eo(p)), hot = i === 4;
    const flip = hot && run > 0 && run < 1 ? Math.cos(run * Math.PI * 4) : 1;
    g.save(); g.translate(x + CW / 2, y + dy + CH / 2); g.scale(Math.max(0.03, Math.abs(flip)), 1); g.globalAlpha = hot ? 1 : 1 - only * 0.0;
    if (p < 1) line([[0, -1500], [0, -CH / 2]], 6, INK);
    box(-CW / 2, -CH / 2, CW, CH, WALL, { r: 10, sh: hot ? 14 : 9, lw: hot && t > 45.9 ? 11 : 7 });
    if (grown > 0) { g.fillStyle = "#cfd9dc"; g.fillRect(-CW / 2 + 18, -CH / 2 + 18, CW - 36, 236); g.save(); g.beginPath(); g.rect(-CW / 2 + 18, -CH / 2 + 18, (CW - 36) * grown, 236); g.clip(); art(i, -CW / 2 + 18, -CH / 2 + 18, CW - 36, 236, hot && run > 0.5 ? 1 : 0); g.restore(); g.beginPath(); g.rect(-CW / 2 + 18, -CH / 2 + 18, CW - 36, 236); ink(5); }
    else { g.beginPath(); g.rect(-CW / 2 + 18, -CH / 2 + 18, CW - 36, 236); g.fillStyle = "#cfd9dc"; g.fill(); ink(5); }
    rise(g, `Shot ${i + 1}`, -CW / 2 + 20, CH / 2 - 28, 66, seg(t, 42.3 + i * 0.05, 42.47 + i * 0.05), { f: BS, w: 900, ls: 0 });
    if (hot && run >= 1) { g.beginPath(); g.arc(CW / 2 - 48, CH / 2 - 50, 30, 0, 7); fill(TEAL); ink(5); line([[CW / 2 - 62, CH / 2 - 50], [CW / 2 - 52, CH / 2 - 38], [CW / 2 - 34, CH / 2 - 62]], 9, "#fff"); }
    if (!hot && only > 0) { g.fillStyle = `rgba(223,233,230,${0.62 * only})`; rr(g, -CW / 2 - 6, -CH / 2 - 6, CW + 12, CH + 12, 10); g.fill(); }
    g.restore();
  });
  const cm = seg(t, 46.15, 46.45);
  const gone = S(t, 48.7, 48.9);
  if (cm > 0 && gone < 1) { g.save(); g.translate(540, 830); g.scale(back(cm) * (1 - gone), back(cm) * (1 - gone)); bubble(-160, -200, 630, 150, SUN); txt(g, "Too grey. Bigger sun.", 155, -100, 68, { f: BS, w: 900, a: "center", ls: 0 }); g.restore(); }
  const bt = seg(t, 46.5, 46.8);
  if (bt > 0) { const y = 1160 + press * 14; g.save(); g.translate(540, y + 60); g.scale(back(bt), back(bt)); box(-250, -62 , 500, 128, RED, { r: 20, sh: 14 - press * 12, lw: 8 }); txt(g, "RECREATE", 0, 38, 106, { f: BS, w: 900, a: "center", c: "#fff", ls: 0.01 }); g.restore(); }
}

// ---------- F. comment PROMPT ----------
function sceneF(t) {
  g.fillStyle = PAPER; g.fillRect(0, 0, 1080, 1920);
  const k = seg(t, 50.45, 50.75), out = eo(seg(t, 51.3, 52.0));
  g.save(); g.translate(540, 480); g.scale(lerp(0.92, 1, back(k)), lerp(0.92, 1, back(k))); 
  line([[-380, -900], [-380, -120]], 8, INK); line([[380, -900], [380, -120]], 8, INK);
  box(-470, -140, 940, 330, k > 0.2 ? RED : WALL, { r: 18, sh: 16, lw: 10 }); txt(g, "Comment", 0, -52, 84, { f: BS, w: 800, a: "center", c: k > 0.2 ? "#fff" : INK, ls: 0 }); txt(g, "PROMPT", 0, 158, 250, { f: BS, w: 900, a: "center", c: k > 0.2 ? "#fff" : INK, ls: 0.01 }); g.restore();
  // the machine prints it and a worker hands it over
  const Y = 1290; g.fillStyle = INK; g.fillRect(0, Y, 1080, 9);
  g.save(); g.beginPath(); g.rect(0, 690, 1080, 1120 - 690); g.clip(); sheetPaper(150, lerp(1125, 740, out), 420, 400, 5, Math.floor(seg(t, 52, 53) * 5)); g.restore();
  box(90, 1100, 540, 186, SLAB, { r: 14, sh: 12, lw: 8 }); box(130, 1090, 460, 28, INK, { r: 8, lw: 0 }); txt(g, "storyboard.md", 360, 1218, 88, { f: BS, w: 900, a: "center", c: "#fff", ls: 0 });
  const pull = S(t, 51.1, 51.3) - S(t, 51.8, 52.2);
  line([[668, 1130], [lerp(720, 700, pull), lerp(1000, 1080, pull)]], 14, INK); g.beginPath(); g.arc(lerp(720, 700, pull), lerp(1000, 1080, pull), 22, 0, 7); fill(RED); ink(6);
  worker(860, Y, 2.0, { c: TEAL, cap: SUN, flip: 1, r: [lerp(70, 80, pull), lerp(-145, -105, pull)], l: [-50, -82], bob: Math.sin(t * 6) * 2 });
  txt(g, "Not affiliated with these projects. AI voice.", 70, 1545, 34, { w: 600, c: "#4b5560" });
}

function caps(t) {
  const c = CAPS.find((c) => t >= c.t0 && t < c.t1); if (!c || t < c.words[0][1] - 0.02) return;
  const z = 60, o = { w: 750 }, ws = c.words.map(([w]) => width(g, w + " ", z, o)), all = ws.reduce((a, b) => a + b, 0);
  const n = Math.ceil(all / 860), aim = n > 1 ? all / n + 40 : 1e9; let row = 0, x = 0, bw = 0; const pos = [];
  c.words.forEach(([w, at], i) => { if (x + ws[i] > aim && row < n - 1) { row++; x = 0; } pos.push([x, row]); x += ws[i]; bw = Math.max(bw, x); });
  // work ticket
  const Y = 1372, H = row ? 172 : 100; box(56, Y, bw + 34, H, "#fff", { r: 8, sh: 7, lw: 5 });
  c.words.forEach(([w, at], i) => rise(g, w, 76 + pos[i][0], Y + 70 + pos[i][1] * 72, z, seg(t, at, at + 0.12), { ...o, c: INK }));
}
const SCENES = [[0, sceneA], [8.3, sceneB], [16.4, sceneC], [37.45, sceneE], [49.95, sceneF]];
// Film time to scene time. The scenes keep the clock of the first cut; the opening now does eight seconds of it in four and a half.
const warp = (u) => { const K = [[0, 0.75], [2.0, 2.5], [2.78, 4.2], [2.78, 6.0], [4.15, 7.75], [51, 54.6]]; for (let i = 1; i < K.length; i++) if (u < K[i][0]) return lerp(K[i - 1][1], K[i][1], seg(u, K[i - 1][0], K[i][0])); return 54.6; };
function render(u) {
  setG(document.getElementById("c").getContext("2d")); u = clamp(u, 0, DUR - 1e-4); const t = warp(u);
  let k = 0; SCENES.forEach(([a], i) => { if (t >= a - (i ? 0.18 : 0)) k = i; });
  const [a] = SCENES[k], p = k ? S(t, a - 0.18, a + 0.17) : 1;
  const paint = (i, tt) => { g.save(); g.globalAlpha = 1; SCENES[i][1](tt); g.restore(); };
  if (p < 1 && k > 1) { // a floor slab wipes the frame
    paint(k - 1, t); const y = 1920 * (1 - p); g.save(); g.beginPath(); g.rect(0, y, 1080, 1920); g.clip(); paint(k, t); g.restore();
    g.fillStyle = SLAB; g.fillRect(0, y - 60, 1080, 60); g.fillStyle = INK; g.fillRect(0, y - 60, 1080, 7); g.fillRect(0, y - 4, 1080, 7);
  } else if (p < 1) { paint(0, t); const s = p; g.save(); g.beginPath(); g.rect(540 - 540 * s, 900 - 900 * s, 1080 * s, 900 * s + 1020 * s); g.clip(); paint(1, t); g.restore(); }
  else paint(k, t);
  caps(u);
}
window.render = render; window.DUR = DUR;
