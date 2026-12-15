import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { C, MONO, useLayout } from "../theme";
import { ReelScene } from "../types";
import { Panel, Kicker } from "./Panel";

export const TerminalScene: React.FC<{ scene: ReelScene; frames: number }> = ({ scene, frames }) => {
  const frame = useCurrentFrame();
  const L = useLayout();
  const cmds = scene.commands ?? [];
  const total = cmds.reduce((a, c) => a + c.length, 0);
  const typed = interpolate(frame, [6, Math.max(12, frames * 0.6)], [0, total], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const width = L.vertical ? L.right - L.left + 60 : 1300;
  const longest = Math.max(16, ...cmds.map((c) => c.length + 2));
  const fontSize = Math.max(24, Math.min(40, ((width - 80) / longest) / 0.6));
  let left = typed;
  const cursorOn = Math.floor(frame / 15) % 2 === 0;
  return (
    <div style={{ position: "absolute", left: L.vertical ? L.left - 30 : (L.width - width) / 2, width, top: L.top, height: L.bottom - L.top,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: 28 }}>
      {scene.onscreen ? <Kicker text={scene.onscreen} size={L.vertical ? 40 : 34} /> : null}
      <Panel title="terminal" width={width} fontSize={fontSize}>
        {cmds.map((c, i) => {
          const part = c.slice(0, Math.max(0, Math.floor(left)));
          const active = left > 0 && left < c.length + 1;
          left -= c.length;
          if (!part && i > 0) return null;
          return (
            <div key={i} style={{ fontFamily: MONO, fontSize, lineHeight: 1.6, padding: "0 28px", whiteSpace: "pre-wrap", wordBreak: "break-all", color: C.text }}>
              <span style={{ color: C.good }}>$ </span>{part}
              {active && cursorOn ? <span style={{ background: C.text, color: C.text }}>_</span> : null}
            </div>
          );
        })}
      </Panel>
    </div>
  );
};
