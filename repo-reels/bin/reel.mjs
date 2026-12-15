#!/usr/bin/env node
// repo-reels: GitHub repo in, finished videos out.
//
//   node bin/reel.mjs https://github.com/owner/name [options]
//
// Options
//   --cuts short,long          which videos to make (default both)
//   --voice auto|deepgram|piper|none   (auto: Deepgram if DEEPGRAM_API_KEY, else Piper if PIPER_MODEL, else silent)
//   --voice-model aura-2-thalia-en     Deepgram Aura-2 voice
//   --prompt file.md           use your own system prompt for the script writer (default lib/prompts/system.md)
//   --direction "text"         extra direction for this one video ("focus on the CLI", "compare with X")
//   --storyboard file.json     skip Claude and use a storyboard you already have
//   --meta stars=79600,forks=7000,license=Custom   fill in facts when the GitHub API can't be reached
//   --out dir                  where finished files go (default out/<owner>__<name>)
//   --no-render                stop after writing props (inspect in `npx remotion studio`)
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { fetchRepo, readLines } from "../lib/fetch-repo.mjs";
import { writeStoryboard, validateStoryboard } from "../lib/write-script.mjs";
import { voiceScene, pickProvider } from "../lib/voice.mjs";
import { highlight } from "../lib/highlight.mjs";
import { buildSidecar } from "../lib/sidecar.mjs";
import { Storyboard } from "../lib/schema.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const FPS = 30;

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--no-render") args.noRender = true;
    else if (a.startsWith("--")) args[a.slice(2)] = argv[++i];
    else args._.push(a);
  }
  return args;
}

const log = (...m) => console.log(`[repo-reels]`, ...m);

