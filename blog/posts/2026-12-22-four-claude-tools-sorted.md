---
{
 "title": "This ad is a web page: the four tools in our Reel, what each one is for, and the numbers checked",
 "dek": "Today's Reel sorted four tools that people building with Claude keep mixing up: Impeccable, 21st.dev, HyperFrames and Remotion. We read each one's repo and pricing, re-ran our own test, and checked every number the Reel used.",
 "date": "2026-12-22",
 "topic": "Developer tools",
 "source": {
  "title": "Impeccable, 21st MCP, HyperFrames and Remotion",
  "channel": "GitHub and 21st.dev",
  "length": "Four repos, docs and pricing",
  "seen": "read end to end",
  "url": "https://github.com/pbakaus/impeccable"
 },
 "clips": [
  {
   "title": "This ad is a web page. 4 Claude tools, sorted.",
   "note": "Our own video, made to promote our free prompt pack. It went up on TikTok and YouTube on the evening of December 21 and on Instagram at 1:30 PM Toronto on December 22.",
   "links": {
    "Instagram": "https://www.instagram.com/reel/DhQs1G7tZvC/",
    "TikTok": "https://www.tiktok.com/@pod.clips.daily5/video/7721951490637679924",
    "YouTube": "https://www.youtube.com/watch?v=sCfyeaV1-XQ"
   }
  }
 ],
 "card": "This ad is a web page",
 "card_sub": "Four tools people keep mixing up, what each one does, and the numbers checked."
}
---
## The short version

Today's Reel is an ad for a coffee brand that does not exist, and the ad is a web page. No camera, no editing app and no AI video model made it. Code drew every frame, and a tool turned those frames into an MP4. The Reel then names four tools that come up whenever people try this with Claude or another coding agent, and gives each one a single job.

