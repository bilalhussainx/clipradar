---
{
  "title": "The prompts from our videos",
  "dek": "Both prompts, in full. Copy, paste, change the lines in brackets.",
  "eyebrow": "Free prompts",
  "subscribe": {
    "headline": "Want the other two?",
    "pitch": "The full pack adds the five-stage build prompt, the frame check we run on our own videos, and our notes on which of the tools to install. Subscribe to Big Ideas Brief and it comes in the welcome email. After that you get one email when a new breakdown is out. Unsubscribe any time.",
    "button": "Email me the full pack",
    "utm": "prompt-pack"
  }
}
---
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

Builds the kind of app from our second video: every shot is a card, new assets grow out of old ones, and you comment and press Recreate to run one shot again. It takes several sessions, because it stops and shows you each part. Expect to spend more on Claude for this one than for the ad.

```text
Build a storyboard app I can run on my own computer. I plan a video on it, comment
on it like a designer's board, and press Recreate on any part I don't like. It is
also the video editor, so the finished MP4 comes out of the same place.

WHO USES IT: [one person making 60-second vertical videos about software]
WHAT IT MAKES: [1080x1920, 30 fps MP4, with voice, captions and music]
LOOK OF THE APP: [quiet, paper-white, one accent colour, big thumbnails]

STEP 0. DO NOT WRITE CODE YET
Ask me up to eight questions, one at a time, each with the answer you would pick.
Then write plan.md: the screens, the data, the order you will build in, and how
each part will be tested. Stop and wait for me to say "build".

THE FIVE THINGS IT IS MADE OF. Keep them as plain JSON files in one folder per
project, so I can read them, back them up, and undo with git.
1. Shot: number, length, what is on screen, what is said, why the viewer stays,
   its assets, its versions, and which version is in use.
2. Asset: an image, a drawing in code, a voice line, a sound or a piece of music.
   Every asset remembers how it was made (prompt, tool, settings) and its parents.
3. Link: a line from one card to another, with a type: "made from", "used in",
   "turns into" (a transition) or "same as" (keep these two consistent).
4. Comment: pinned to a shot, an asset, a point on a picture or a second of video.
   It is open, being worked on, or done, and it shows which version answered it.
5. Run: one press of Recreate. It stores what went in, what came out, how long it
   took, what it cost, and the error if it failed.

SCREEN 1. THE BOARD
- Shots are cards in story order. Drag to reorder. Assets sit under the shots that
  use them. Links are lines I can draw by dragging from one card to another.
- "New from this": pick one or more assets, say what I want, and get a new asset
  that keeps their look. The new one is linked to its parents by itself.
- Clicking a link shows what will change if I change the thing at its start.
- Every card shows its state: idea, draft, needs work, or approved.

SCREEN 2. ONE SHOT
- A player that loops the shot, its script line, its assets and its versions side
  by side. I click on the picture to leave a comment exactly there.
- RECREATE. Before it runs, show me the exact instruction it will send, built from
  the shot, its links, its approved neighbours and the open comments. Let me edit
  that text. Then run only this shot.
- Never overwrite. A new result is a new version next to the old one, and I pick.
- Approved shots are locked. If a change would touch one, ask me first.

SCREEN 3. THE EDIT
- A timeline with four tracks: picture, voice, captions, music and sound.
- Trim, split, reorder, change speed, move a caption, change a level, and slide a
  cut so it lands on a beat or a word. Undo and redo work on everything.
- What I see in the preview is exactly what the export contains.
- Export the MP4, plus an SRT, a cover frame and the project folder.

HOW RECREATE WORKS
- A small local server keeps a queue and runs one job at a time.
- Drawing, motion and layout are code: HTML that draws any second of the shot from
  the time alone, rendered with HyperFrames. A job asks Claude Code (claude -p) to
  change that one shot's files, renders it, checks it, then shows it to me.
- Keep each outside tool behind one small adapter file, so I can swap the image,
  voice or render tool later. Start with an adapter that needs no paid key.
- Show the price before any paid call, and add it to a running total for the
  project. Nothing paid ever runs by itself.
- Keys stay in .env on the server and never reach the browser.

EVERY RESULT IS CHECKED BEFORE I SEE IT
Save one frame every half second as a contact sheet and look for: blank frames,
words cut off or on screen too briefly to read, overlaps, a jump at the start or
end where it meets its neighbours, and a voice line that outlasts its shot. Try to
fix it once. If it still fails, show me the sheet and say what is wrong.

BUILD ORDER. Stop after each one and show me it working in the browser.
A. The files, and the board with cards, drag, links and comments. No AI yet.
B. One shot from idea to rendered clip, with versions.
C. Recreate, with the instruction preview, the queue, the checks and costs.
D. "New from this" with parents, and locks on approved shots.
E. The edit screen and export.

DONE MEANS I can do this without help: make a three-shot video, comment "too grey,
bigger sun" on shot 2, press Recreate, watch only shot 2 change, trim shot 3, and
export an MP4 that plays. Write that as an automated browser test, run it, and
show me the screenshots.
```

## Credits

[HyperFrames](https://github.com/heygen-com/hyperframes) is by HeyGen and [Impeccable](https://github.com/pbakaus/impeccable) is by Paul Bakaus, both under Apache 2.0. We are not affiliated with any of these projects. The prompts are our own, so use them for anything, with or without credit.
