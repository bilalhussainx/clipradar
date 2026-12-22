// "Four tools, two jobs": 49.5 s vertical film on a Swiss-style grid. One signal colour, one disc.
const PAGE = "#e9ecef", INK = "#0b0b0b", HOT = "#ff4a1c", G1 = "#d5dadf", G2 = "#8a929a", PAPER = "#ffffff";
const DUR = 49.5, L = 70, R = 1010;
const IMG = {};
const adC = document.createElement("canvas"); adC.width = 1080; adC.height = 1920; const adG = adC.getContext("2d");
const adAt = (g, t, x, y, w, crop) => { // draw the ad's frame t into a box
  AD.draw(adG, t); const s = w / 1080;
  if (crop) g.drawImage(adC, crop[0], crop[1], crop[2], crop[3], x, y, w, (w * crop[3]) / crop[2]);
  else g.drawImage(adC, x, y, w, 1920 * s);
};
const strike = (g, x, y, w, size, p) => { if (p <= 0) return; g.fillStyle = HOT; g.fillRect(x - 14, y - size * 0.4, (w + 28) * snap(p), size * 0.13); };
const page = (g) => { g.fillStyle = PAGE; g.fillRect(0, 0, 1080, 1920); };
const grid = (g, a = 1) => { g.fillStyle = G1; g.globalAlpha = a; for (let i = 0; i <= 4; i++) g.fillRect(L + i * 235 - 1, 0, 2, 1920); g.globalAlpha = 1; };
const head = (g, t, t0, n, word, name, out) => {
  const o = S(t, out - 0.25, out);
  rise(g, n, L - 6, 452, 270, seg(t, t0 - 0.3, t0 + 0.1), { c: HOT, w: 900 }, o);
  rise(g, word, 270, 452, 190, seg(t, t0 - 0.2, t0 + 0.2), { w: 800 }, o);
  rise(g, name, 276, 296, 58, seg(t, t0 - 0.1, t0 + 0.3), { w: 700, c: INK }, o);
};

