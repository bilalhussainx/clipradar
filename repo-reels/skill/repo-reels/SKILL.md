---
name: repo-reels
description: Make a GitHub-repo walkthrough video (9:16 short + 16:9 YouTube cut + platform copy) from a repo URL with the repo-reels pipeline. Use when asked for a "repo video", "GitHub repo of the day", or to turn a repository into a Short, Reel or TikTok.
---

# repo-reels

The pipeline lives in `repo-reels/` (clipradar repo). It clones the repo, has Claude Opus 5.5 write a storyboard,
voices it, and renders with Remotion. Read `repo-reels/README.md` once before the first run.

## Daily flow

1. Pick: `node bin/pick-repos.mjs --days 14 --topic ai --limit 10`. Prefer repos a non-coder can grasp in one line
   (an outcome: "turns X into Y"), with a licence, a README with a one-command install, and 2,000+ stars.
   Skip repos already in `done.txt`.
2. Make: `node bin/reel.mjs <url>`. Add `--direction "..."` when the repo is a monorepo, so the script points at
   the package that matters.
3. Check before anyone posts:
   - Watch the first 3 seconds: the hook names a concrete payoff, the repo name is visible.
   - Every code scene shows a real file (the run log lists dropped scenes with `!`). Fewer than one code or
     file_tree scene in the short means re-run with `--direction`.
   - The verdict scene is there and the catch is honest (licence, setup pain, maturity, cost).
   - Numbers said aloud match the repo card.
4. Hand off: the mp4s and `out/<repo>/*.json` copy go to whoever posts. This skill never posts. Posting needs
   Bilal's OK. Label the narration as AI-generated on every platform (the sidecar sets the flags).
5. Append the repo's `owner/name` to `done.txt`.

## House rules that apply

- Every Big Ideas video carries our own commentary: here, the OUR TAKE verdict. Never cut it.
- Never say or imply the repo's authors endorse us.
- No bought engagement, no automated liking or commenting.
