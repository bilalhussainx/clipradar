import React from "react";
import { Img, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { C, MONO, SANS, formatCount, useLayout } from "../theme";
import { ReelProps, ReelScene, Tok } from "../types";
import { Panel } from "./Panel";

// Shows the real count at once: a counter running up from 0 puts a wrong number on screen.
export const StarCount: React.FC<{ stars: number; size: number; delay?: number }> = ({ stars, size }) => (
  <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: size, color: C.accent }}>★ {formatCount(stars)}</span>
);

// The repo's own code scrolling, or its file tree when no scene shows code. Real content, so the first frame already
// has a picture in it.
const LiveWindow: React.FC<{ props: ReelProps; height: number; width: number }> = ({ props, height, width }) => {
  const frame = useCurrentFrame();
  const code = props.scenes.find((s) => (s.code_tokens?.length ?? 0) > 0);
  const lines: Tok[][] = code?.code_tokens ?? props.tree.map((t) => [{ t, c: C.text }]);
  const size = 30;
  const row = size * 1.5;
  const rows = [...lines, [], ...lines, [], ...lines, []]; // enough to keep scrolling for the whole hook
  const active = Math.floor(frame / 5) % (lines.length + 1);
  return (
    <Panel title={code?.code_path?.split("/").slice(-2).join("/") ?? `${props.meta.owner}/${props.meta.name}`} width={width} fontSize={26}>
      <div style={{ height, overflow: "hidden", position: "relative" }}>
        <div style={{ transform: `translateY(${-frame * 1.6}px)` }}>
          {rows.map((line, i) => (
            <div key={i} style={{ height: row, display: "flex", alignItems: "center", whiteSpace: "pre", fontFamily: MONO, fontSize: size,
              background: i % (lines.length + 1) === active && line.length ? "rgba(255,210,63,0.2)" : "transparent" }}>
              <span style={{ width: 78, textAlign: "right", paddingRight: 24, color: "#6e7681", flexShrink: 0 }}>{(i % (lines.length + 1)) + 1}</span>
              {line.map((t, j) => <span key={j} style={{ color: t.c }}>{t.t.replace(/\t/g, "  ")}</span>)}
            </div>
          ))}
        </div>
      </div>
    </Panel>
  );
};

// Everything is on screen in frame 0. Dec 21 2026: videos whose first frame was an empty background kept 47-62% of
// TikTok viewers at one second, against 81-91% for clips that open on a picture. Motion comes from the code scrolling
// and one quick punch-in, never from content that arrives late.
export const HookScene: React.FC<{ scene: ReelScene; props: ReelProps }> = ({ scene, props }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useLayout();
  const width = L.right - L.left;
  const settle = spring({ frame, fps, config: { damping: 13, mass: 0.5 } });
  const words = scene.onscreen.split(/\s+/).filter(Boolean);
  const chars = scene.onscreen.length;
  const size = L.vertical ? (chars <= 24 ? 136 : chars <= 36 ? 112 : 92) : 100;
  return (
    <div style={{ position: "absolute", left: L.left, width, top: L.top, height: L.bottom - L.top,
      display: "flex", flexDirection: "column", gap: L.vertical ? 40 : 28 }}>
      <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: size, lineHeight: 1.02, letterSpacing: -3, color: C.text,
        transform: `scale(${1.08 - settle * 0.08})`, transformOrigin: "left top" }}>
        {words.map((w, i) => (
          <span key={i} style={{ display: "inline-block", marginRight: "0.24em",
            ...(i === words.length - 1 ? { background: C.accent, color: C.bg, padding: "0 0.14em", borderRadius: 14 } : {}) }}>{w}</span>
        ))}
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
        {props.avatar ? <Img src={staticFile(props.avatar)} style={{ width: 84, height: 84, borderRadius: 20, border: `3px solid ${C.panelEdge}` }} /> : null}
        <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
          <span style={{ fontFamily: SANS, fontWeight: 700, fontSize: L.vertical ? 42 : 36, color: C.text }}>{props.meta.owner}/{props.meta.name}</span>
          {props.meta.stars ? <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: L.vertical ? 40 : 34, color: C.accent }}>★ {formatCount(props.meta.stars)}</span> : null}
        </div>
      </div>
      <LiveWindow props={props} width={width} height={L.vertical ? 400 : 260} />
    </div>
  );
};
