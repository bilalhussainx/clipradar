---
{
 "title": "This video is React code: what Remotion actually is, and the licence catch our Reel only had time to mention",
 "dek": "Today's Reel was rendered from code with Remotion, the library that turns React components into MP4s. We read the repo, the starter template, the licence and the pricing, and checked every number the Reel used.",
 "date": "2026-12-21",
 "topic": "Developer tools",
 "source": {
  "title": "remotion-dev/remotion",
  "channel": "GitHub",
  "length": "Repo, licence and docs",
  "seen": "read end to end",
  "url": "https://github.com/remotion-dev/remotion"
 },
 "clips": [
  {
   "title": "This video is React code (Remotion in 40 seconds)",
   "note": "Posted at 1:30 PM Toronto on December 21. The Instagram link goes straight to the Reel. The YouTube Short was not showing on the channel yet when we published, so that link goes to the channel. It was not posted to TikTok today.",
   "links": {
    "Instagram": "https://www.instagram.com/podclipsideas/reel/DhOIEOusVWp/",
    "YouTube": "https://www.youtube.com/@podclipsideas/shorts"
   }
  }
 ],
 "card": "This video is React code",
 "card_sub": "What Remotion is, what it costs, and the numbers in our Reel checked."
}
---
## The short version

Remotion is a library that makes videos out of React, the same code most websites are built with. Instead of dragging clips along a timeline, you write a component that draws one frame, and Remotion renders every frame and stitches them into a video. Our Reel today was made this way. Four things matter.

- **A video becomes a function of the frame number.** Give it frame 120 and it returns what the screen shows at frame 120. Everything else follows from that.
- **That is why AI agents can make videos.** An agent that can write a web page can write a Remotion video, and the project now sells exactly that: its README opens with "make videos agentically".
- **It is free for most people, but not for every company.** Individuals and companies of up to three people use it free, even commercially. Bigger for-profit companies pay.
- **Rendering is heavy.** Every frame is drawn in a real browser, so long or effects-heavy videos take real time and real computing power.

## How it works, from the starter template

The simplest template in the repo is a hello world video. Its main file is under eighty lines, and the important ones are short.

- It asks Remotion for the current frame and for the length of the video. Those are two function calls: `useCurrentFrame()` and `useVideoConfig()`.
- Animation is arithmetic on the frame number. A helper called `interpolate` maps frames to values. In the template, the content fades from fully visible to invisible between 25 and 15 frames before the end.
- The logo slides up between frames 25 and 55 with a spring curve. Nothing is keyframed by hand. It is all numbers.
- Each video is registered as a "composition" with a size, a frame rate, a length and default data. Change the data and the same component renders a different video, which is how one template becomes a thousand personalised videos.

To try it, the README says you need Node.js installed and one command: `npx create-video@latest`. That scaffolds a project and lets you pick a template.

## What the repo says about itself

The README pitches three ways in: make videos with an agent, edit them in Remotion's own studio like a normal editor, or keep everything as code. For teams it promises batch rendering of "millions of videos" on your own servers. The documentation, it says, runs to more than 1,200 pages, and there is a section of Agent Skills written for coding agents.

The project is large and active. On December 21, 2026 GitHub showed 80.7k stars, 7.1k forks, 505 contributors and 710 releases, the latest being v4.0.551. GitHub also lists about 7,600 public repositories that depend on it.

## Do the numbers hold up?

:::check
claim: "Almost eighty thousand developers have starred it."
verdict: Close
found: It has passed that mark. The repo showed 80.7k stars on December 21, 2026, so "over eighty thousand" is now the accurate phrase. Stars are bookmarks, not users, so the more telling number is the roughly 7,600 public repositories GitHub lists as depending on it.
source: GitHub, remotion-dev/remotion | https://github.com/remotion-dev/remotion
:::

:::check
claim: "Around seven thousand forks."
verdict: Confirmed
found: 7.1k forks on December 21, 2026.
source: GitHub, remotion-dev/remotion | https://github.com/remotion-dev/remotion
:::

:::check
claim: "Most of it is TypeScript, with a slice of Rust doing the heavy lifting underneath."
verdict: Confirmed
found: GitHub's language breakdown is 73.2% TypeScript and 8.5% Rust. The next largest share is PHP at 6.9%, which the Reel did not mention.
source: GitHub, remotion-dev/remotion | https://github.com/remotion-dev/remotion
:::

:::check
claim: "It's free for individuals and small teams, but bigger companies need a paid licence."
verdict: Confirmed
found: The licence makes it free for individuals, for-profit companies with up to 3 employees, non-profits, and anyone still evaluating it. Everyone else needs a company licence. Current pricing is $25 a month per seat for people making videos by hand, or $0.01 per render with a $100 monthly minimum for automated video products, and enterprise plans start at $500 a month.
source: Remotion LICENSE.md and pricing page | https://www.remotion.dev/docs/license/pricing
:::

:::check
claim: "If you have Node installed, starting takes one command."
verdict: Confirmed
found: The README gives exactly one command for people who already have Node.js: npx create-video@latest.
source: Remotion README | https://github.com/remotion-dev/remotion
:::

## What the Reel leaves out

**The licence is about to get stricter.** A draft pull request preparing Remotion 5.0 replaces the licence. Its author says there are two real changes: contractors will count towards a company's team size, so a three-person company that works with freelancers may no longer qualify as free, and the company licence will be bound to new terms and conditions. It is still a draft, so the details can change, but anyone planning around the free tier should read it.

**It is not open source in the usual sense.** The code is public and you can change it for your own use. But the licence charges companies above a certain size and forbids selling your own modified version of Remotion, which the standard open-source licences do not do. Our own caption tagged the Reel #opensource. "Source available" is the more accurate label.

**A browser renders every frame.** Remotion downloads a stripped-down Chrome to do the rendering. Its own performance guide calls video rendering "one of the most heavy workloads" a computer can take on, and warns that cloud servers without a graphics card can be slow with effects like blurs, shadows, gradients and 3D. That matters if you promise anyone a thousand videos an hour.

**We use it ourselves.** The Reel was rendered by our own Remotion project. We are a one-person operation, so we are on the free licence.

## Our read

The Reel's verdict was eight out of ten, and it holds. Remotion is the most complete way we know to make video from data, or to let an AI agent make video, and the documentation is unusually thorough. The catch the Reel named is real, and it is getting slightly bigger with version 5.0. If you are a solo creator or a small studio, try it this weekend. If you work at a company with more than three people, contractors included once 5.0 lands, price the licence before you build on it.

The repo is at [github.com/remotion-dev/remotion](https://github.com/remotion-dev/remotion), the licence is in [LICENSE.md](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md), and the proposed 5.0 licence is in [pull request 3750](https://github.com/remotion-dev/remotion/pull/3750).
