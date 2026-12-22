import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, SANS, useLayout } from "../theme";
import { ReelScene } from "../types";
import { Kicker } from "./Panel";

export const FeaturesScene: React.FC<{ scene: ReelScene; frames: number }> = ({ scene, frames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useLayout();
  const bullets = scene.bullets ?? [];
  const step = Math.min(18, (frames * 0.6) / Math.max(1, bullets.length));
  return (
    <div style={{ position: "absolute", left: L.left, width: L.right - L.left, top: L.top, height: L.bottom - L.top,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: L.vertical ? 40 : 30 }}>
      {scene.onscreen ? <Kicker text={scene.onscreen} size={L.vertical ? 44 : 38} /> : null}
      {bullets.map((b, i) => {
        const s = spring({ frame: frame + 8 - i * step, fps, config: { damping: 13 } });
        return (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 28, opacity: s, transform: `translateX(${(1 - s) * 60}px)` }}>
            <div style={{ width: L.vertical ? 72 : 60, height: L.vertical ? 72 : 60, borderRadius: 18, background: C.accent, color: C.bg, flexShrink: 0,
              display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANS, fontWeight: 800, fontSize: L.vertical ? 44 : 36 }}>✓</div>
            <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: L.vertical ? 62 : 56, color: C.text, lineHeight: 1.15 }}>{b}</div>
          </div>
        );
      })}
    </div>
  );
};
