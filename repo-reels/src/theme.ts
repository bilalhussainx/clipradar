import { useVideoConfig } from "remotion";

export const C = {
  bg: "#0b0f17",
  panel: "#0d1117",
  panelEdge: "#30363d",
  text: "#f0f6fc",
  dim: "#8b949e",
  accent: "#ffd23f", // Big Ideas yellow
  accent2: "#58a6ff",
  good: "#3fb950",
  bad: "#f85149",
};
export const SANS = "InterReel, Inter, system-ui, sans-serif";
export const MONO = "JetBrainsReel, 'JetBrains Mono', ui-monospace, monospace";

// Where our content may go. Vertical numbers keep clear of the TikTok / Reels / Shorts UI
// (top 220, bottom 420, right rail 140 px on 1080x1920) and leave a captions band above the bottom zone.
export const useLayout = () => {
  const { width, height, fps } = useVideoConfig();
  const vertical = height > width;
  return vertical
    ? { vertical, width, height, fps, left: 70, right: width - 150, top: 250, bottom: 1150, capTop: 1190, capBottom: 1470, scale: 1 }
    : { vertical, width, height, fps, left: 110, right: width - 110, top: 90, bottom: 860, capTop: 880, capBottom: 1030, scale: 0.8 };
};

export const formatCount = (n: number) =>
  n >= 1_000_000 ? `${(n / 1_000_000).toFixed(1).replace(/\.0$/, "")}M` : n >= 1000 ? `${(n / 1000).toFixed(1).replace(/\.0$/, "")}k` : String(Math.round(n));
