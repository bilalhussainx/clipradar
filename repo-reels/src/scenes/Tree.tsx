import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, MONO, useLayout } from "../theme";
import { ReelProps, ReelScene } from "../types";
import { Panel, Kicker } from "./Panel";

// The repo's real top-level layout; highlighted paths (and their parents) glow.
export const TreeScene: React.FC<{ scene: ReelScene; props: ReelProps }> = ({ scene, props }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useLayout();
  const hl = (scene.tree_highlight ?? []).map((p) => p.replace(/\/$/, ""));
  const isHot = (line: string) => {
    const p = line.replace(/\/$/, "");
    return hl.some((h) => h === p || h.startsWith(p + "/"));
  };
  // rows come from the pipeline (top level + highlighted paths and their parents); older props fall back to the tree
  const maxRows = L.vertical ? 16 : 13;
  const source = scene.tree_rows ?? props.tree.filter((l) => !l.includes("…") && (l.split("/").filter(Boolean).length === 1 || isHot(l)));
  const cold = source.filter((l) => !isHot(l));
  const keepCold = new Set(cold.slice(0, Math.max(0, maxRows - (source.length - cold.length))));
  const rows = source.filter((l) => isHot(l) || keepCold.has(l));
  const width = L.vertical ? L.right - L.left : 1100;
  const fontSize = Math.min(L.vertical ? 38 : 32, (L.bottom - L.top - 190) / (Math.max(1, rows.length) * 1.5));
  return (
    <div style={{ position: "absolute", left: L.vertical ? L.left : (L.width - width) / 2, width, top: L.top, height: L.bottom - L.top,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: 28 }}>
      {scene.onscreen ? <Kicker text={scene.onscreen} size={L.vertical ? 40 : 34} /> : null}
      <Panel title={`${props.meta.name}/`} width={width} fontSize={fontSize}>
        {rows.map((line, i) => {
          const s = spring({ frame: frame + 10 - i * 2, fps, config: { damping: 16 } });
          const depth = line.replace(/\/$/, "").split("/").length - 1;
          const name = line.replace(/\/$/, "").split("/").pop() + (line.endsWith("/") ? "/" : "");
          const hot = isHot(line);
          return (
            <div key={line} style={{ fontFamily: MONO, fontSize, lineHeight: 1.5, padding: "0 28px", paddingLeft: 28 + depth * fontSize * 1.4,
              opacity: s * (hot || !hl.length ? 1 : 0.55), transform: `translateX(${(1 - s) * -40}px)`,
              color: hot ? C.accent : line.endsWith("/") ? C.accent2 : C.text, fontWeight: hot ? 700 : 500 }}>
              {line.endsWith("/") ? "▸ " : "  "}{name}{hot ? "  ◀" : ""}
            </div>
          );
        })}
      </Panel>
    </div>
  );
};
