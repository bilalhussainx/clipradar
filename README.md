# ClipRadar

Every live paid clipping campaign, ranked by what is actually left for you: pay per 1K views, budget left per clipper, freshness and runway. Refreshed every 30 minutes by GitHub Actions and published to GitHub Pages.

- `scraper/scrape.py` pulls public campaign pages into `data/campaigns.json`
- `scraper/build.py` ranks them and builds the site
- `scraper/alerts.py` sends Telegram alerts (Pro: instant, free: daily top 5)
- `scraper/social.py` writes daily post drafts to `data/social/`
- `scraper/stripe_sync.py` gives Stripe subscribers access to the Pro channel

Independent project, not affiliated with Content Rewards or Whop.