- **Impeccable is the taste.** It teaches your agent what good design looks like and flags the habits that make AI-built pages look alike.
- **21st.dev is the parts bin.** Your agent searches a library of ready-made React components and drops one into your project.
- **HyperFrames is a camera, if you write HTML.** It turns a web page into a video, one exact frame at a time.
- **Remotion is a camera, if you write React.** Same idea, built on React components. We covered it in full [yesterday](https://bilalhussainx.github.io/clipradar/brief/remotion-react-video-code/).

The Reel's advice: you don't need all four. Take Impeccable plus one camera.

## Impeccable: a design reviewer that lives in your agent

Impeccable is a free skill pack by Paul Bakaus, licensed Apache 2.0, that you install with one command (npx impeccable install). Its README says it started from Anthropic's own frontend-design skill. It works with about twenty coding tools, Claude Code among them.

It does three things. It gives you 24 named commands for one design move at a time, like "bolder", "quieter", "polish" or "harden", so you are not stuck telling an agent to "make it pop". It adds two reviewers: "critique", a scored usability review, and "audit", which checks accessibility, speed, theming and screen sizes and ranks what it finds from blocking to polish. And it ships a slop detector: a set of fixed rules, with no AI model and no API key, that flags the tells of an AI-built page. Inter for every font, purple-to-blue gradients, cards inside cards, gray text on coloured backgrounds, a rounded icon tile above every heading.

The detector can also run in your editor as a hook, checking every UI file the agent touches before the agent calls the work done. The README is frank that this is where most of the value is, because a check nobody remembers to run catches nothing.

Two things to know before installing it. Its hooks run even when you deny the agent's own commands, so review them before leaving an agent unattended. And new designs fetch visual directions from the impeccable.style catalog; telemetry about which direction you picked is optional and asked once.

## 21st.dev: a component library your agent can search

21st.dev is a catalogue of React interface components made by its community: pricing tables, heroes, navbars, modals. Its MCP server, which replaced the older "Magic MCP", lets an agent search that catalogue, pull a component into your project, and adapt it to your colours. Old Magic API keys were reset, so anyone following an older tutorial needs a fresh key.

Searching is free. Taking the code is where the plans start: a free account can copy or install two components a day, and the Builder plan, at $8 a month or $6 billed yearly, removes the limit. Hosted AI generation of new components is a separate, more expensive plan.

## HyperFrames: HeyGen's open-source HTML-to-video engine

HyperFrames comes from HeyGen, the AI video company, and the core is free and open source under Apache 2.0. You give it HTML, CSS and JavaScript animations, and it renders a deterministic MP4. The docs explain the key idea plainly: HyperFrames asks the page for each exact frame instead of recording it playing live, so a slow computer never drops a moment from the finished video.

The open-source part runs from the command line or from a coding agent through a set of skills. HeyGen also sells a hosted editor, HyperFrames Studio, with a free plan and a $25 a month Pro tier that adds paid video, voice and music models. You do not need Studio to use the framework. You need Node.js 22.19 or newer and FFmpeg.

Our Reel was rendered with HyperFrames version 0.10.59. Yesterday's Remotion Reel was rendered with Remotion, so we have now used both cameras for real.

## Do the numbers hold up?

:::check
claim: "This ad is a web page, and one prompt wrote it."
verdict: Partly
found: The ad is a web page: one HTML canvas that can draw any moment of itself, filmed by HyperFrames. "One prompt" is generous for the finished 49-second Reel, which took a long working session, a voice track and a music mix. What one prompt does do: when we gave the first prompt in our pack to a fresh agent in an empty folder, it produced a finished 12-second film in one go, without sound.
source: Our own build notes and test | https://github.com/bilalhussainx/clipradar/tree/main/promo
:::

:::check
claim: "No camera. No editor. No AI video model."
verdict: Confirmed
found: Every frame was drawn by code and rendered by HyperFrames. The one AI model in the Reel is the voice, which is Kokoro, an open text-to-speech model, and the caption says so.
source: Our own build notes | https://github.com/bilalhussainx/clipradar/tree/main/promo
:::

:::check
claim: "We fed it a typical AI landing page. It found twenty three problems."
verdict: Close
found: We built a deliberately typical AI landing page and ran Impeccable's detector on it. When we made the Reel it found 23 problems. Re-running it today with version 4.13.20 found 26, across 11 kinds: low contrast and dark glows five times each, then bounce easing, side-tab borders and icon tiles three times each, and the rest once or twice. Our rebuilt page still scores zero. The detector has 63 rules, as its README says.
source: Impeccable detector, run December 22, 2026 | https://github.com/pbakaus/impeccable
:::

:::check
claim: "Your agent searches twelve thousand React components."
verdict: Confirmed
found: The 21st MCP page says "Search 12,000+ components".
source: 21st.dev MCP page | https://21st.dev/mcp
:::

:::check
claim: "Searching is free. Taking the code is paid."
verdict: Mostly
found: Searching is free, and unlimited copies and installs need the Builder plan at $8 a month, or $6 a month billed yearly. But a free account can take two components a day, so "paid" applies once you want more than that.
source: 21st.dev pricing | https://21st.dev/pricing
:::

:::check
claim: "HeyGen open sourced it. It turns plain HTML into video, one frame at a time."
verdict: Confirmed
found: The repo is under HeyGen's GitHub organisation with an Apache 2.0 licence, and the docs describe rendering each exact frame rather than recording live playback.
source: HyperFrames README and docs | https://github.com/heygen-com/hyperframes
:::

:::check
claim: "Remotion is a camera too, but for React. One template, and every customer gets their own video."
verdict: Confirmed
found: Each Remotion video is a component with default data, and changing the data renders a different video. Our full breakdown is linked above, including the licence catch for companies of more than three people.
source: Remotion README | https://github.com/remotion-dev/remotion
:::

## What the Reel leaves out

**It is our own ad.** The Reel promotes our free prompt pack. Nobody paid us to mention these tools and we are not affiliated with any of them. We use HyperFrames, Remotion and Impeccable ourselves.

**Two of the four are businesses with a free core.** HyperFrames and 21st.dev both have paid tiers built around the free part, and Remotion charges companies above three people. Only Impeccable is free all the way through. None of that is a problem, but "free tools" in a caption should come with that footnote.

**Impeccable's detector is only half of it.** In React source files it can only check code patterns. Contrast and tiny text need a rendered page, so point it at your dev server as well as your source folder.

**The camera choice is about what you already write.** If your team writes React, Remotion fits, with its licence in mind. If you write plain HTML or want a fully open licence, HyperFrames fits. There is even a HyperFrames skill for porting a Remotion project across.

## Our read

The Reel's advice holds. If you build web pages with an agent, Impeccable is the cheapest improvement you can make: it is free, it installs in a minute, and its detector catches the look that makes AI-built pages forgettable. Add 21st.dev when you need a component faster than you can describe it, and pay for it only if two a day is not enough. Pick one camera, not two.

The prompts behind the ad are free at [our prompts page](https://bilalhussainx.github.io/clipradar/brief/prompts/). The tools are at [github.com/pbakaus/impeccable](https://github.com/pbakaus/impeccable), [21st.dev/mcp](https://21st.dev/mcp), [github.com/heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) and [github.com/remotion-dev/remotion](https://github.com/remotion-dev/remotion).
