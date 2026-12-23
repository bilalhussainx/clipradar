---
{
 "title": "283 AI agents in one repo: are they really agents? We counted, read the files, and compared them with Superpowers",
 "dek": "Today's Reel opened a popular free repo of AI agents and asked what an agent actually is. We counted every file again, read the one the Reel quotes, read how Superpowers runs its workflow, and checked every claim.",
 "date": "2026-12-23",
 "topic": "Developer tools",
 "source": {
  "title": "agency-agents and Superpowers",
  "channel": "GitHub (msitarzewski/agency-agents, obra/superpowers)",
  "length": "Two repos and Claude Code's docs",
  "seen": "read end to end",
  "url": "https://github.com/msitarzewski/agency-agents"
 },
 "clips": [
  {
   "title": "283 AI agents in one repo. Are they really agents?",
   "note": "Our own video, the second of two made to promote our free prompt pack. It went up at 5:30 PM Toronto on December 23.",
   "links": {
    "Instagram": "https://www.instagram.com/reel/DhTtFLYte3c/",
    "TikTok": "https://www.tiktok.com/@pod.clips.daily5/video/7722630402719927558",
    "YouTube": "https://www.youtube.com/watch?v=GHg3FOIxUlU"
   }
  }
 ],
 "card": "A prompt is not a workflow",
 "card_sub": "283 AI agents in one repo, counted and read, next to how Superpowers checks its own work."
}
---
## The short version

Today's Reel looks at agency-agents, a free GitHub repo that offers hundreds of ready-made "AI agents" for Claude Code and other coding tools: a Frontend Developer, a Growth Hacker, a Reality Checker and so on. The Reel's point is that each one is a well-written prompt with a job title. Useful, but a prompt only says who does the work. It does not say what happens when the work is wrong.

Then it shows a repo built the other way round. Superpowers is a set of skills that makes your coding agent ask what you want, write a plan to a file, hand each task to a fresh agent, have a second agent check it, and send it back if it fails.

The Reel's advice: borrow the prompts, but build your own line. Ours is a storyboard for making videos, and the Reel ends by offering the prompt that builds it.

## agency-agents: a big, well-made prompt library

agency-agents is published by GitHub user msitarzewski on behalf of a large group of contributors, under the MIT licence, so you can copy and change the files freely. Each agent is one Markdown file with a short header (name, description, colour, emoji, and a one-line "vibe") and then a long prompt: who the agent is, what it delivers, the rules it follows, and how it talks. The files are organised into 18 divisions, from engineering and design to paid media, healthcare and game development.

Installing them is simple. You copy the files into Claude Code's agents folder, or use the repo's install script or its desktop app, and then ask for an agent by name: "Use the Reality Checker agent to verify this feature."

The prompts are good. The Frontend Developer file alone is 257 lines, with deliverables, code examples and success measures. If you have never written an agent prompt, reading a few of these is a fast way to learn the shape of one.

## What makes something an agent

In Claude Code, a subagent is exactly this kind of file: a header and a prompt. What turns it from a persona into a worker is in the header. The tools line says which tools it may use. A newer memory line gives it a folder that survives between sessions. Its own context window keeps its work separate from yours.

So the honest question is not "is this a prompt?" Every agent is partly a prompt. The question is what the system around it does: who checks the output, what happens on a failure, and where decisions get written down.

## Superpowers: a workflow, not a cast list

Superpowers is by Jesse Vincent of Prime Radiant, also MIT, and is in Anthropic's official Claude plugin marketplace. It has 15 skills that switch on by themselves at the right moment. The core path, from its README:

- **Brainstorming** starts before any code. It draws out what you actually want through questions, then plays its understanding back to you for correction.
- **Writing plans** turns the agreed design into small tasks, each with exact file paths and a way to verify it, saved as a dated file in docs/superpowers/plans.
- **Subagent-driven development** gives each task to a fresh agent with a clean context, then has a reviewer check it against the spec and for code quality.
- **The fix loop** sends a failed task back. Up to three rounds go back to the same implementer, then up to two more go to a fresh one on a stronger model. After five rounds, the lead agent must rule on what is left and write the ruling down.
- **Test-driven development** writes the failing test first. Its rule is blunt: code written before its test gets deleted, and you start over.

That is the Reel's distinction in practice. The roles are not the clever part. The checking is.

