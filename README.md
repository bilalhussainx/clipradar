# ClipRadar

Every live paid clipping campaign, ranked by what is actually left for you: pay per 1K views, budget left per clipper, freshness and runway. Refreshed every 30 minutes by GitHub Actions and published to GitHub Pages.

- `scraper/scrape.py` pulls public campaign pages into `data/campaigns.json`
- `scraper/build.py` ranks them and builds the site
- `scraper/alerts.py` sends Telegram alerts (Pro: instant, free: daily top 5)
- `scraper/social.py` writes daily post drafts to `data/social/`
- `scraper/stripe_sync.py` gives Stripe subscribers access to the Pro channel

**Live:** https://bilalhussainx.github.io/clipradar/

## How it works

```
GitHub Actions (about every 30 minutes)
  scrape.py -> data/*.json -> build.py -> static site on GitHub Pages
                                      -> alerts.py -> Telegram
```

The scraper uses only the Python standard library. The free board shows campaigns once they are a few hours old (6 by default); newer ones appear as locked rows.

## Run it locally

```bash
python scraper/scrape.py   # refresh data/campaigns.json
python scraper/build.py    # build the static site into site/
```

Independent project, not affiliated with Content Rewards or Whop.

## Big Ideas Brief (blog)

`scraper/blog.py` builds the blog at `/brief/` from `blog/posts/*.md` (JSON front matter plus a small Markdown subset; format is documented at the top of the script). It runs at the end of `build.py`, writes an RSS feed at `/brief/feed.xml` and adds the pages to the sitemap. To publish a post, add a file to `blog/posts/` on `main`; the next radar run deploys it. The newsletter form is set in `blog/config.json` (`newsletter.url` or `newsletter.embed_url`).

## Author

Bilal Hussain, full-stack and AI engineer, Toronto. [bilalhussain.dev](https://bilalhussain.dev) | [Upwork](https://www.upwork.com/freelancers/~014bd51899f5fff4db)
