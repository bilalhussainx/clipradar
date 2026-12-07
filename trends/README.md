# Trend research and traffic monetization workflows

Two repeatable research workflows for all side hustles, run by `.github/workflows/trend-research.yml`
(GitHub Actions, because it can reach Google, YouTube, Reddit and news sites; every fetch uses Scrapling).

1. **Trend board** (`trends/`): Google Trends "Trending now" for US/CA/GB/AU, Google autocomplete questions,
   latest uploads and views of 20 big creators, Reddit, Hacker News, Wikipedia most-read, Google News volume
   for standing first-world crisis themes, TikTok Creative Center hashtags. `score.py` ranks topics for
   Big Ideas Clips and grades the evidence pages with Scrapling (domain tier, substance, freshness, citations).
   Output: `trends/out/<date>/report.md`, `topics.json`, history in `trends/out/sources.csv`.
2. **Monetization ranking** (`monetization/`): `options.yaml` holds every way to earn from views/traffic with
   sourced numbers and 0-5 scores; `check.py` re-reads each official/evidence page, flags changes, re-ranks.
   Output: `monetization/ranking.md`.

Run: push any change under `trends/` (for example `date > trends/poke`). A daily scheduled Claude session
does that, reads the outputs, writes a brief to `/mnt/project-files/trend-research/` and re-scores changed options.
Edit `trends/config.yaml` to change countries, creators, seed questions or crisis themes.
