# Outlier desk

A content research desk for one creator, coach or small brand. It finds short videos that beat **their own
creator's** normal, lets the client approve them, writes hooks and a script in the client's voice, and learns
from what the client's posts did.

| File | What it does |
|---|---|
| `desks/<id>.yaml` | One niche: audience, language, claim rules, accounts to watch |
| `desk.py` | Collects the newest videos and compares each with the median of the same account's other settled videos |
| `learn.py` | Scores each choice (hook, length, wording), refuses to judge small samples, and tests itself on newer videos |
| `own_posts.py` | Runs the learning step on our own clips |
| `page/` | The client's page: board, scripts, results, voice. `page/build.py` copies the results in |
| `out/` | Results of the last run |

Run: change `poke` and push. Flags go in `poke`, one a line: a desk id, or `--only=youtube`. No schedule on purpose.
Tests: `python -m pytest outlier-desk -q` and `node outlier-desk/page/test_page.mjs`.

**What counts as normal.** At least 8 videos that are 3 days old or more, none of them pinned or shared with another
account. YouTube's Shorts tab shows no dates, so its 4 newest are left out instead. Accounts whose normal is under
`min_typical_views` are dropped: on the first run they were impostors and sleeping accounts.

**Cost.** Two desks with 8 to 14 accounts each cost $0.56 of Apify credit on December 27, 2026, mostly TikTok rows
and Instagram transcripts. Collection stops at the monthly limit in `video-ideas/config.yaml`.

**What the learning step has shown so far.** On our own 147 posts, and on both demo niches, its guesses about newer
videos were not reliably better than chance. Wording and length alone do not predict a hit. Treat its lessons as a
record of what a client's own posts did, never as a promise.

This repository is public: no client names, client data or unpublished scripts in it.
