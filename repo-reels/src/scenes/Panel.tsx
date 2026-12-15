import React from "react";
import { C, MONO } from "../theme";

// Editor/terminal window chrome.
export const Panel: React.FC<{ title: string; width: number; children: React.ReactNode; fontSize: number }> = ({ title, width, children, fontSize }) => (
  <div style={{ width, background: C.panel, border: `2px solid ${C.panelEdge}`, borderRadius: 22, overflow: "hidden",
    boxShadow: "0 30px 80px rgba(0,0,0,0.55)" }}>
    <div style={{ display: "flex", alignItems: "center", gap: 12, padding: "16px 22px", background: "#161b22", borderBottom: `2px solid ${C.panelEdge}` }}>
      {["#ff5f57", "#febc2e", "#28c840"].map((c) => <div key={c} style={{ width: 18, height: 18, borderRadius: 9, background: c }} />)}
      <div style={{ marginLeft: 14, fontFamily: MONO, fontSize: fontSize * 0.85, color: C.dim, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{title}</div>
    </div>
    <div style={{ padding: "18px 0" }}>{children}</div>
  </div>
);

export const Kicker: React.FC<{ text: string; size: number; color?: string }> = ({ text, size, color = C.accent }) => (
  <div style={{ fontFamily: "InterReel, Inter, sans-serif", fontWeight: 800, fontSize: size, letterSpacing: 3, color, textTransform: "uppercase" }}>{text}</div>
);
