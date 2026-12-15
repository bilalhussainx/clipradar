import React from "react";
import { CalculateMetadataFunction, Composition, continueRender, delayRender, staticFile } from "remotion";
import { Reel, sceneFrames } from "./Reel";
import { ReelProps } from "./types";
import sample from "./sample-props.json";

const FPS = 30;

// Fonts ship in public/fonts (Inter and JetBrains Mono, both SIL OFL).
const fontHandle = delayRender("fonts");
Promise.all(
  [
    ["InterReel", "Inter-Medium.otf", "500"],
    ["InterReel", "Inter-SemiBold.otf", "600"],
    ["InterReel", "Inter-Bold.otf", "800"],
    ["JetBrainsReel", "JetBrainsMono-Medium.ttf", "500"],
    ["JetBrainsReel", "JetBrainsMono-Bold.ttf", "700"],
  ].map(async ([family, file, weight]) => {
    const f = new FontFace(family, `url(${staticFile(`fonts/${file}`)})`, { weight });
    await f.load();
    (document.fonts as unknown as { add: (f: FontFace) => void }).add(f);
  }),
).then(() => continueRender(fontHandle), () => continueRender(fontHandle));

const calc: CalculateMetadataFunction<ReelProps> = ({ props }) => ({
  durationInFrames: Math.max(1, props.scenes.reduce((a, s, i) => a + sceneFrames(s, i, FPS), 0)),
});

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="RepoShort" component={Reel} width={1080} height={1920} fps={FPS} durationInFrames={300}
      defaultProps={sample as unknown as ReelProps} calculateMetadata={calc} />
    <Composition id="RepoLong" component={Reel} width={1920} height={1080} fps={FPS} durationInFrames={300}
      defaultProps={{ ...(sample as unknown as ReelProps), cut: "long" }} calculateMetadata={calc} />
  </>
);
