# Clip picks

A daily list, made on GitHub's machines with the laptop off, of:

1. paid Content Rewards campaigns that suit our viewer, checked on each campaign's live page (open, budget left, views needed before anything is paid);
2. YouTube videos rising this week on that viewer's topics, by views per hour. These steer topics only: we have no rights to the footage.

The viewer is a millennial in a 9-to-5 with little free time. Edit `config.json` to change the viewer's topics, what to skip, or the limits.

- Read `out/latest.json` (for scripts) or `out/latest.md` (for people).
- The score is a hand-set ranking by topic, pay, budget and age. It does not predict views.
- "Worth to us per clip" is what one approved clip would have earned on average, using the views our own clips reached (`our_views.json`), the rate, the cap and the smallest payout. Refresh that file after each growth review.
- `known.json` holds campaigns whose rules we have read. One marked `"fits": false` is never picked again; one marked `true` is moved up. Add a line whenever a brief is read: many campaigns only show their audience country rule after joining.
- It never joins, posts or submits. Campaign briefs are hidden until joined, so read the rules before cutting.
- Try it without network: `python clip-picks/pick.py --offline`.
