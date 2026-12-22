// "Fourminute": 12 second launch film for a made-up pour-over timer.
// Rule from the prompt: one circle carries the whole story and never leaves the screen.
const AD = (() => {
  const BG = "#1c0d08", HOT = "#ff4a1c", MILK = "#ffe9d6", MID = "#4a2114";
  const DUR = 12;
  // The circle: where it is, how big, how far it is stretched into a drop.
  const cx = (t) => track(t, [[0, 540], [9.2, 540], [10, 372]]);
  const cy = (t) => {
    if (t < 1.5) return 1240 - 26 * Math.sin((t / 1.5) * Math.PI);
    if (t < 2.2) return lerp(1240, 520, S(t, 1.5, 2.2));
    if (t < 2.6) return 520 + 10 * seg(t, 2.2, 2.6);
    if (t < 3) return lerp(530, 1020, Math.pow(seg(t, 2.6, 3), 2));
    return track(t, [[3, 1020], [9.2, 1020], [10, 838]]);
  };
  const r = (t) => {
    if (t < 3) return track(t, [[0, 470], [1.5, 470], [2.2, 46], [3, 46]]);
    return track(t, [[3, 46], [3.5, 350], [7, 350], [7.5, 296], [9.2, 296], [10, 72]]);
  };
  const ticks = (g, t) => {
    const p = S(t, 3.25, 4), out = S(t, 6.9, 7.4);
    if (p <= 0 || out >= 1) return;
    const left = 1 - seg(t, 4, 7);
    for (let i = 0; i < 60; i++) {
      const a = -Math.PI / 2 + (i / 60) * Math.PI * 2, on = i / 60 < left;
      const big = i % 15 === 0, q = clamp(p * 1.8 - (i / 60) * 0.8);
      const r0 = 400, r1 = r0 + (big ? 62 : 36) * q * (1 - out);
      g.strokeStyle = on ? MILK : MID; g.lineWidth = big ? 12 : 7; g.lineCap = "butt";
      g.beginPath(); g.moveTo(540 + Math.cos(a) * r0, 1020 + Math.sin(a) * r0);
      g.lineTo(540 + Math.cos(a) * r1, 1020 + Math.sin(a) * r1); g.stroke();
    }
  };
  const cup = (g, t) => {
    const p = S(t, 7, 7.6), out = S(t, 9.2, 9.9);
    if (p <= 0 || out >= 1) return;
    const R = lerp(296, 408, p) * (1 - out);
    g.save(); g.translate(540, lerp(1020, 838, out)); g.rotate(lerp(-0.9, -0.45, S(t, 7, 8)));
    g.strokeStyle = MILK; g.lineWidth = 70 * (1 - out); // handle
    if (R > 60) { rr(g, R * 0.78, -R * 0.27, R * 0.5 * p, R * 0.54, R * 0.24); g.stroke(); }
    g.restore();
    disc(g, 540, lerp(1020, 838, out), R, MILK);
  };
  const swirl = (g, t) => {
    const p = seg(t, 7.4, 8.8), out = seg(t, 8.9, 9.3);
    if (p <= 0 || out >= 1) return;
    g.save(); g.beginPath(); g.arc(cx(t), cy(t), r(t), 0, 7); g.clip();
    g.strokeStyle = MILK; g.lineCap = "round";
    for (let k = 0; k < 2; k++) {
      g.beginPath();
      const n = Math.floor(150 * eo(p));
      for (let i = Math.floor(n * eio(out)); i <= n; i++) {
        const u = i / 150, a = u * 8.5 + k * Math.PI + (t - 7.4) * 1.9, q = 18 + u * 244;
        const x = cx(t) + Math.cos(a) * q, y = cy(t) + Math.sin(a) * q;
        g.lineTo(x, y);
      }
      g.lineWidth = 28; g.stroke();
    }
    g.restore();
  };
  const spout = (g, t) => {
    const p = S(t, 1.55, 2.15), out = S(t, 2.75, 3.25);
    if (p <= 0 || out >= 1) return;
    g.save(); g.translate(0, -900 * (1 - p) - 900 * out);
    g.fillStyle = MILK; g.beginPath();
    g.moveTo(1080, 60); g.lineTo(1080, 330); g.bezierCurveTo(900, 330, 800, 250, 690, 330);
    g.lineTo(585, 452); g.lineTo(495, 452); g.lineTo(498, 420);
    g.bezierCurveTo(600, 250, 760, 60, 1080, 60); g.fill();
    g.restore();
  };
  const rings = (g, t) => {
    const p = seg(t, 3, 4);
    if (p <= 0 || p >= 1) return;
    for (let i = 0; i < 3; i++) {
      const q = clamp(p * 1.5 - i * 0.18);
      if (q <= 0 || q >= 1) continue;
      g.strokeStyle = HOT; g.lineWidth = 22 * (1 - q);
      g.beginPath(); g.arc(540, 1020, 60 + eo(q) * (560 + i * 130), 0, 7); g.stroke();
    }
  };
  const draw = (g, t) => {
    t = clamp(t, 0, DUR);
    g.fillStyle = BG; g.fillRect(0, 0, 1080, 1920);
    cup(g, t); rings(g, t); ticks(g, t);
    // the circle
    const x = cx(t), y = cy(t), R = r(t);
    const v = t > 2.6 && t < 3 ? seg(t, 2.6, 3) : 0, sq = t >= 3 && t < 3.4 ? Math.sin(seg(t, 3, 3.4) * Math.PI) * 0.16 : 0;
    g.save(); g.translate(x, y); g.scale(1 - v * 0.28 + sq, 1 + v * 0.65 - sq);
    disc(g, 0, 0, R, HOT);
    if (t > 1.9 && t < 3.02) { // drop tip
      const k = S(t, 1.9, 2.25);
      g.beginPath(); g.moveTo(-R * 0.93, -R * 0.36); g.quadraticCurveTo(-R * 0.35, -R * 1.1, 0, -R * (1 + 1.25 * k)); g.quadraticCurveTo(R * 0.35, -R * 1.1, R * 0.93, -R * 0.36); g.fill();
    }
    g.restore();
    if (t < 1.75) { // clock hands inside the opening sun
      const o = S(t, 1.35, 1.7), a = -Math.PI / 2 + (t / 1.5) * Math.PI * 2;
      g.strokeStyle = BG; g.lineCap = "round"; g.lineWidth = 30 * (1 - o);
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 330 * (1 - o), y + Math.sin(a) * 330 * (1 - o)); g.stroke();
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a / 4 - 0.4) * 205 * (1 - o), y + Math.sin(a / 4 - 0.4) * 205 * (1 - o)); g.stroke();
    }
    swirl(g, t); spout(g, t);
    if (api.quiet) return;
    // words
    const o1 = S(t, 1.35, 1.7);
    rise(g, "Good coffee", 90, 400, 146, 1, { c: MILK }, o1);
    rise(g, "takes four minutes.", 90, 540, 104, 1, { c: MILK, w: 600 }, o1);
    rise(g, "One drop.", 90, 1420, 190, seg(t, 1.95, 2.3), { c: MILK, w: 800 }, S(t, 2.75, 3));
    if (t > 3.6 && t < 7.3) {
      const s = Math.round(240 * (1 - seg(t, 4, 7))), pin = S(t, 3.6, 4), out = S(t, 6.9, 7.2);
      rise(g, `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`, 540, 1096, 236, pin, { c: BG, a: "center", w: 800 }, out);
      const step = t < 5 ? ["Bloom.", 3.7, 4.8] : t < 6 ? ["Pour.", 5, 5.8] : ["Wait.", 6, 6.9];
      rise(g, step[0], 90, 430, 190, seg(t, step[1], step[1] + 0.35), { c: MILK }, seg(t, step[2], step[2] + 0.2));
    }
    rise(g, "Now drink it.", 90, 430, 150, seg(t, 7.35, 7.8), { c: MILK }, seg(t, 9.1, 9.35));
    if (t > 9.5) {
      const w = { c: MILK, w: 800 }, z = 256, fw = width(g, "F", z, w), p = seg(t, 9.8, 10.2);
      const L = 372 - 72 - 10 - fw; // the circle is the "o"
      rise(g, "F", L, 906, z, p, w);
      rise(g, "ur", 372 + 72 + 14, 906, z, p, w);
      rise(g, "minute", L, 1128, z, seg(t, 9.95, 10.4), w);
      rise(g, "The timer for one good cup.", L + 4, 1244, 62, seg(t, 10.4, 10.85), { c: HOT, w: 600 });
    }
  };
  const api = { draw, DUR, BG, HOT, MILK, quiet: 0 };
  return api;
})();
