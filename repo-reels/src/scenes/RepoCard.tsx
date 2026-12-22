import React from "react";
import { Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { C, SANS, formatCount, useLayout } from "../theme";
import { ReelProps, ReelScene } from "../types";
import { Kicker } from "./Panel";
import { StarCount } from "./Hook";

export const RepoCardScene: React.FC<{ scene: ReelScene; props: ReelProps }> = ({ scene, props }) => {
  const frame = useCurrentFrame();
  const L = useLayout();
  const m = props.meta;
  const fs = L.vertical ? 1 : 0.9;
  const grow = interpolate(frame, [8, 40], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const width = Math.min(L.right - L.left, 1300);
  return (
    <div style={{ position: "absolute", left: L.vertical ? L.left : (L.width - width) / 2, width, top: L.top, height: L.bottom - L.top,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: 34 }}>
      {scene.onscreen ? <Kicker text={scene.onscreen} size={44 * fs} /> : null}
      <div style={{ background: C.panel, border: `2px solid ${C.panelEdge}`, borderRadius: 26, padding: 44 * fs, display: "flex", flexDirection: "column", gap: 28 * fs,
        boxShadow: "0 30px 80px rgba(0,0,0,0.55)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
          {props.avatar ? <Img src={staticFile(props.avatar)} style={{ width: 84 * fs, height: 84 * fs, borderRadius: 18 }} /> : null}
          <div style={{ fontFamily: SANS, fontSize: 50 * fs, fontWeight: 700, color: C.accent2 }}>
            {m.owner} / <span style={{ fontWeight: 800 }}>{m.name}</span>
          </div>
        </div>
        <div style={{ fontFamily: SANS, fontSize: 42 * fs, fontWeight: 500, color: C.text, lineHeight: 1.3 }}>{m.description}</div>
        <div style={{ display: "flex", gap: 40, alignItems: "center", fontFamily: SANS, fontSize: 38 * fs, color: C.dim, fontWeight: 600 }}>
          {m.stars ? <StarCount stars={m.stars} size={44 * fs} delay={4} /> : null}
          {m.forks ? <span>⑂ {formatCount(m.forks)}</span> : null}
          {m.license ? <span>⚖ {m.license}</span> : null}
        </div>
        {m.languages.length ? (
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div style={{ display: "flex", height: 16, borderRadius: 8, overflow: "hidden", background: "#21262d", width: `${grow * 100}%` }}>
              {m.languages.map((l) => <div key={l.name} style={{ width: `${l.pct}%`, background: l.color }} />)}
            </div>
            <div style={{ display: "flex", gap: 28, flexWrap: "wrap", fontFamily: SANS, fontSize: 30 * fs, color: C.dim }}>
              {m.languages.slice(0, 3).map((l) => (
                <span key={l.name}><span style={{ color: l.color }}>●</span> {l.name} {l.pct}%</span>
              ))}
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
};
