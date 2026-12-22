---
{
  "title": "The full prompt pack",
  "dek": "Four prompts and our notes on the tools. Thanks for subscribing.",
  "eyebrow": "For subscribers",
  "noindex": true
}
---
## 3. The five-stage build

For any product, not just video. It says what happens when the work is wrong, which is the part most agent prompts leave out. The order is close to what [Superpowers](https://github.com/obra/superpowers) does, and the wording here is ours. If you want the full version with skills that load by themselves, install Superpowers.

```text
I want to build: [one sentence]
It is for: [who, and what they do today instead]

You are my workflow, not a cast of characters. Go through these stages in order.
Each stage ends with a file I can open, and a check that can fail.

1. ASK. Ask me one question at a time until you could explain this to a stranger.
   Give me your best guess with each question. Then write spec.md on one page:
   the problem, what is in, what is out, and how we will know it works.
   CHECK: I say yes to spec.md.
2. PLAN. Write plan.md as small tasks, five to fifteen minutes each. For each one:
   the files it touches, the test that proves it, and what it depends on.
   CHECK: every line of spec.md is covered by at least one task.
3. BUILD. One task at a time. Write the test, watch it fail, write the code, watch
   it pass. Give each task to a fresh helper that sees only its task and the files
   it needs.
   CHECK: the new test passes, and so do all the old ones.
4. REVIEW. A second helper that did not write the code compares it with spec.md and
   plan.md. It must name the worst thing it found, with the file and line.
   CHECK: nothing serious is open. If something is, the task goes back to 3 with
   the reviewer's note. After three tries, stop and ask me.
5. SHOW. Run the real thing and give me a screenshot or a recording, the list of
   what is not done, and one thing you would change.

Rules for all five:
- When something goes wrong, say which stage it goes back to. Do not patch forward.
- Keep notes.md with every decision and the reason. Read it when you start again.
- Do not add anything that is not in spec.md. Put new ideas in later.md.

Start with stage 1 now. Ask me the first question.
```

## 4. The frame check

The checklist we run on our own videos before they go out. Give it any MP4.

```text
Check this video before anyone else sees it: [path to the MP4]
It should make people [what they do or feel after watching].

1. LOOK AT ALL OF IT. Make contact sheets with one frame every half second, with
   the time printed on each. Then ten frames in a row around every cut.
2. MEASURE. Find frames that are blank or nearly blank, single-frame flashes,
   stretches over a second where nothing moves, sound that clips, and loudness
   (aim for -14 LUFS). Turn the speech back into text and compare it with the
   script.
3. THE FIRST THREE SECONDS. Cover the sound: does the first frame make a promise?
   Cover the picture: does the first sentence? Name the question a viewer wants
   answered, and the second at which it is answered.
4. THE FLOW. For every scene write one line: what is new here, and why would I
   leave? Mark any scene that repeats the one before it.
5. READING. For every piece of text: is it cut off, is it covered, is it behind
   the app's own buttons, and is it up long enough to read twice?
6. FACTS. List every number and claim with its source. Mark what you could not
   check.

Give me a table: time, what is wrong, how bad (blocks posting, fix, or taste) and
the fix. Fix everything that blocks posting, render again, and run steps 1 and 2
once more on the new file. Then tell me the weakest moment that is left.
```

## 1. The one-shape ad

Makes a 12-second vertical launch film out of code: no camera and no video model. It is the prompt behind the coffee timer ad at the start of our video.

You need [Claude Code](https://claude.com/claude-code), Node 22.19 or newer and ffmpeg. In an empty folder, run `npx skills add heygen-com/hyperframes` and `npx impeccable install`, then open Claude Code there. Change the four lines in square brackets and leave the rest alone the first time.

```text
Make a 12-second vertical launch film (1080x1920, 30 fps) as one HyperFrames
composition, and render it to MP4.

PRODUCT: [Fourminute, a pour-over coffee timer]
PROMISE: [Good coffee takes four minutes.]
THREE STEPS THE CUSTOMER GOES THROUGH: [bloom, pour, wait]
COLOURS: [near-black brown, one hot orange, warm milk white]

THE RULE
One circle carries the whole story and never leaves the screen. It is always
the hot colour, and nothing else is. Every scene is that same circle becoming
the next thing the product needs. No cuts, no fades, no crossfades: if a new
picture is needed, the circle turns into it.

BEFORE YOU WRITE CODE
1. List every round thing in the customer's day with this product: tools,
   containers, dials, buttons, food, light. Give me at least twelve.
2. Pick five that can follow each other as one continuous move, and write the
   order as a line: A becomes B because ... . The "because" must be physical
   (it falls, it fills, it opens, it shrinks to a point), never "it morphs".
3. The last one must be a letter or a dot inside the product's name.

THE FILM
- 0.0 s: the circle is already huge, already moving, and the promise is
  already on screen in full. Frame 0 must work as a thumbnail.
- 0 to 1.5 s: hold the promise long enough to read it twice.
- 1.5 to 7 s: the circle does the product's job once, start to finish. The
  three steps appear one at a time as single words, at least 150 px tall.
- 7 to 9.5 s: the reward. The thing the customer actually wanted.
- 9.5 to 12 s: the circle becomes part of the product's name. One line under
  it, seven words or fewer. Then hold still for at least a second.

MOTION
- Two speeds only: a fast precise ease for arrivals, and a constant speed for
  anything that measures time. Nothing bounces.
- When the circle falls, stretch it. When it lands, squash it for 0.3 s.
- Words rise from behind a straight edge and leave the same way.
- The picture is a pure function of time: the same second always gives the
  same frame. No timers and no unseeded randomness.

TYPE AND LAYOUT
- One bold grotesque typeface, not Inter. Two sizes of text on screen at most.
- Keep words between y 230 and y 1480 and left of x 930, because the apps
  put their own buttons outside that box.

CHECK YOUR OWN WORK BEFORE YOU SHOW ME
1. Save a contact sheet with one frame every half second and look at it.
2. Answer in writing, for each frame: where is the circle, can I read the
   words, is anything overlapping or cut off?
3. Save ten frames in a row around every change of shape, and look for jumps.
4. Fix what you found, make the sheet again, then render the MP4.
5. Tell me the weakest second of the film, and what you would change about it.
```

If the first result is flat, send this instead of writing a new prompt:

```text
Show me the contact sheet. Pick the two weakest seconds, tell me why each one
is weak, and rebuild only those two.
```

## 2. The storyboard app

Describes the editor you see in our second video: every shot is a card, new assets are made from old ones, and you comment and press Recreate to write one shot again.

You need [Claude Code](https://claude.com/claude-code), Node 20 or newer, ffmpeg, and an Anthropic API key in your own `.env` file, because the Recreate button calls Claude and each press costs a little. Paste the prompt in an empty folder and change the two lines in capitals. This is a big build. It stops after each stage, so expect several rounds of your own comments before it feels right.

```text
Build me a web app called "Storyboard editor". It makes short films that are drawn entirely by code, and it lets me fix one shot at a time by leaving a comment and pressing Recreate.

MY FILM IS ABOUT: (one sentence)
IT SHOULD LOOK LIKE: (materials, colours, light, mood, in plain words)

Work in this order. Show me each stage running before you start the next one.

## 1. The film engine

- One function draws any moment of the film: `seek(t)`. The same `t` must always give the same picture. No `Math.random`, no clocks, no state left over from the frame before. Use seeded noise.
- Use WebGL2 fragment shaders for places, light and solid objects, and a 2D canvas layer on top for lines, dots and type.
- A film is a list of shots. A shot is plain data plus one small function:
  `{ id, name, start, seconds, prompt, assets, draw(f) }`
  where `f` gives it seconds since the shot began, progress from 0 to 1, the frame size, and helpers for spoken word times.
- Join shots so it feels like one camera move. The last frame of a shot should be able to hand over to the first frame of the next, for example by travelling into a dark shape and coming out somewhere new.
- It must work at 9:16 and 16:9 from the same code. Place things relative to the short side of the frame.

## 2. Voice, words and music

- Read a voice track and a JSON file of word timings from `/audio`. Shots may ask "when does word 4 of line 2 start?" and animate on that moment.
- Draw captions from the same timings, two to four words at a time, with the spoken word highlighted. Keep them clear of the areas that TikTok, Reels and Shorts cover with buttons.
- Keep voice, music and effects as three tracks with their own volume.

## 3. The editor

Four pages: Edit, Storyboard, Assets, Ideas.

**Edit**
- A large player that draws the film live, with play, scrub and a timeline of shots under it.
- Clicking the picture pins a comment to that spot, that shot and that second.
- A side panel for the selected shot: its prompt (editable), its open comments, a **Recreate this shot** button, and its earlier versions.
- On the timeline I can split, trim, duplicate, reorder and remove shots, with undo and redo.
- A Look tab: overall style, light and framing, for this shot or the whole film.
- A Layers tab: add text or an asset on top of a shot, with position, size and timing.

**Storyboard**
- Every shot is a card with a real frame from the film, its name, its time, what happens, and the words spoken over it. Each card has Open and Recreate.

**Assets**
- Every reusable thing the film draws (a shape, a chain, a page, a planet) is an asset with a live preview, a few colours and sliders, and a list of the shots that use it.
- "Make a new one from this" copies an asset so I can change the copy. Linking the copy to a shot changes that shot only.
- "Describe a new one" asks Claude to write it.

**Ideas**
- I type an idea and get six different opening lines, each with a first picture and the reason it would stop someone scrolling. Then a storyboard I can send to the timeline.

## 4. What Recreate must do

1. Send Claude only what it needs: a one-page guide to the engine, this shot's current code, its prompt, my open comments with where I clicked, the words spoken during it, and one line about the shot before and after.
2. Ask for JSON: `{ prompt, src, changes }`. `src` is the new draw function and nothing else.
3. Test the result before I see it. Compile it, draw at least five moments of it off screen, and refuse it if it throws, draws a blank or nearly black frame, or never moves. On a failure, send the error back once and try again.
4. Show me the old and new versions with a switch between them. Nothing changes until I press Keep. Discard throws it away.
5. Save every kept version. Mark the comments it dealt with as done.
6. Never touch any other shot.

Keep the API key on the server. Run generated code only inside the drawing sandbox: no network, no page access.

## 5. Checks before you call anything finished

- **Every shot:** draw five moments of each and look at them yourself. Fix blank openings, cut-off words, text over busy detail, and anything that does not move for more than two seconds.
- **Every join:** draw nine frames across each shot change and look for a dip to black or a jump.
- **The hook:** the first frame has to make sense with the sound off, and raise a question in under three seconds.
- **The flow:** write one line per shot saying why the viewer stays for the next one. If you cannot, change the shot.
- Add a "Check every shot" button that runs the automatic part of this list.

## 6. Export

- Export MP4 from the browser at 1080p with sound and captions, one click each for 9:16 and 16:9.
- Also a command line script that draws the film frame by frame in headless Chromium and pipes it to ffmpeg, for the full-quality version.

Store projects, comments and versions in SQLite. Plain JavaScript modules, no framework unless you can say why you need one. Keep the interface quiet: one accent colour, readable at a glance, works in light and dark, and usable on a phone for reading and commenting.

Start with stage 1: the engine and three shots of my film.
```

## Which tools to install

- **Impeccable** for taste. It checks a page for the habits that make AI design look like AI design. On our deliberately typical test page it found 23 problems, and none after the rebuild. Free, Apache 2.0.
- **HyperFrames** if you write HTML. It films a web page one frame at a time. Free, Apache 2.0.
- **Remotion** if you write React, mostly for one template with many versions. It is free for individuals and companies of up to three people; larger companies need a [licence](https://www.remotion.dev/docs/license).
- **21st.dev** if you build a lot of React screens. Searching its components from Claude is free, and getting the code is a paid action. We left it out of our own stack.

## Where to find more prompts

These belong to the people who wrote them, so we link and do not copy.

- [awesome-opus5-5-videos](https://github.com/yihui-dev/awesome-opus5-5-videos): videos made with Claude Opus 5.5, with the prompt and the creator for each one.
- [lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar): animation styles and code for films like ours. The code is MIT. The style guides are for non-commercial sharing only, so read them there.
- [agency-agents](https://github.com/msitarzewski/agency-agents): 283 role prompts when we counted on December 20, 2026. Good for borrowing a checklist. Under MIT.
- [Superpowers](https://github.com/obra/superpowers): the planning, testing and review workflow, as skills. Under MIT.

We are not affiliated with any of these projects. The prompts are our own, so use them for anything, with or without credit.
