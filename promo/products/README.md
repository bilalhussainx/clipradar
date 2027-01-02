# Product videos (January 2027)

Short vertical videos that send viewers to the free lookups on bilalhussain.dev: `grant` and `foodbank` for Funder Finder, `dentists` for the AI Visibility Report. Copy for each platform is in `POSTS.md`; the plan is the doc "Organic traffic plan for Funder Finder and AI Visibility Report".

Each film is one HTML canvas with `render(t)`, timed by GSAP and rendered by HyperFrames, using the same kit as `../films`. `kit.js` holds what the three share (captions, scene wipes, lookup box, end card); copy it and `../films/shared/*` into a film folder before building.

    python say.py dentists am_michael 1.05    # Kokoro voice per line (VOICE_TOOLS = model folder)
    python cue.py dentists am_michael         # place lines one after another -> cues.json
    python caps.py dentists am_michael        # caption word times -> caps.js (LINES, CAPS)
    python mix.py dentists am_michael 43.12   # score.py bed + sounds + voice (LEMO_AUDIO = lemo-opuscar/core/audio)
    ./finish.sh dentists 43.12                # HyperFrames render, -14 LUFS
    node sheet.js dentists sheet.jpg 6 0.25 1 5 9   # contact sheet to check frames
    node stills.js grant stills/grant 4.5 8   # caption-free frames for LinkedIn carousels

Scenes are timed from `LINES` (each spoken line's start and end) and `wordAt()`, so a new voice take re-times the picture by itself. Set `data-duration` in index.html to the last line's end + 1.6 s.

Every figure must match the live product page or the drafted Funder articles. The spoken address uses the spelling "Belal Husain" so Kokoro says the name right.
