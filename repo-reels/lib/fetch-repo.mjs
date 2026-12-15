// Step 1: gather the facts a video may use. Everything the script says must come from here.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const NOISE = /(^|\/)(node_modules|dist|build|out|coverage|vendor|\.next|\.turbo|__pycache__|\.venv)\/|\.(lock|png|jpe?g|gif|webp|svg|ico|mp4|mov|webm|mp3|wav|woff2?|ttf|otf|pdf|zip|gz|map|min\.js|snap)$|(^|\/)(package-lock\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lockb?)$/i;
const CODE_EXT = { ts: "TypeScript", tsx: "TypeScript", js: "JavaScript", mjs: "JavaScript", cjs: "JavaScript", jsx: "JavaScript", py: "Python", rs: "Rust", go: "Go", java: "Java", kt: "Kotlin", swift: "Swift", rb: "Ruby", php: "PHP", cs: "C#", cpp: "C++", cc: "C++", c: "C", h: "C", vue: "Vue", svelte: "Svelte", css: "CSS", scss: "CSS", html: "HTML", sh: "Shell", md: "Markdown", mdx: "Markdown", lua: "Lua", dart: "Dart", zig: "Zig", ex: "Elixir" };
const LANG_COLORS = { TypeScript: "#3178c6", JavaScript: "#f1e05a", Python: "#3572A5", Rust: "#dea584", Go: "#00ADD8", Java: "#b07219", Kotlin: "#A97BFF", Swift: "#F05138", Ruby: "#701516", PHP: "#4F5D95", "C#": "#178600", "C++": "#f34b7d", C: "#555555", Vue: "#41b883", Svelte: "#ff3e00", CSS: "#563d7c", HTML: "#e34c26", Shell: "#89e051", Markdown: "#083fa1", Lua: "#000080", Dart: "#00B4AB", Zig: "#ec915c", Elixir: "#6e4a7e" };

