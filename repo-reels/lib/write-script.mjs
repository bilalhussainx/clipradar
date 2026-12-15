// Step 2: Claude Opus 5.5 writes the storyboard (both cuts + platform copy) as strict JSON.
import Anthropic from "@anthropic-ai/sdk";
import { betaZodOutputFormat } from "@anthropic-ai/sdk/helpers/beta/zod";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Storyboard } from "./schema.mjs";
import { treeRows } from "./fetch-repo.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));

// Swap in your own prompt with --prompt path/to/prompt.md; the default lives in lib/prompts/system.md
export function loadSystemPrompt(customPath) {
  return fs.readFileSync(customPath || path.join(HERE, "prompts", "system.md"), "utf8");
}

function repoBrief(data) {
  const m = data.meta;
  return [
    `# Repo: ${m.owner}/${m.name}`,
    `URL: ${m.url}`,
    `Description: ${m.description || "(none)"}`,
    `Stars: ${m.stars ?? "unknown"} | Forks: ${m.forks ?? "unknown"} | Licence: ${m.license ?? "see LICENSE file"} | Files: ${m.file_count}`,
    `Languages: ${m.languages.map((l) => `${l.name} ${l.pct}%`).join(", ")}`,
    m.topics?.length ? `Topics: ${m.topics.join(", ")}` : "",
    "",
    "## Tree (top levels)",
    data.tree.join("\n"),
    "",
    "## All file paths (for file_tree and code scenes)",
    [...data.files].sort((a, b) => a.split("/").length - b.split("/").length).slice(0, 600).sort().join("\n"),
    "",
    data.licenseText ? `## LICENCE (start)\n${data.licenseText}\n` : "",
    "## README",
    data.readme,
    "",
    "## File excerpts (line numbers on the left; code scenes must use these files and ranges)",
    ...data.excerpts.map((e) => `### ${e.path} (${e.total_lines} lines)\n${e.excerpt}`),
  ].filter((l) => l !== "").join("\n");
}

export async function writeStoryboard(data, { promptPath, extraDirection = "" } = {}) {
  const client = new Anthropic();
  const response = await client.beta.messages.parse({
    model: "claude-opus-5-5",
    max_tokens: 32000,
    betas: ["server-side-fallback-2026-07-01"],
    fallbacks: "default",
    thinking: { type: "adaptive" },
    output_config: { effort: "high", format: betaZodOutputFormat(Storyboard) },
    system: [{ type: "text", text: loadSystemPrompt(promptPath), cache_control: { type: "ephemeral" } }],
    messages: [{
      role: "user",
      content: `${repoBrief(data)}\n\nWrite the storyboard for this repo.${extraDirection ? `\n\nExtra direction: ${extraDirection}` : ""}`,
    }],
  });
  if (response.stop_reason === "refusal") throw new Error("Claude declined to write this storyboard.");
  if (response.stop_reason === "max_tokens") throw new Error("Storyboard was cut off (max_tokens).");
  if (!response.parsed_output) throw new Error("Storyboard did not match the schema.");
  return { storyboard: response.parsed_output, usage: response.usage };
}

// Check every scene against the clone; drop or repair what isn't real.
export function validateStoryboard(sb, data, readLinesFn, cut) {
  const files = new Set(data.files);
  const maxLines = cut === "short" ? 14 : 16;
  const problems = [];
  const scenes = [];
  for (const [i, s] of sb.scenes.entries()) {
    if (s.type === "code") {
      if (!s.code_path || !files.has(s.code_path)) { problems.push(`scene ${i + 1}: code file not in repo (${s.code_path})`); continue; }
      const start = Math.max(1, s.code_start_line || 1);
      const end = Math.min(s.code_end_line || start + maxLines - 1, start + maxLines - 1);
      const lines = readLinesFn(s.code_path, start, end);
      if (!lines || !lines.join("").trim()) { problems.push(`scene ${i + 1}: empty code range`); continue; }
      scenes.push({ ...s, code_start_line: start, code_end_line: start + lines.length - 1, code_lines: lines });
      continue;
    }
    if (s.type === "file_tree") {
      const hl = (s.tree_highlight || []).filter((p) => files.has(p) || data.files.some((f) => f.startsWith(p.replace(/\/?$/, "/"))));
      scenes.push({ ...s, tree_highlight: hl, tree_rows: treeRows(data.files, hl, cut === "short" ? 6 : 8) });
      continue;
    }
    scenes.push(s);
  }
  if (!scenes.some((s) => s.type === "verdict")) problems.push("no verdict scene: our commentary layer is missing");
  return { scenes, problems };
}
