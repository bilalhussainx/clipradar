// Syntax colours for code scenes, computed once in Node so the video renderer just paints tokens.
import { codeToTokens, bundledLanguages } from "shiki";

const EXT = { ts: "ts", tsx: "tsx", js: "js", mjs: "js", cjs: "js", jsx: "jsx", py: "python", rs: "rust", go: "go", java: "java", kt: "kotlin", swift: "swift", rb: "ruby", php: "php", cs: "csharp", cpp: "cpp", cc: "cpp", c: "c", h: "c", vue: "vue", svelte: "svelte", css: "css", scss: "scss", html: "html", sh: "bash", bash: "bash", json: "json", yml: "yaml", yaml: "yaml", toml: "toml", md: "markdown", mdx: "mdx", sql: "sql", lua: "lua", dart: "dart", zig: "zig", ex: "elixir", dockerfile: "docker" };

export async function highlight(lines, file) {
  const base = file.split("/").pop().toLowerCase();
  let lang = base === "dockerfile" ? "docker" : EXT[base.split(".").pop()] || "text";
  if (lang !== "text" && !(lang in bundledLanguages)) lang = "text";
  const { tokens } = await codeToTokens(lines.join("\n"), { lang, theme: "github-dark-default" });
  return tokens.map((line) => line.map((t) => ({ t: t.content, c: t.color || "#e6edf3" })));
}