// First plain sentence of the README: skips headings, HTML, badges and images.
function readmeBlurb(readme) {
  for (const raw of readme.split("\n")) {
    const l = raw.trim();
    if (!l || /^(#|<|\[!\[|!\[|```|\||>|-{3,}|={3,})/.test(l)) continue;
    const text = l.replace(/<[^>]+>/g, "").replace(/\[([^\]]+)\]\([^)]+\)/g, "$1").replace(/[*_`]/g, "").replace(/^[-*]\s+/, "").trim();
    if (text.length > 20) return text.slice(0, 200);
  }
  return "";
}

export function parseRepoUrl(input) {
  const m = String(input).trim().match(/(?:github\.com[/:])?([\w.-]+)\/([\w.-]+?)(?:\.git)?\/?$/);
  if (!m) throw new Error(`Not a GitHub repo: ${input}`);
  return { owner: m[1], name: m[2], slug: `${m[1]}__${m[2]}`, url: `https://github.com/${m[1]}/${m[2]}` };
}

async function gh(pathname) {
  const headers = { Accept: "application/vnd.github+json", "User-Agent": "repo-reels" };
  if (process.env.GITHUB_TOKEN) headers.Authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
  try {
    const r = await fetch(`https://api.github.com${pathname}`, { headers });
    return r.ok ? await r.json() : null;
  } catch {
    return null;
  }
}

function sh(cmd, args, cwd) {
  return execFileSync(cmd, args, { cwd, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
}

function readSafe(file, max = 400_000) {
  try {
    const st = fs.statSync(file);
    if (st.size > max) return null;
    const txt = fs.readFileSync(file, "utf8");
    return txt.includes("\u0000") ? null : txt;
  } catch {
    return null;
  }
}

function pickKeyFiles(files, readme) {
  const score = new Map();
  const bump = (f, s) => score.set(f, (score.get(f) || 0) + s);
  for (const f of files) {
    const base = path.basename(f).toLowerCase();
    const depth = f.split("/").length;
    if (/^(package\.json|pyproject\.toml|cargo\.toml|go\.mod|setup\.py|requirements\.txt|dockerfile|docker-compose\.ya?ml|\.env\.example)$/.test(base)) bump(f, depth === 1 ? 50 : 5);
    if (/^(index|main|app|cli|server|lib|mod|__init__)\.(t|j)sx?$|^(main|app|cli|__main__)\.py$|^main\.(go|rs)$|^lib\.rs$/.test(base)) bump(f, 30 - depth * 3);
    if (/(^|\/)(examples?|demo|samples?|quickstart|templates?)\//i.test(f)) bump(f, 12 - depth);
    if (/(^|\/)src\//.test(f)) bump(f, 4);
    if (/\.(test|spec)\./.test(base) || /(^|\/)(tests?|__tests__|fixtures)\//.test(f)) bump(f, -25);
    if (readme && readme.includes(path.basename(f)) && base.length > 5) bump(f, 15);
    if (!CODE_EXT[base.split(".").pop()] && !/^(dockerfile|package\.json)$/i.test(base)) bump(f, -10);
    if (/\.(md|mdx)$/.test(base)) bump(f, -15);
  }
  return [...score.entries()].filter(([, s]) => s > 0).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([f]) => f);
}

function compactTree(files, maxLines = 60) {
  // top-level entries plus their first-level children, folders first
  const top = new Map();
  for (const f of files) {
    if (f.startsWith(".")) continue; // dot-folders are noise on screen
    const parts = f.split("/");
    const head = parts.length > 1 ? parts[0] + "/" : parts[0];
    if (!top.has(head)) top.set(head, new Set());
    if (parts.length > 1) top.get(head).add(parts.length > 2 ? parts[1] + "/" : parts[1]);
  }
  const heads = [...top.keys()].sort((a, b) => (b.endsWith("/") - a.endsWith("/")) || a.localeCompare(b));
  const lines = [];
  for (const h of heads) {
    lines.push(h);
    const kids = [...top.get(h)].sort((a, b) => (b.endsWith("/") - a.endsWith("/")) || a.localeCompare(b));
    for (const k of kids.slice(0, 6)) lines.push(`${h}${k}`);
    if (kids.length > 6) lines.push(`${h}… ${kids.length - 6} more`);
    if (lines.length >= maxLines) break;
  }
  return lines;
}

export async function fetchRepo(input, { workDir, overrides = {} }) {
  const repo = parseRepoUrl(input);
  const dir = path.join(workDir, repo.slug);
  const src = path.join(dir, "src");
  fs.mkdirSync(dir, { recursive: true });
  if (!fs.existsSync(path.join(src, ".git"))) {
    sh("git", ["clone", "--depth", "1", "--quiet", `${repo.url}.git`, src]);
  }
  const files = sh("git", ["-c", "core.quotepath=off", "ls-files"], src).split("\n").filter((f) => f && !NOISE.test(f));

  const readmeFile = files.find((f) => /^readme(\.md|\.mdx|\.rst|\.txt)?$/i.test(f));
  const readme = readmeFile ? (readSafe(path.join(src, readmeFile)) || "").slice(0, 20_000) : "";

  // languages: GitHub API when reachable, else bytes per extension in the clone
  let languages = await gh(`/repos/${repo.owner}/${repo.name}/languages`);
  if (!languages) {
    languages = {};
    for (const f of files) {
      const lang = CODE_EXT[f.split(".").pop().toLowerCase()];
      if (!lang || lang === "Markdown") continue;
      try { languages[lang] = (languages[lang] || 0) + fs.statSync(path.join(src, f)).size; } catch {}
    }
  }
  const total = Object.values(languages).reduce((a, b) => a + b, 0) || 1;
  const langBar = Object.entries(languages).sort((a, b) => b[1] - a[1]).slice(0, 5)
    .map(([name, bytes]) => ({ name, pct: Math.round((bytes / total) * 1000) / 10, color: LANG_COLORS[name] || "#8b949e" }));

  const api = (await gh(`/repos/${repo.owner}/${repo.name}`)) || {};
  const meta = {
    ...repo,
    description: overrides.description ?? api.description ?? readmeBlurb(readme),
    stars: overrides.stars != null ? Number(overrides.stars) : api.stargazers_count ?? null,
    forks: overrides.forks != null ? Number(overrides.forks) : api.forks_count ?? null,
    license: overrides.license ?? api.license?.spdx_id ?? null,
    topics: api.topics ?? [],
    homepage: api.homepage ?? null,
    pushed_at: api.pushed_at ?? null,
    languages: langBar,
    file_count: files.length,
    metaSource: api.id ? "github-api" : "clone-only",
  };

  const keyFiles = pickKeyFiles(files, readme);
  const excerpts = keyFiles.map((f) => {
    const txt = readSafe(path.join(src, f)) || "";
    const lines = txt.split("\n");
    return { path: f, total_lines: lines.length, excerpt: lines.slice(0, 140).map((l, i) => `${String(i + 1).padStart(4)}| ${l}`).join("\n") };
  }).filter((e) => e.excerpt.trim());

  // owner avatar for the repo card (optional)
  const avatar = path.join(dir, "avatar.png");
  if (!fs.existsSync(avatar)) {
    try {
      const r = await fetch(`https://github.com/${repo.owner}.png?size=256`);
      if (r.ok) fs.writeFileSync(avatar, Buffer.from(await r.arrayBuffer()));
    } catch {}
  }

  const licenseFile = files.find((f) => /^(licen[cs]e|copying)(\.md|\.txt)?$/i.test(f));
  const licenseText = licenseFile ? (readSafe(path.join(src, licenseFile)) || "").slice(0, 2500) : "";

  const data = { meta, licenseText, tree: compactTree(files), files, readme, excerpts, hasAvatar: fs.existsSync(avatar) };
  fs.writeFileSync(path.join(dir, "repo.json"), JSON.stringify(data, null, 2));
  return { data, dir, src };
}

// Rows for a file_tree scene: top-level folders, then the highlighted paths with every parent folder,
// in tree order. Folders end with "/".
export function treeRows(files, highlights = [], maxTop = 8) {
  const rows = new Set();
  const top = [...new Set(files.filter((f) => !f.startsWith(".")).map((f) => (f.includes("/") ? f.split("/")[0] + "/" : f)))];
  const dirs = top.filter((t) => t.endsWith("/")), plain = top.filter((t) => !t.endsWith("/"));
  [...dirs, ...plain].slice(0, maxTop).forEach((t) => rows.add(t));
  for (const h of highlights) {
    const parts = h.replace(/\/$/, "").split("/");
    const isDir = h.endsWith("/") || !files.includes(h);
    for (let i = 1; i <= parts.length; i++) rows.add(parts.slice(0, i).join("/") + (i < parts.length || isDir ? "/" : ""));
  }
  const key = (r) => r.replace(/\/$/, "").split("/").map((p, i, a) => (i < a.length - 1 || r.endsWith("/") ? "0" : "1") + p).join("/");
  return [...rows].sort((a, b) => key(a).localeCompare(key(b)));
}

export function readLines(src, file, start, end) {
  const txt = readSafe(path.join(src, file), 2_000_000);
  if (txt == null) return null;
  const lines = txt.split("\n");
  if (start < 1 || start > lines.length) return null;
  return lines.slice(start - 1, Math.min(end, lines.length));
}
