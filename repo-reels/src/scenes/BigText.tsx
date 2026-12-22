import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, SANS, useLayout } from "../theme";
import { ReelScene } from "../types";
import { Kicker } from "./Panel";

export const BigText: React.FC<{ text: string; size: number; delay?: number }> = ({ text, size, delay = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = text.split(/\s+/).filter(Boolean);
  return (
    <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: size, lineHeight: 1.05, color: C.text, letterSpacing: -1 }}>
      {words.map((w, i) => {
        const s = spring({ frame: frame - delay - i * 3, fps, config: { damping: 14, mass: 0.6 } });
        return (
          <span key={i} style={{ display: "inline-block", marginRight: "0.25em", opacity: 0.35 + s * 0.65, transform: `translateY(${(1 - s) * 30}px) scale(${0.9 + s * 0.1})`,
            color: i === words.length - 1 ? C.accent : C.text }}>{w}</span>
        );
      })}
    </div>
  );
};

export const BigTextScene: React.FC<{ scene: ReelScene; kicker?: string; footer?: string }> = ({ scene, kicker, footer }) => {
  const L = useLayout();
  return (
    <div style={{ position: "absolute", left: L.left, width: L.right - L.left, top: L.top, height: L.bottom - L.top,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: 36 }}>
      {kicker ? <Kicker text={kicker} size={L.vertical ? 36 : 30} /> : null}
      <BigText text={scene.onscreen || scene.voice.split(/[.!?]/)[0]} size={L.vertical ? 104 : 96} />
      {footer ? <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: L.vertical ? 40 : 34, color: C.accent2 }}>{footer}</div> : null}
    </div>
  );
};