## Do the claims hold up?

:::check
claim: "Two hundred and eighty three AI agents, in one free repo."
verdict: Confirmed
found: We counted 283 agent files on December 20, when we made the Reel. Counting again today, after the repo's latest changes, there are 284, the same number its README now gives. That leaves out one example file in the integrations folder. The repo is MIT licensed, so it is free to use and change.
source: agency-agents, counted December 23, 2026 | https://github.com/msitarzewski/agency-agents
:::

:::check
claim: "Every one of them has an emoji. Seventeen of them list their tools."
verdict: Confirmed
found: All 284 agent files have an emoji line in their header. Exactly 17 have a tools line: seven in paid media, four in marketing, four in product, one in project management and one in specialized.
source: agency-agents file headers, counted December 23, 2026 | https://github.com/msitarzewski/agency-agents
:::

:::check
claim: "Open one. It says, you remember successful patterns."
verdict: Confirmed
found: The Frontend Developer file has a section called Your Identity and Memory, and its memory line begins "You remember successful UI patterns". 262 of the 284 files have an Identity and Memory section like it.
source: Frontend Developer agent file | https://github.com/msitarzewski/agency-agents/blob/main/engineering/engineering-frontend-developer.md
:::

:::check
claim: "But nothing in that file saves a memory. It's a good prompt, with a job title."
verdict: Mostly
found: Nothing in the file stores anything. It does not use Claude Code's memory setting, and nor does any other agent file in the repo. But two things soften the line. In Claude Code, an agent with no tools line inherits every tool, so these agents can read, write and run code, not just talk. And the repo ships an optional memory add-on, which works once you add a memory server of your own.
source: Claude Code subagent docs and the repo's memory integration | https://code.claude.com/docs/en/sub-agents
:::

:::check
claim: "First, it asks what you actually want. Then it writes the plan to a file."
verdict: Confirmed
found: Superpowers' brainstorming skill runs before any code and draws out intent through questions. Its writing-plans skill saves the plan to a dated Markdown file, with exact file paths and checks for every task.
source: Superpowers README and skills | https://github.com/obra/superpowers
:::

:::check
claim: "A fresh agent builds each task. A second one checks it. If it fails, it goes back."
verdict: Confirmed
found: Subagent-driven development dispatches a fresh implementer for each task and a reviewer for spec and quality after it. A failure enters a fix loop of up to five rounds before the lead agent has to make a written ruling. Superpowers also offers a cheaper mode that does every task in one session with one review at the end.
source: subagent-driven-development skill | https://github.com/obra/superpowers/tree/main/skills/subagent-driven-development
:::

:::check
claim: "And code written before its test? Deleted."
verdict: Confirmed
found: The test-driven-development skill's own rule reads "Write code before the test? Delete it. Start over."
source: test-driven-development skill | https://github.com/obra/superpowers/tree/main/skills/test-driven-development
:::

## What the Reel leaves out

**It is our own video.** It promotes our free prompt pack. Nobody paid us, and we are not affiliated with either repo.

**agency-agents is not trying to be Superpowers.** It is a library of roles, and it says so. It has workflow examples, runbooks that list which agents to use for a startup MVP, and a Reality Checker agent whose whole job is to doubt the others. You can build a checking loop out of its agents. You just have to build it.

**Superpowers costs more to run.** A fresh agent and a reviewer for every task costs a fresh context each time, as its own docs say. For smaller jobs it offers an inline mode that its README calls the cheapest.

**Our storyboard prompt is a starting point, not a tested product.** The prompt we send people who comment PROMPT describes the storyboard editor we built for our own videos. We tested the first prompt in our pack from an empty folder. We have not yet run the storyboard prompt from scratch, so expect to steer it.

## Our read

The Reel is fair. agency-agents is worth reading and worth copying from, especially if you have never written an agent prompt. But dropping 284 personas into a folder does not give you a team. What makes agents dependable is the part around them: a plan written down, a second pass on every piece of work, and a rule for what happens when it fails. Superpowers is a good model of that part.

Our prompts are free at [our prompts page](https://bilalhussainx.github.io/clipradar/brief/prompts/). The repos are at [github.com/msitarzewski/agency-agents](https://github.com/msitarzewski/agency-agents) and [github.com/obra/superpowers](https://github.com/obra/superpowers).
