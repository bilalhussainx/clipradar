# Promo videos and the PROMPT giveaway (December 2026)

Two vertical videos, the prompts people get for commenting PROMPT, and the replies that send them.

| Path | What it is |
| --- | --- |
| `films/v1` | "What made this ad?" HyperFrames, Remotion, Impeccable and 21st.dev, 49.5 s |
| `films/v2` | "Are they really agents?" agency-agents, Superpowers and your own workflow, first cut, 54 s (not posted) |
| `films/v3` | The same film, shorter: faster opening, no small text, 50.4 s. This is the one that was posted |
| `films/ad` | The one-shape coffee ad shown in v1 |
| `films/impeccable-test` | The page Impeccable found 23 problems on, and the rebuild where it found none |
| `POSTS.md` | Captions, titles and pinned comments |
| `WELCOME-EMAIL.md` | The email that delivers the full pack |
| `comment-replies/prompt_replies.py` | Turns the automatic replies on and off |
| `../blog/pages/prompts*.md` | The prompts themselves, served at `brief/prompts/` and `brief/prompts-full-pack/` |

## How it fits together

1. Someone comments PROMPT. Upload-Post answers: a private message on Instagram, a public reply on TikTok and YouTube.
2. The link opens `brief/prompts/` with both prompts in full. No email needed, because the video promised them.
3. Whoever wants the other two prompts subscribes to Big Ideas Brief. The welcome email links to the full pack.

## Switching it on, in this order

1. Merge, then deploy the site once, so both pages exist.
2. beehiiv: paste `WELCOME-EMAIL.md` into the preset welcome email and switch it on. Subscribe with a spare address to test it.
3. Put `https://bilalhussainx.github.io/clipradar/brief/prompts/` in the TikTok, Instagram and YouTube profiles.
4. `python comment-replies/prompt_replies.py on instagram`, then comment PROMPT from another account. Do the same for `tiktok` and `youtube`; either may ask you to reconnect the account on Upload-Post first.
5. Post the video.

`prompt_replies.py` alone shows every reply and sends nothing. `list` and `pause <rule_id>` stop it again.

## Rebuilding a film

Each film is one HTML canvas that can draw any second of itself. Copy `films/shared/*` (and `films/ad/ad.js` for v1) into the film's folder, then:

    node sheet.js v2 sheet.jpg 8 0.2 0:54:0.5        # contact sheet
    python say.py v2 am_michael 1.12                 # voice (v1 uses af_heart)
    python caps.py v2 am_michael                     # caption times from the recording
    python mix.py v2 am_michael 54                   # music, sounds and voice
    ./finish.sh v2 54                                # HyperFrames render, -14 LUFS

`mix.py` needs `core/audio` from lemo-opuscar (`LEMO_AUDIO`). `say.py` needs the Kokoro and sherpa-onnx model files (`VOICE_TOOLS`).

## Credits

- Rendered with [HyperFrames](https://github.com/heygen-com/hyperframes) 0.10.59 (Apache 2.0). Animation clock: GSAP.
- Look inspired by the swiss-motion and assembly-line-diagram styles in [lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar). Its sound-effect code is used under MIT. Its style guides are CC BY-NC, so none of their text is in this folder or in the prompts.
- Quoted text and agent emojis in v2: [agency-agents](https://github.com/msitarzewski/agency-agents) (MIT). Workflow: [Superpowers](https://github.com/obra/superpowers) (MIT).
- Voice: Kokoro (Apache 2.0). Fonts: Archivo, JetBrains Mono, Big Shoulders Display (OFL). Emoji: Noto Color Emoji (OFL).
- Music and most sounds are made in code by `score.py`.
