# repo-reels

GitHub repo in, finished videos out: a 9:16 cut for TikTok, Reels and Shorts, a 16:9 YouTube walkthrough, and the captions, titles and descriptions for each platform. Every frame is drawn by React code (Remotion), so nothing on screen is AI imagery: the file tree, the code, the star count and the commands all come from the real repo.

```
repo URL
  → 1 fetch     clone (depth 1) + GitHub API: stars, languages, README, licence, file tree, key file excerpts
  → 2 script    Claude Opus 5.6 writes a storyboard for both cuts (strict JSON, lib/schema.mjs)
                 every code scene is checked against the clone; made-up files or lines are dropped
  → 3 voice     Deepgram Aura-2 (DEEPGRAM_API_KEY) or Piper (free, offline) per scene, word timings for captions
  → 4 render    Remotion: src/Reel.tsx, scenes in src/scenes/, -14 LUFS loudness pass with ffmpeg
  → 5 sidecar   out/<repo>/<repo>-short.json and -long.json: TikTok / Instagram / YouTube copy, chapters,
                 pinned comment, AI-label flags. Nothing is posted.
```

## Run it

Needs Node 20.19+ and ffmpeg. Once: `npm install`.

```bash
# Claude credentials: ant auth login   # or set ANTHROPIC_API_KEY
# Voice: set DEEPGRAM_API_KEY (already saved on Bilal's PC by "Save my API keys"),
#        or pip install piper-tts and point PIPER_MODEL at a voice .onnx (see below), or --voice none

node bin/reel.mjs https://github.com/remotion-dev/remotion
node bin/reel.mjs owner/name --cuts short --direction "focus on the CLI"
node bin/reel.mjs owner/name --prompt my-viral-prompt.md      # swap the script writer's system prompt
node bin/reel.mjs owner/name --storyboard examples/remotion.storyboard.json   # no Claude call
node bin/pick-repos.mjs --days 14 --topic ai --limit 10      # what to make tomorrow
npx remotion studio                                           # preview / tweak scenes by hand
```

Finished files land in `out/<owner>__<name>/`. A 45 s short renders in about 2 minutes on 4 CPU cores.

## The script prompt

`lib/prompts/system.md` is the viral-structure prompt: one-line hook that names a concrete payoff, show-don't-tell
(every claim backed on screen within two seconds), one idea per scene, open a loop and close it with code, a
required **OUR TAKE** verdict (score, who it's for, the honest catch), and a follow + comment-question ending.
The verdict is the commentary layer the Big Ideas house rule asks for on every video. Replace or extend the prompt
with `--prompt` without touching code.

The call uses `claude-opus-5-6`, adaptive thinking at effort `high`, structured outputs (zod schema), prompt caching
on the system prompt, and server-side refusal fallbacks (`fallbacks: "default"`). One storyboard should cost roughly
$0.25 to $0.50 at $4 / $20 per million tokens (an estimate: 30-60k tokens in, 6-12k out).

## Scenes

| type | shows |
|---|---|
| hook | big claim, owner, star count and the repo's own code scrolling, all there in frame 0 |
| repo_card | GitHub-style card: description, stars, forks, licence, language bar |
| problem | the pain, one line |
| file_tree | real top-level layout, highlighted paths glow |
| code | real lines from a real file, typed in, highlighted lines glow (shiki, github-dark) |
| terminal | commands from the README typed out |
| features | 2-4 bullets |
| verdict | OUR TAKE ring score, best for, the catch |
| cta | follow + comment question + repo URL |

Text stays out of each app's UI (TikTok/Reels/Shorts top, bottom and right rail); one caption track sits above the
bottom zone with the current word in yellow.

## Voices

- **Deepgram Aura-2** (default when `DEEPGRAM_API_KEY` is set): `--voice-model aura-2-thalia-en` (try others from
  Deepgram's Aura-2 voice list). Word timings come from Deepgram nova-3 on the generated audio.
- **Piper** (free, offline): `pip install piper-tts`, download a voice such as
  `https://github.com/rhasspy/piper/releases/download/v0.0.2/voice-en-us-lessac-medium.tar.gz`, set `PIPER_MODEL`
  to the `.onnx` file. Timings are estimated from the text unless a Deepgram key is also set.

## Rendering in a container

Set `REMOTION_BROWSER` to a Chrome headless shell if Remotion can't download its own, and `REMOTION_CONCURRENCY` to
limit CPU use. Licence: Remotion is free for individuals and companies up to 3 people.
