import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { C, MONO, useLayout } from "../theme";
import { ReelScene, Tok } from "../types";
import { Panel, Kicker } from "./Panel";

// Real lines from the repo, a third already there at the cut, the rest typed in over the first half of the scene, highlighted lines glow.
export const CodeScene: React.FC<{ scene: ReelScene; frames: number }> = ({ scene, frames }) => {
  const frame = useCurrentFrame();
  const L = useLayout();
  const lines: Tok[][] = scene.code_tokens ?? [];
  const totalChars = lines.reduce((a, l) => a + l.reduce((b, t) => b + t.t.length, 0) + 1, 0);
  const shown = interpolate(frame, [0, Math.max(10, frames * 0.5)], [totalChars * 0.35, totalChars], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const glow = interpolate(frame, [frames * 0.5, frames * 0.62], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const width = L.vertical ? L.right - L.left + 60 : Math.min(1500, L.right - L.left);
  const longest = Math.max(20, ...lines.map((l) => l.reduce((b, t) => b + t.t.replace(/\t/g, "  ").length, 0)));
  // fit both ways: widest line across the panel, all lines inside the content area (kicker + window chrome ~ 190 px)
  const byWidth = ((width - 120) / longest) / 0.6;
  const byHeight = (L.bottom - L.top - 190) / (Math.max(1, lines.length) * 1.45);
  const fontSize = Math.max(16, Math.min(34, byWidth, byHeight));
  const hl = new Set(scene.highlight_lines ?? []);
  const startLine = scene.code_start_line ?? 1;
  let budget = shown;
  return (
    <div style={{ position: "absolute", left: L.vertical ? L.left - 30 : (L.width - width) / 2, width, top: L.top, height: L.bottom - L.top,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: 28 }}>
      {scene.onscreen ? <Kicker text={scene.onscreen} size={L.vertical ? 40 : 34} /> : null}
      <Panel title={scene.code_path ?? ""} width={width} fontSize={fontSize}>
        {lines.map((line, i) => {
          const n = startLine + i;
          const lineLen = line.reduce((b, t) => b + t.t.length, 0) + 1;
          const take = Math.max(0, Math.min(lineLen, budget));
          budget -= lineLen;
          let left = take;
          return (
            <div key={i} style={{ display: "flex", fontFamily: MONO, fontSize, lineHeight: 1.45, whiteSpace: "pre",
              background: hl.has(n) ? `rgba(255,210,63,${0.16 * glow})` : "transparent",
              borderLeft: `6px solid ${hl.has(n) ? `rgba(255,210,63,${glow})` : "transparent"}` }}>
              <span style={{ width: fontSize * 2.6, textAlign: "right", paddingRight: fontSize * 0.8, color: "#484f58", flexShrink: 0 }}>{n}</span>
              <span style={{ overflow: "hidden", textOverflow: "clip" }}>
                {line.map((t, j) => {
                  const txt = t.t.replace(/\t/g, "  ");
                  const part = txt.slice(0, Math.max(0, left));
                  left -= txt.length;
                  return part ? <span key={j} style={{ color: t.c }}>{part}</span> : null;
                })}
              </span>
            </div>
          );
        })}
      </Panel>
    </div>
  );
};