function chapters(scenes) {
  const out = [];
  let t = 0;
  for (const [i, s] of scenes.entries()) {
    const label = s.type === "verdict" ? "Our take" : s.type === "cta" ? null : s.onscreen;
    if (label && (out.length === 0 || t - out[out.length - 1].t >= 10)) out.push({ t: i === 0 ? 0 : t, label: i === 0 ? `Intro: ${label}` : label });
    t += Math.ceil(Math.max(1.5, s.durationSec + (i === 0 ? 0.1 : 0.3)) * FPS) / FPS;
  }
  const fmt = (x) => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, "0")}`;
  return out.length >= 3 ? out.map((c) => `${fmt(c.t)} ${c.label}`).join("\n") : "";
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args._[0]) {
    console.log(fs.readFileSync(fileURLToPath(import.meta.url), "utf8").split("\n").slice(1, 18).map((l) => l.replace(/^\/\/ ?/, "")).join("\n"));
    process.exit(1);
  }
  const overrides = Object.fromEntries((args.meta || "").split(",").filter(Boolean).map((kv) => kv.split("=")));
  const cuts = (args.cuts || "short,long").split(",");
  const provider = pickProvider(args.voice || "auto");
  const voiceModel = args["voice-model"] || "aura-2-thalia-en";

  log("1/5 fetching repo");
  const { data, dir, src } = await fetchRepo(args._[0], { workDir: path.join(ROOT, "work"), overrides });
  log(`   ${data.meta.owner}/${data.meta.name}: ${data.files.length} files, stars ${data.meta.stars ?? "unknown"} (${data.meta.metaSource})`);

  log("2/5 storyboard");
  let sb;
  const sbFile = path.join(dir, "storyboard.json");
  if (args.storyboard) sb = Storyboard.parse(JSON.parse(fs.readFileSync(args.storyboard, "utf8")));
  else {
    const { storyboard, usage } = await writeStoryboard(data, { promptPath: args.prompt, extraDirection: args.direction });
    sb = storyboard;
    log(`   Opus 5.5 tokens in ${usage.input_tokens} (+cache ${usage.cache_read_input_tokens ?? 0}), out ${usage.output_tokens}`);
  }
  fs.writeFileSync(sbFile, JSON.stringify(sb, null, 2));

  const outDir = path.resolve(args.out || path.join(ROOT, "out", data.meta.slug));
  fs.mkdirSync(outDir, { recursive: true });
  const runRel = `runs/${data.meta.slug}`;
  const runDir = path.join(ROOT, "public", runRel);
  fs.mkdirSync(runDir, { recursive: true });
  let avatar = null;
  if (data.hasAvatar) {
    fs.copyFileSync(path.join(dir, "avatar.png"), path.join(runDir, "avatar.png"));
    avatar = `${runRel}/avatar.png`;
  }

  for (const cut of cuts) {
    log(`3/5 ${cut}: checking scenes against the repo, voicing with ${provider}`);
    const { scenes, problems } = validateStoryboard(sb[cut], data, (f, a, b) => readLines(src, f, a, b), cut);
    problems.forEach((p) => log(`   ! ${p}`));
    const built = [];
    for (const [i, s] of scenes.entries()) {
      const wav = path.join(runDir, `${cut}-${String(i + 1).padStart(2, "0")}.wav`);
      const v = await voiceScene(s.voice, wav, { provider, voiceModel });
      built.push({
        ...s,
        code_lines: undefined,
        code_tokens: s.type === "code" ? await highlight(s.code_lines, s.code_path) : null,
        durationSec: v.seconds,
        audio: v.audio ? `${runRel}/${path.basename(v.audio)}` : null,
        words: v.words,
      });
    }
    const props = { meta: data.meta, tree: data.tree, avatar, cut, brand: "Big Ideas Clips", scenes: built };
    const propsFile = path.join(dir, `props-${cut}.json`);
    fs.writeFileSync(propsFile, JSON.stringify(props));
    const seconds = built.reduce((a, s, i) => a + Math.ceil(Math.max(1.5, s.durationSec + (i === 0 ? 0.1 : 0.3)) * FPS) / FPS, 0);

    const sidecar = buildSidecar(sb, data.meta, cut, seconds);
    if (cut === "long" && sidecar.youtube) {
      const ch = chapters(built);
      if (ch) sidecar.youtube.description = sidecar.youtube.description.replace(/\n\n#/, `\n\n${ch}\n\n#`);
    }
    sidecar.script = built.map((s) => `[${s.type}] ${s.voice}`).join("\n");
    fs.writeFileSync(path.join(outDir, `${data.meta.slug}-${cut}.json`), JSON.stringify(sidecar, null, 2));

    if (args.noRender) { log(`   props: ${propsFile}`); continue; }
    log(`4/5 ${cut}: rendering ${seconds.toFixed(1)} s`);
    const mp4 = path.join(outDir, `${data.meta.slug}-${cut}.mp4`);
    const extra = [];
    if (process.env.REMOTION_BROWSER) extra.push(`--browser-executable=${process.env.REMOTION_BROWSER}`);
    if (process.env.REMOTION_GL) extra.push(`--gl=${process.env.REMOTION_GL}`);
    if (process.env.REMOTION_CONCURRENCY) extra.push(`--concurrency=${process.env.REMOTION_CONCURRENCY}`);
    execFileSync(process.platform === "win32" ? "npx.cmd" : "npx",
      ["remotion", "render", "src/index.ts", cut === "short" ? "RepoShort" : "RepoLong", mp4, `--props=${propsFile}`, "--log=error", ...extra],
      { cwd: ROOT, stdio: "inherit", shell: process.platform === "win32" });
    // Platforms normalise to about -14 LUFS; match it so the voice isn't turned down or pumped.
    try {
      const tmp = mp4.replace(/\.mp4$/, ".tmp.mp4");
      execFileSync("ffmpeg", ["-v", "error", "-y", "-i", mp4, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", tmp]);
      fs.renameSync(tmp, mp4);
    } catch {
      log("   (ffmpeg not found: skipped loudness normalisation)");
    }
    log(`5/5 ${cut}: ${mp4}`);
  }
  log(`done. Files in ${outDir}. Nothing was posted.`);
}

main().catch((e) => {
  console.error(`[repo-reels] failed: ${e.message}`);
  process.exit(1);
});
