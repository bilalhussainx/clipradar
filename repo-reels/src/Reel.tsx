import React from "react";
import { AbsoluteFill, Audio, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Captions } from "./Captions";
import { C, SANS, useLayout } from "./theme";
import { ReelProps, ReelScene } from "./types";
import { HookScene } from "./scenes/Hook";
import { RepoCardScene } from "./scenes/RepoCard";
import { CodeScene } from "./scenes/Code";
import { TreeScene } from "./scenes/Tree";
import { TerminalScene } from "./scenes/Terminal";
import { FeaturesScene } from "./scenes/Features";
import { VerdictScene } from "./scenes/Verdict";
import { BigTextScene } from "./scenes/BigText";

export const sceneFrames = (s: ReelScene, i: number, fps: number) =>
  Math.ceil(Math.max(1.5, s.durationSec + (i === 0 ? 0.1 : 0.3)) * fps);

const Background: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const drift = (frame * 0.6) % 80;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(1200px 900px at 80% 10%, #1b2440 0%, ${C.bg} 60%)` }}>
      <AbsoluteFill style={{
        opacity: 0.18,
        backgroundImage: "linear-gradient(#2b3445 1px, transparent 1px), linear-gradient(90deg, #2b3445 1px, transparent 1px)",
        backgroundSize: "80px 80px",
        backgroundPosition: `0 ${drift}px`,
        maskImage: `radial-gradient(${width * 0.7}px ${height * 0.6}px at 50% 40%, black, transparent)`,
      }} />
    </AbsoluteFill>
  );
};

const Brand: React.FC<{ props: ReelProps }> = ({ props }) => {
  const L = useLayout();
  return (
    <div style={{ position: "absolute", left: L.left, top: L.vertical ? L.top - 70 : 36, display: "flex", alignItems: "center", gap: 14,
      fontFamily: SANS, fontWeight: 800, fontSize: L.vertical ? 30 : 26, letterSpacing: 2, color: C.dim }}>
      {props.avatar ? <Img src={staticFile(props.avatar)} style={{ width: 44, height: 44, borderRadius: 10 }} /> : null}
      <span style={{ color: C.accent }}>REPO OF THE DAY</span>
      <span>·</span>
      <span style={{ color: C.text, letterSpacing: 0 }}>{props.meta.owner}/{props.meta.name}</span>
    </div>
  );
};

const Progress: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, width } = useVideoConfig();
  return <div style={{ position: "absolute", left: 0, top: 0, height: 8, width: (frame / durationInFrames) * width, background: C.accent }} />;
};

const SceneBody: React.FC<{ scene: ReelScene; props: ReelProps; frames: number }> = ({ scene, props, frames }) => {
  switch (scene.type) {
    case "hook": return <HookScene scene={scene} props={props} />;
    case "repo_card": return <RepoCardScene scene={scene} props={props} />;
    case "code": return <CodeScene scene={scene} frames={frames} />;
    case "file_tree": return <TreeScene scene={scene} props={props} />;
    case "terminal": return <TerminalScene scene={scene} frames={frames} />;
    case "features": return <FeaturesScene scene={scene} frames={frames} />;
    case "verdict": return <VerdictScene scene={scene} />;
    case "cta": return <BigTextScene scene={scene} kicker="FOLLOW FOR ONE REPO A DAY" footer={props.meta.url.replace("https://", "")} />;
    case "problem": return <BigTextScene scene={scene} kicker="THE PROBLEM" />;
    default: return <BigTextScene scene={scene} />;
  }
};

// Scenes cut in at once and settle over a few frames. The old 7-frame fade left an empty frame at every cut, and at 0:00.
const Enter: React.FC<{ children: React.ReactNode; first: boolean }> = ({ children, first }) => {
  const frame = useCurrentFrame();
  if (first) return <AbsoluteFill>{children}</AbsoluteFill>;
  const o = interpolate(frame, [0, 3], [0.55, 1], { extrapolateRight: "clamp" });
  const y = interpolate(frame, [0, 6], [26, 0], { extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ opacity: o, transform: `translateY(${y}px)` }}>{children}</AbsoluteFill>;
};

export const Reel: React.FC<ReelProps> = (props) => {
  const { fps } = useVideoConfig();
  let from = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: C.bg }}>
      <Background />
      {props.scenes.map((scene, i) => {
        const frames = sceneFrames(scene, i, fps);
        const start = from;
        from += frames;
        return (
          <Sequence key={i} from={start} durationInFrames={frames} name={`${i + 1}-${scene.type}`}>
            <Enter first={i === 0}><SceneBody scene={scene} props={props} frames={frames} /></Enter>
            {scene.audio ? <Audio src={staticFile(scene.audio)} /> : null}
            <Captions words={scene.words} />
          </Sequence>
        );
      })}
      <Brand props={props} />
      <Progress />
    </AbsoluteFill>
  );
};
