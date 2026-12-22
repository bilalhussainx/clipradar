import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { C, SANS, useLayout } from "./theme";
import { Word } from "./types";

// One caption track, 1-3 words at a time, current word in yellow. Breaks chunks at punctuation and pauses.
const chunk = (words: Word[]) => {
  const out: Word[][] = [];
  let cur: Word[] = [];
  words.forEach((w, i) => {
    cur.push(w);
    const next = words[i + 1];
    const pause = next ? next.start - w.end > 0.25 : true;
    if (cur.length >= 3 || /[.,!?;:]$/.test(w.w) || pause) {
      out.push(cur);
      cur = [];
    }
  });
  if (cur.length) out.push(cur);
  return out;
};

export const Captions: React.FC<{ words: Word[] }> = ({ words }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useLayout();
  const t = frame / fps;
  const groups = React.useMemo(() => chunk(words), [words]);
  const g = groups.find((grp, i) => t >= grp[0].start - 0.05 && t < (groups[i + 1]?.[0].start ?? grp[grp.length - 1].end + 0.6));
  if (!g) return null;
  return (
    <div style={{ position: "absolute", left: L.left, width: L.right - L.left, top: L.capTop, height: L.capBottom - L.capTop,
      display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center" }}>
      <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: L.vertical ? 70 : 54, lineHeight: 1.15, color: C.text,
        textShadow: "0 4px 0 #000, 0 0 18px rgba(0,0,0,0.85)", WebkitTextStroke: "2px #000", paintOrder: "stroke fill" }}>
        {g.map((w, i) => (
          <span key={i} style={{ color: t >= w.start && t < w.end + 0.08 ? C.accent : C.text, marginRight: i < g.length - 1 ? "0.28em" : 0 }}>
            {w.w.replace(/[.,;:]$/, "")}
          </span>
        ))}
      </div>
    </div>
  );
};
