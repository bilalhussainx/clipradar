import React from "react";
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { C, SANS, formatCount, useLayout } from "../theme";
import { ReelProps, ReelScene } from "../types";
import { BigText } from "./BigText";

export const StarCount: React.FC<{ stars: number; size: number; delay?: number }> = ({ stars, size, delay = 0 }) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame - delay, [0, 36], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: (t) => 1 - Math.pow(1 - t, 3) });
  return (
    <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: size, color: C.accent }}>
      ★ {formatCount(stars * p)}
    </span>
  );
};

export const HookScene: React.FC<{ scene: ReelScene; props: ReelProps }> = ({ scene, props }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useLayout();
  const pop = spring({ frame: frame - 4, fps, config: { damping: 12 } });
  return (
    <div style={{ position: "absolute", left: L.left, width: L.right - L.left, top: L.top, height: L.bottom - L.top,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: 48 }}>
      <BigText text={scene.onscreen} size={L.vertical ? 118 : 110} />
      <div style={{ display: "flex", alignItems: "center", gap: 24, opacity: pop, transform: `scale(${0.85 + pop * 0.15})`, transformOrigin: "left center" }}>
        {props.avatar ? <Img src={staticFile(props.avatar)} style={{ width: 96, height: 96, borderRadius: 22, border: `3px solid ${C.panelEdge}` }} /> : null}
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <span style={{ fontFamily: SANS, fontWeight: 700, fontSize: L.vertical ? 46 : 40, color: C.text }}>{props.meta.owner}/{props.meta.name}</span>
          {props.meta.stars ? <StarCount stars={props.meta.stars} size={L.vertical ? 44 : 38} delay={6} /> : null}
        </div>
      </div>
    </div>
  );
};
