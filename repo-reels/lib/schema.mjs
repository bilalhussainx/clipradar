// The storyboard Claude writes. Every field is required (nullable where a scene type
// doesn't use it) so it works with strict structured outputs.
import { z } from "zod";

export const SCENE_TYPES = [
  "hook",        // big claim + star counter, first 1.5-3 s
  "repo_card",   // GitHub-style card: owner/name, description, stars, language bar
  "problem",     // the pain this repo removes, 1 line on screen
  "file_tree",   // the repo's real folders, highlighted paths
  "code",        // real lines from a real file in the repo
  "terminal",    // install / run commands
  "features",    // 2-4 short bullets
  "verdict",     // OUR TAKE: score, who it's for, the catch (our commentary layer)
  "cta",         // follow / link
];

export const Scene = z.object({
  type: z.enum(SCENE_TYPES),
  voice: z.string().describe("Exactly what the narrator says in this scene. Plain spoken English, no markdown, no URLs, numbers written as people say them."),
  onscreen: z.string().describe("Big on-screen text for the scene, at most 7 words. Empty string for code/file_tree/terminal scenes."),
  code_path: z.string().nullable().describe("code scenes: repo-relative path of a file that exists in the file list"),
  code_start_line: z.number().int().nullable(),
  code_end_line: z.number().int().nullable().describe("at most 14 lines for shorts, 16 for long"),
  highlight_lines: z.array(z.number().int()).nullable().describe("code scenes: absolute line numbers to glow"),
  tree_highlight: z.array(z.string()).nullable().describe("file_tree scenes: repo-relative paths to glow"),
  commands: z.array(z.string()).nullable().describe("terminal scenes: shell commands, taken from the README"),
  bullets: z.array(z.string()).nullable().describe("features scenes: 2-4 bullets, max 5 words each"),
  verdict_score: z.number().int().nullable().describe("verdict scenes: 1-10"),
  verdict_for: z.string().nullable().describe("verdict scenes: who should use it, max 8 words"),
  verdict_catch: z.string().nullable().describe("verdict scenes: the honest downside, max 10 words"),
});

const Cut = z.object({
  scenes: z.array(Scene),
});

export const Storyboard = z.object({
  angle: z.string().describe("One sentence: the single idea this video sells"),
  short: Cut.describe("9:16 cut for TikTok, Reels and Shorts, 30-50 s of narration, 6-9 scenes"),
  long: Cut.describe("16:9 YouTube walkthrough, 2-4 min of narration, 10-18 scenes"),
  platforms: z.object({
    tiktok_caption: z.string(),
    instagram_caption: z.string(),
    hashtags: z.array(z.string()),
    youtube_short_title: z.string().describe("max 70 chars"),
    youtube_long_title: z.string().describe("max 70 chars"),
    youtube_description: z.string(),
    pinned_comment: z.string().describe("A question that invites replies"),
  }),
});
