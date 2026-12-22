#!/usr/bin/env node
// Find candidate repos for tomorrow's videos: fast-rising repos from the GitHub search API.
//   node bin/pick-repos.mjs [--days 14] [--topic ai] [--min-stars 500] [--limit 10] [--done done.txt]
// Prints a ranked list (stars per day since creation) and writes picks.json. Skips repos listed in done.txt.
import fs from "node:fs";

const args = Object.fromEntries(process.argv.slice(2).reduce((acc, a, i, arr) => (a.startsWith("--") ? [...acc, [a.slice(2), arr[i + 1]]] : acc), []));
const days = Number(args.days || 14);
const minStars = Number(args["min-stars"] || 500);
const limit = Number(args.limit || 10);
const since = new Date(Date.now() - days * 864e5).toISOString().slice(0, 10);
const done = new Set(fs.existsSync(args.done || "done.txt") ? fs.readFileSync(args.done || "done.txt", "utf8").split(/\s+/).filter(Boolean) : []);

const q = [`created:>${since}`, `stars:>${minStars}`, args.topic ? `topic:${args.topic}` : ""].filter(Boolean).join(" ");
const headers = { Accept: "application/vnd.github+json", "User-Agent": "repo-reels" };
if (process.env.GITHUB_TOKEN) headers.Authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
const r = await fetch(`https://api.github.com/search/repositories?q=${encodeURIComponent(q)}&sort=stars&order=desc&per_page=50`, { headers });
if (!r.ok) { console.error(`GitHub search failed: ${r.status} ${await r.text()}`); process.exit(1); }
const { items } = await r.json();
const picks = items
  .filter((x) => !x.fork && !x.archived && !done.has(x.full_name) && x.description)
  .map((x) => ({ repo: x.full_name, url: x.html_url, stars: x.stargazers_count, perDay: Math.round(x.stargazers_count / Math.max(1, (Date.now() - Date.parse(x.created_at)) / 864e5)), description: x.description, language: x.language, license: x.license?.spdx_id ?? null }))
  .sort((a, b) => b.perDay - a.perDay)
  .slice(0, limit);
fs.writeFileSync("picks.json", JSON.stringify(picks, null, 2));
for (const p of picks) console.log(`${String(p.perDay).padStart(5)}★/day  ${p.repo}  (${p.stars}★, ${p.language ?? "?"}, ${p.license ?? "no licence"})\n         ${p.description}`);
