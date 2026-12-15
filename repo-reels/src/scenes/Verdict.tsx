import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, SANS, useLayout } from "../theme";
import { ReelScene } from "../types";
import { Kicker } from "./Panel";

// OUR TAKE: the commentary layer every Big Ideas video carries.
export const VerdictScene: React.FC<{ scene: ReelScene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useLayout();
  const score = Math.max(1, Math.min(10, scene.verdict_score ?? 7));
  const p = interpolate(frame, [4, 34], [0, score / 10], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: (t) => 1 - Math.pow(1 - t, 3) });
  const R = L.vertical ? 130 : 120;
  const circ = 2 * Math.PI * R;
  const row = (label: string, text: string | null, color: string, delay: number) => {
    const s = spring({ frame: frame - delay, fps, config: { damping: 14 } });
    return text ? (
      <div style={{ opacity: s, transform: `translateY(${(1 - s) * 30}px)`, display: "flex", flexDirection: "column", gap: 8 }}>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: L.vertical ? 32 : 28, letterSpacing: 2, color }}>{label}</div>
        <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: L.vertical ? 54 : 46, color: C.text, lineHeight: 1.15 }}>{text}</div>
      </div>
    ) : null;
  };
  const ring = (
    <svg width={R * 2 + 40} height={R * 2 + 40} style={{ flexShrink: 0 }}>
      <circle cx={R + 20} cy={R + 20} r={R} stroke="#21262d" strokeWidth={26} fill="none" />
      <circle cx={R + 20} cy={R + 20} r={R} stroke={score >= 7 ? C.good : score >= 5 ? C.accent : C.bad} strokeWidth={26} fill="none"
        strokeDasharray={circ} strokeDashoffset={circ * (1 - p)} strokeLinecap="round" transform={`rotate(-90 ${R + 20} ${R + 20})`} />
      <text x="50%" y="52%" dominantBaseline="middle" textAnchor="middle" fill={C.text} style={{ fontFamily: SANS, fontWeight: 800, fontSize: R * 0.75 }}>
        {Math.round(p * 10)}<tspan fontSize={R * 0.32} fill={C.dim}>/10</tspan>
      </text>
    </svg>
  );
  return (
    <div style={{ position: "absolute", left: L.left, width: L.right - L.left, top: L.top, height: L.bottom - L.top,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: 40 }}>
      <Kicker text={scene.onscreen ? `Our take: ${scene.onscreen}` : "Our take"} size={L.vertical ? 42 : 36} />
      <div style={{ display: "flex", flexDirection: L.vertical ? "column" : "row", alignItems: L.vertical ? "flex-start" : "center", gap: 50 }}>
        {ring}
        <div style={{ display: "flex", flexDirection: "column", gap: 34 }}>
          {row("BEST FOR", scene.verdict_for, C.good, 18)}
          {row("THE CATCH", scene.verdict_catch, C.bad, 30)}
        </div>
      </div>
    </div>
  );
};