// ---------- 1. the hook: what this ad was not made with ----------
const SRC = AD.draw.toString().split("\n").slice(1).map((s) => s.replace(/^ {4}/, "")).filter((s) => s.trim());
const PROMPT = ["Make a 12-second vertical launch film", "as one HyperFrames composition.", "", "THE RULE", "One circle carries the whole story and", "never leaves the screen. If a new", "picture is needed, the circle turns", "into it."];
function s1(g, t) {
  const p = S(t, 3.35, 3.95); // the ad steps back and shows its source
  page(g);
  if (p > 0) {
    g.save(); g.beginPath(); g.rect(0, 760, 1080, 1160); g.clip();
    for (let i = 0; i < 46; i++) {
      const ln = SRC[(i + Math.floor((t - 3.3) * 9)) % SRC.length], y = 800 + i * 42 - (((t - 3.3) * 9) % 1) * 42;
      txt(g, ln.slice(0, 74), L, y, 30, { f: "JetBrainsMono", w: 500, c: /^\s*\/\//.test(ln) ? HOT : "#3b4248" });
    }
    g.restore();
  }
  const adT = t < 3.3 ? t * 0.42 : 1.386 + (t - 3.3) * 2.2;
  const x = lerp(0, 500, p), y = lerp(0, 700, p), w = lerp(1080, 510, p);
  if (p > 0) { g.fillStyle = INK; g.fillRect(x - 10 * p, y - 10 * p, w + 20 * p, (w * 16) / 9 + 20 * p); }
  AD.quiet = t < 4.6 ? 1 : 0; adAt(g, adT, x, y, w); AD.quiet = 0;
  const c = p > 0.5 ? INK : AD.MILK;
  if (p > 0 && p <= 0.5) { /* words change colour while the page arrives */ }
  txt(g, "What made this ad?", L, 330, 72, { c, w: 750 });
  const it = [["A camera?", 0.45, 0.8], ["An editor?", 1.15, 1.5], ["An AI video model?", 2.2, 2.9]];
  it.forEach(([s, a, b], i) => {
    const Y = 440 + i * 108, o = S(t, 3.3, 3.6);
    if (o >= 1) return;
    g.save(); g.globalAlpha = 1; const done = seg(t, a, b);
    rise(g, s, L, Y, 98, 1, { c: AD.MILK, w: 850 }, o);
    if (o < 0.5) strike(g, L, Y, width(g, s, 98, { w: 850 }), 98, done);
    g.restore();
  });
  rise(g, "A web page.", L, 490, 156, seg(t, 3.75, 4.1), { w: 850 });
  // the prompt that wrote it
  const q = S(t, 4.7, 5.15);
  if (q > 0) {
    const Y = lerp(1960, 1020, q);
    g.fillStyle = HOT; g.fillRect(0, Y, 1080, 960);
    txt(g, "One prompt.", L, Y + 160, 146, { w: 850 });
    PROMPT.forEach((s, i) => txt(g, s, L, Y + 250 + i * 54, 41, { f: "JetBrainsMono", w: 600 }));
  }
}

// ---------- 2. four names that keep swapping places ----------
const CELL = [[70, 330], [545, 330], [70, 805], [545, 805]];
const TOOLS = ["Impeccable", "21st.dev", "HyperFrames", "Remotion"], ROLE = ["taste", "parts", "camera", "camera"];
const RING = [0, 1, 3, 2], PERM = [3, 2, 1, 0].map((n) => [0, 1, 2, 3].map((k) => RING[(RING.indexOf(k) + n) % 4])), PT = [6, 7, 7.75, 8.5];
function s2(g, t) {
  page(g); grid(g);
  for (let k = 0; k < 4; k++) {
    let a = CELL[PERM[0][k]], b = a, p = 1;
    for (let j = 1; j < 4; j++) if (t > PT[j] - 0.35) { a = CELL[PERM[j - 1][k]]; b = CELL[PERM[j][k]]; p = S(t, PT[j] - 0.35, PT[j]); }
    const x = lerp(a[0], b[0], p), y = lerp(a[1], b[1], p), set = seg(t, 8.45, 8.75);
    g.fillStyle = PAPER; g.fillRect(x, y, 455, 455); g.fillStyle = INK; g.fillRect(x, y, 455, 9);
    txt(g, TOOLS[k], x + 24, y + 88, 62, { w: 800 });
    if (set > 0) { rise(g, ROLE[k], x + 22, y + 412, 104, set, { w: 850, c: INK }); disc(g, x + 390, y + 190, 44 * snap(set), HOT); }
    else txt(g, "?", x + 22, y + 415, 230, { w: 850, c: G1 });
  }
}

// ---------- 3. Impeccable, on a real page ----------
const FLAGS = [[735, 100, "eyebrow chip"], [860, 262, "gradient text"], [60, 318, "low contrast"], [745, 366, "purple glow"], [290, 866, "icon tiles"], [78, 1000, "side stripe"]];
function s3(g, t) {
  page(g); grid(g); head(g, t, 9.7, "1", "Taste", "Impeccable", 16.5);
  const x = L, y = 520, w = 940, h = 822, fix = S(t, 15.15, 15.55), inn = S(t, 9.6, 10.2);
  if (inn <= 0) return;
  g.save(); g.beginPath(); g.rect(x, y, w * inn, h); g.clip();
  g.drawImage(IMG.before, x, y, w, h);
  const sc = seg(t, 11.4, 13.9);
  FLAGS.forEach(([fx, fy, s], i) => {
    const on = seg(sc * h, fy * 0.734 + 20, fy * 0.734 + 60); if (on <= 0) return;
    const tw = width(g, s, 44, { w: 750 }) + 36, X = x + fx * 0.734;
    g.fillStyle = HOT; g.fillRect(X, y + fy * 0.734, tw * snap(on), 64);
    if (on >= 1) txt(g, s, X + 18, y + fy * 0.734 + 47, 44, { w: 750 });
  });
  if (sc > 0 && sc < 1) { g.fillStyle = HOT; g.fillRect(x, y + sc * h - 5, w, 10); }
  if (fix > 0) { g.beginPath(); g.rect(x, y, w * fix, h); g.clip(); g.drawImage(IMG.after, x, y, w, h); }
  g.restore();
  if (fix > 0 && fix < 1) { g.fillStyle = HOT; g.fillRect(x + w * fix - 5, y - 16, 10, h + 32); }
  // counter, bottom right of the panel
  if (t > 11.4) {
    const n = t < 15.15 ? Math.min(23, Math.round(sc * 23)) : Math.round(23 * (1 - fix)), big = S(t, 13.9, 14.15);
    const bw = lerp(210, 330, big), bh = lerp(150, 230, big);
    g.fillStyle = INK; g.fillRect(x + w - bw, y + h - bh, bw, bh);
    txt(g, String(n), x + w - bw / 2, y + h - bh * 0.2, bh * 0.92, { w: 850, c: n ? HOT : PAPER, a: "center" });
  }
}

// ---------- 4. 21st.dev: a wall of parts ----------
const part = (g, k, x, y, w, h, c = INK) => { // little interface pieces, drawn from shapes
  const b = (X, Y, W, H, col = c, r = 8) => { g.fillStyle = col; rr(g, x + X * w, y + Y * h, W * w, H * h, r); g.fill(); };
  g.fillStyle = PAPER; g.fillRect(x, y, w, h);
  if (k === 0) { b(.12, .34, .76, .32, c, 40); b(.3, .47, .4, .06, PAPER); }
  if (k === 1) { b(.14, .32, .72, .36, G1, 60); disc(g, x + w * .67, y + h * .5, h * .14, c); }
  if (k === 2) { b(.12, .16, .2, .68, G1); b(.4, .16, .2, .68, c); b(.68, .16, .2, .68, G1); b(.44, .24, .12, .05, PAPER); b(.44, .7, .12, .06, PAPER); }
  if (k === 3) { b(.12, .47, .76, .06, G1); b(.12, .47, .44, .06); disc(g, x + w * .56, y + h * .5, h * .08, c); }
  if (k === 4) { disc(g, x + w * .27, y + h * .36, h * .13, G1); b(.46, .28, .4, .07); b(.46, .42, .28, .05, G1); b(.12, .64, .74, .05, G1); b(.12, .75, .5, .05, G1); }
  if (k === 5) for (let i = 0; i < 5; i++) b(.14 + i * .155, .78 - [.3, .5, .38, .62, .48][i], .1, [.3, .5, .38, .62, .48][i], i === 3 ? c : G1, 3);
  if (k === 6) { b(.12, .2, .76, .16, c); b(.12, .42, .76, .16, G1); b(.12, .64, .76, .16, G1); }
  if (k === 7) { g.strokeStyle = c; g.lineWidth = 6; rr(g, x + w * .12, y + h * .36, w * .76, h * .28, 6); g.stroke(); b(.18, .47, .3, .06, G1); }
};
function s4(g, t) {
  page(g); head(g, t, 16.7, "2", "Parts", "21st.dev", 25);
  const x0 = L, y0 = 520, W = 940, H = 780, inn = S(t, 16.5, 17.1), filt = S(t, 21.0, 21.6), pick = S(t, 23.2, 23.7);
  g.save(); g.beginPath(); g.rect(x0, y0, W, H * inn); g.clip(); g.fillStyle = G1; g.fillRect(x0, y0, W, H);
  const n = 5, cw = (W - 16 * (n - 1)) / n, sy = (t - 16.5) * 150 - filt * 0;
  for (let i = 0; i < 90; i++) {
    const c = i % n, r = Math.floor(i / n), k = Math.floor(rnd(i) * 8), y = y0 + r * (cw + 16) - sy;
    if (y > y0 + H || y < y0 - cw) continue;
    g.save(); const keep = k === 2; g.globalAlpha = keep ? 1 : 1 - filt * 0.82;
    part(g, k, x0 + c * (cw + 16), y, cw, cw); g.restore();
  }
  if (pick > 0) { // one part comes forward with its price
    g.fillStyle = PAGE; g.globalAlpha = 0.88 * pick; g.fillRect(x0, y0, W, H); g.globalAlpha = 1;
    const s = lerp(cw, 470, pick); part(g, 2, x0 + 40, y0 + 230, s, s); g.strokeStyle = INK; g.lineWidth = 9; g.strokeRect(x0 + 40, y0 + 230, s, s);
  }
  g.restore();
  // search bar
  const b = S(t, 18.9, 19.3);
  if (b > 0) {
    g.fillStyle = INK; g.fillRect(x0, y0, W * b, 150);
    const q = "pricing table", k = Math.floor(seg(t, 19.7, 21) * q.length);
    if (b > 0.99) { txt(g, q.slice(0, k), x0 + 40, y0 + 98, 76, { w: 700, c: PAPER }); if (t % 0.5 < 0.28 || k < q.length) g.fillRect(x0 + 48 + width(g, q.slice(0, k), 76, { w: 700 }), y0 + 38, 7, 76); }
  }
  const tag = (s, v, Y, p, hot) => { if (p <= 0) return; const X = x0 + 550; g.save(); g.beginPath(); g.rect(X, Y, 390 * snap(p), 190); g.clip(); g.fillStyle = hot ? HOT : INK; g.fillRect(X, Y, 390, 190); txt(g, s, X + 26, Y + 62, 44, { w: 600, c: hot ? INK : PAPER }); txt(g, v, X + 22, Y + 160, 108, { w: 850, c: hot ? INK : PAPER }); g.restore(); };
  if (t > 22.2) { tag("search", "free", y0 + 260, seg(t, 22.7, 23), 0); tag("the code", "paid", y0 + 480, seg(t, 24.1, 24.4), 1); }
}

// ---------- 5. HyperFrames: a camera that films web pages ----------
const strip = (g, t, y, w, shift) => {
  const h = (w * 16) / 9, n = 14; g.fillStyle = INK; g.fillRect(0, y - 46, 1080, h + 92);
  for (let i = 0; i < 26; i++) { g.fillStyle = PAGE; const X = ((i * 60 - shift) % 1560 + 1560) % 1560 - 60; g.fillRect(X, y - 33, 32, 20); g.fillRect(X, y + h + 14, 32, 20); }
};
function s5(g, t) {
  page(g); grid(g); head(g, t, 25.2, "3", "Camera", "HyperFrames", 32.4);
  const o = S(t, 28.2, 28.6);
  if (o < 1) { // open source stamp
    const p = seg(t, 26.9, 27.3);
    rise(g, "by HeyGen", L, 720, 150, p, { w: 850 }, o); rise(g, "free to use,", L, 880, 150, seg(t, 27.3, 27.65), { w: 850 }, o); rise(g, "Apache 2.0", L, 1040, 150, seg(t, 27.5, 27.9), { w: 850, c: HOT }, o);
    if (t < 27) { const q = S(t, 24.9, 25.5) * (1 - S(t, 26.6, 26.9)); disc(g, 540, 900, 300 * q, INK); disc(g, 540, 900, 215 * q, PAGE); disc(g, 540, 900, 130 * q, HOT); }
  }
  const p = S(t, 28.4, 28.9);
  if (p > 0) {
    // the page on top, being asked for one moment at a time
    const fr = Math.floor((t - 28.4) * 7), at = 3.7 + fr * 0.1; const w = 250, h = 444, y = 800;
    const code = ["<canvas>", "  one circle", "  one clock", "</canvas>"];
    code.forEach((s, i) => rise(g, s, L, 560 + i * 54, 42, p, { f: "JetBrainsMono", w: 700 }));
    rise(g, `t = ${at.toFixed(1)} s`, 560, 640, 92, p, { w: 850, c: HOT });
    const sh = fr * (w + 22) + 0;
    strip(g, t, y, w, sh);
    for (let i = -1; i < 5; i++) { const f = fr - 2 + i; const X = 70 + i * (w + 22); if (i > 2) { g.fillStyle = "#262b30"; g.fillRect(X, y, w, h); continue; } adAt(g, clamp(3.7 + f * 0.1, 0, 12), X, y, w); if (i === 2) { g.strokeStyle = HOT; g.lineWidth = 14; g.strokeRect(X, y, w, h); } }
  }
}
// The film films itself: this frame, inside this frame.
function s5b(g, t) {
  page(g); grid(g);
  const z = 1 + S(t, 33.2, 34.45) * 0;
  rise(g, "This one", L, 400, 170, seg(t, 32.45, 32.8), { w: 850 }); rise(g, "too.", L, 550, 170, seg(t, 32.6, 32.95), { w: 850, c: HOT });
  const p = S(t, 32.5, 33), w = lerp(0, 590, p), h = w * 1.2; if (w < 2) return;
  const X = 245, Y = 616;
  g.fillStyle = INK; g.fillRect(X - 14, Y - 14, w + 28, h + 28);
}
function droste(g, t) { // copy the finished frame into its own screen, again and again
  const p = S(t, 32.5, 33), w = lerp(0, 590, p), h = w * 1.2; if (w < 2) return;
  for (let i = 0; i < 7; i++) g.drawImage(g.canvas, 0, 230, 1080, 1296, 245, 616, w, h);
}

// ---------- 6. Remotion: one template, many videos ----------
const NAMES = ["Maya", "Omar", "Ines", "Kofi", "Lena", "Arjun", "Noor", "Theo", "Yuki"];
function tile(g, t, i, x, y, w) {
  const s = w / 300, h = 300 * s, hot = i === 4;
  g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
  g.fillStyle = AD.BG; g.fillRect(x, y, w, h);
  disc(g, x + 150 * s, y + 205 * s, 130 * s, HOT);
  const a = -Math.PI / 2 + (t * 0.9 + i * 0.7) * Math.PI; g.strokeStyle = AD.BG; g.lineWidth = 11 * s; g.lineCap = "round";
  g.beginPath(); g.moveTo(x + 150 * s, y + 205 * s); g.lineTo(x + (150 + Math.cos(a) * 88) * s, y + (205 + Math.sin(a) * 88) * s); g.stroke();
  txt(g, NAMES[i] + ",", x + 18 * s, y + 60 * s, 54 * s, { w: 850, c: AD.MILK });
  g.restore();
}
function s6(g, t) {
  page(g); grid(g); head(g, t, 34.7, "4", "Camera", "Remotion", 40.5);
  const p = S(t, 37.9, 38.5), one = S(t, 34.7, 35.3);
  const X = L, Y = 520, W = 940, cw = (W - 32) / 3;
  if (p <= 0) {
    const w = 620 * one; tile(g, t, 4, X, Y + 10, Math.max(w, 1));
    rise(g, "React", 712, Y + 80, 104, seg(t, 36.2, 36.6), { w: 850 });
    ['<Ad name="Lena" />'].forEach((s) => rise(g, s, X, Y + 730, 72, seg(t, 35.4, 35.8), { f: "JetBrainsMono", w: 700, c: INK }));
  } else {
    for (let i = 0; i < 9; i++) {
      const tx = X + (i % 3) * (cw + 16), ty = Y + Math.floor(i / 3) * (cw - 36), d = Math.hypot((i % 3) - 1, Math.floor(i / 3) - 1), q = i === 4 ? p : S(t, 38.2 + d * 0.12, 38.55 + d * 0.12);
      g.save(); g.beginPath(); g.rect(X, Y, W, 3 * (cw - 36) - 16); g.clip();
      if (i === 4) { g.beginPath(); const w = lerp(620, cw, p), x = lerp(X, tx, p), y = lerp(Y + 10, ty, p); g.rect(x, y, w, w - 52 * p); g.clip(); tile(g, t, i, x, y, w); }
      else if (q > 0) { g.beginPath(); g.rect(tx, ty, cw * q, cw - 52); g.clip(); tile(g, t, i, tx, ty, cw); }
      g.restore();
    }
  }
}

// ---------- 7. our take ----------
function s7(g, t) {
  page(g); grid(g);
  rise(g, "Our take", L, 330, 72, seg(t, 40.4, 40.8), { w: 700, c: HOT });
  const Y = [490, 650, 830, 1050], z = 136, cut = S(t, 41.3, 41.7), shut = S(t, 41.75, 42.05);
  TOOLS.forEach((s, i) => {
    const on = seg(t, 40.4 + i * 0.09, 40.8 + i * 0.09), o = { w: 850, c: i === 0 && t > 42.4 ? HOT : INK };
    if (i !== 1) return rise(g, s, L, Y[i], z, on, o);
    if (shut >= 1) return; // knife cut: a line crosses it, then it closes on the line
    const mid = Y[1] - 48; g.save(); g.beginPath(); g.rect(0, mid - 95 * (1 - shut), 1080, 190 * (1 - shut)); g.clip(); rise(g, s, L, Y[i], z, on, o); g.restore();
    g.fillStyle = HOT; g.fillRect(L - 14, mid - 8, (width(g, s, z, o) + 28) * cut, 16);
  });
  rise(g, "+ one of these", L + 6, 648, 80, seg(t, 42.9, 43.3), { w: 650 });
  rise(g, "if you write HTML", L + 6, 898, 54, seg(t, 43.2, 43.6), { w: 650, c: "#4b535a" }); rise(g, "if you write React", L + 6, 1118, 54, seg(t, 43.4, 43.8), { w: 650, c: "#4b535a" });
  g.fillStyle = INK; g.fillRect(L, 1180, 940 * S(t, 44, 44.4), 9);
  rise(g, "Remotion is free for teams up to 3 people.", L, 1250, 43, seg(t, 44, 44.4), { w: 600, c: "#4b535a" });
}

// ---------- 8. comment PROMPT, and back to the first frame ----------
function s8(g, t) {
  page(g); grid(g);
  const press = S(t, 46.7, 46.82) - S(t, 46.82, 47), k = Math.floor(seg(t, 45.85, 46.45) * 6 + 0.001), sent = S(t, 46.85, 47.3);
  const grow = S(t, 48.65, 49.2);
  // comment box
  g.fillStyle = PAPER; g.fillRect(L, 420, 940, 330); g.fillStyle = INK; g.fillRect(L, 420, 940, 9);
  txt(g, "Add a comment", L + 34, 500, 46, { w: 600, c: G2 });
  txt(g, "PROMPT".slice(0, k), L + 28, 680, 150, { w: 900 });
  if (k < 6 || t % 0.6 < 0.33) { g.fillStyle = HOT; g.fillRect(L + 40 + width(g, "PROMPT".slice(0, k), 150, { w: 900 }), 556, 9, 136); }
  // what arrives
  if (sent > 0) {
    g.save(); g.beginPath(); g.rect(0, 770, 1080, 540); g.clip();
    const y = lerp(1330, 800, sent); g.fillStyle = INK; g.fillRect(L, y, 940, 500);
    txt(g, "one-shape-ad.md", L + 34, y + 78, 44, { f: "JetBrainsMono", w: 700, c: HOT });
    PROMPT.forEach((s, i) => txt(g, s, L + 34, y + 142 + i * 44, 34, { f: "JetBrainsMono", w: 500, c: PAPER }));
    g.restore();
  }
  rise(g, "Not affiliated with these projects. AI voice.", L, 1540, 34, seg(t, 45.6, 46), { w: 600, c: "#4b535a" });
  if (grow > 0) { g.fillStyle = AD.BG; g.beginPath(); g.arc(920, 620, 2100 * grow, 0, 7); g.fill(); }
  // the send button is the disc, and the disc is the first frame of the film
  const x = lerp(920, 540, grow), y = lerp(620, 1240, grow), r = lerp(62 - press * 14, 470, grow);
  disc(g, x, y, r, k >= 6 ? HOT : G1);
  g.save(); g.globalAlpha = 1 - S(t, 48.65, 48.85); g.strokeStyle = PAPER; g.lineWidth = 13; g.lineCap = "round"; g.lineJoin = "round"; g.beginPath(); g.moveTo(x, y + 28); g.lineTo(x, y - 28); g.moveTo(x - 24, y - 6); g.lineTo(x, y - 30); g.lineTo(x + 24, y - 6); g.stroke(); g.restore();
  // hand over to frame 0 so the loop has no seam
  if (grow > 0.99) { AD.quiet = 1; adAt(g, 0, 0, 0, 1080); AD.quiet = 0; rise(g, "What made this ad?", L, 330, 72, seg(t, 49.1, 49.4), { c: AD.MILK, w: 750 }); }
}

// ---------- captions ----------
function caps(g, t) {
  const c = CAPS.find((c) => t >= c.t0 && t < c.t1); if (!c || t > 48.6) return;
  const z = 60, o = { w: 750 }, ws = c.words.map(([w]) => width(g, w + " ", z, o)), all = ws.reduce((a, b) => a + b, 0);
  const n = Math.ceil(all / 860), aim = n > 1 ? all / n + 40 : 1e9; let row = 0, x = 0;
  c.words.forEach(([w, at], i) => {
    if (x + ws[i] > aim && row < n - 1) { row++; x = 0; }
    rise(g, w, L + x, 1400 + row * 72, z, seg(t, at, at + 0.14), { ...o, c: INK }); x += ws[i];
  });
}

const CUTS = [[0, s1], [6, s2], [9.5, s3], [16.5, s4], [25, s5], [32.45, s5b], [34.5, s6], [40.35, s7], [45.5, s8]];
function render(t) {
  const g = document.getElementById("c").getContext("2d");
  t = clamp(t, 0, DUR - 1e-4);
  let k = 0; CUTS.forEach(([a], i) => { if (t >= a - (i ? 0.2 : 0)) k = i; });
  const [a, fn] = CUTS[k], p = k ? S(t, a - 0.2, a + 0.16) : 1;
  const early = (t0, a) => t0 + (a ? 0.5 * (1 - seg(t0, a - 0.2, a + 1.1)) : 0); // scenes arrive already built
  const paint = (i, tt) => { g.save(); CUTS[i][1](g, tt); g.restore(); if (CUTS[i][1] === s5b) { caps(g, t); droste(g, tt); } };
  if (p < 1) {
    paint(k - 1, t);
    const y = 1920 * (1 - p); g.save(); g.beginPath(); g.rect(0, y, 1080, 1920); g.clip(); paint(k, early(t, a)); g.restore();
    g.fillStyle = HOT; g.fillRect(0, y - 14, 1080, 14);
  } else paint(k, k && t < a + 1.1 ? early(t, a) : t);
  if (fn !== s5b || p < 1) caps(g, t);
}
window.render = render; window.DUR = DUR;
