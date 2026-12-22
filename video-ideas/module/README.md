# Trend-to-video steps for the cave film editor

Seven steps at the top of the Ideas page: Trending, Ideas, Newer version, Hook, Narrative, Engagement, Storyboard.
"Do it all" runs every step; each step can also be run and changed by hand. The person only presses "Send to storyboard" at the end.

## Lines to add to the page

Copy `ideas.js`, `plan-check.js` (imported by `ideas.js` as `./plan-check.js`) and `ideas.css` next to `index.html`.

```html
<link rel="stylesheet" href="ideas.css">
<div id="trendflow"></div>   <!-- first thing inside the Ideas page -->
```

```js
import { mount } from './ideas.js';
const flow = mount(document.querySelector('#trendflow'), window.CaveEditor);
// call flow.show() each time the Ideas page is opened, to read new trends
```

`window.CaveEditor` needs `db`, `ask(input, options)`, `templates`, `importPlan(plan)`, `openFilm(id)` and `say(text, isError)`.

## Capability to declare

Change `sample: {}` to `sample: { webSearch: true }`. The fact check and "Search the web for newer ones" need it.
Without it the steps still run on the facts already stored with a trend, and the page says that search is not available.

## Collections (this module writes to no other)

| Path | Written by | Sample |
|---|---|---|
| `playbook/main` | a Claude session | `../playbook.json` |
| `trends/<id>` | a Claude session, or web search in the page | `{"id":"ai-wedding","name":"...","why":"...","numbers":"842,700 views on one TikTok","already":"what everyone posts","gap":"what is missing","platforms":["tiktok"],"url":"https://...","signal":91,"seen":"2026-12-22","source":"scraped","examples":[{"platform":"tiktok","title":"...","url":"https://...","views":842700,"per_hour":49000,"shares_per_1k":13}],"facts":[{"text":"...","quote":"exact words","title":"Reuters","url":"https://...","kind":"fact"}],"made":1797906721000}` |
| `ideas/<id>` | the page | saved progress of one run through the steps, so it can be reopened |
| `plans/<id>` | the page, or a Claude session | the shape in `plan-format.md`, with status `idea` |

## What keeps the plans honest

- A second reader with its own prompt scores the ideas; the writer does not score its own.
- A fact whose link did not come back from the search is dropped, and the page says how many were.
- `plan-check.js` checks the shot list (lengths, template fields, sources, narration speed) and sends faults back to be fixed, up to three tries. A plan that still fails cannot be sent to the storyboard.
- `node check-plan.mjs plan.json [facts.json]` runs the same check from a terminal.
