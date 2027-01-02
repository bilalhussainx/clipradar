# AI Visibility Report

Free lookup: which websites link to a local business's competitors but not to it. Paid report: up to 100 of them, ranked.
12 trades across Canada, at https://bilalhussain.dev/ai-visibility/. $49 CAD once.

## How it runs

The Cloudflare Worker `ai-visibility` (route `bilalhussain.dev/ai-visibility*`) serves `site/` from one pinned commit of this repo.
The buy button passes the chosen business to Stripe as `client_reference_id`. After paying, Stripe sends the buyer to `/report/?s=<checkout id>`, and the page builds the report in the browser.
Optional Worker secret `STRIPE_KEY` (restricted key, Checkout Sessions: read): with it, only a paid order opens a report.

To publish: rebuild, commit, push, then `node deploy/bundle.mjs $(git rev-parse HEAD) plink_1UtJi8Cvx3JX9BYYM3i4bZsE` and paste the output into the Worker's editor.
To fix one order by hand, open `/report/?s=<checkout id>&b=<trade>_<domain with _ for dots>` and send that link.

## Rebuild the data (about 10 minutes, 8 GB of disk, no API keys)

    pip install pyarrow fsspec aiohttp protego tldextract warcio numpy; D=/tmp/av; mkdir -p $D
    python pipeline/places.py $D/places.jsonl
    G=https://data.commoncrawl.org/projects/hyperlinkgraph/cc-main-2026-oct-nov-dec/domain/cc-main-2026-oct-nov-dec-domain
    curl -sf $G-vertices.txt.gz -o $D/v.gz; curl -sf $G-edges.txt.gz -o $D/e.gz
    python pipeline/graph.py match $D
    gcc -O3 -o $D/edges pipeline/edges.c
    gzip -dc $D/e.gz | $D/edges $(cat $D/n.txt) $D/targets.txt $D/deg.bin > $D/hits.tsv
    python pipeline/graph.py load $D
    python pipeline/gaps.py $D $D/out
    python pipeline/titles.py need.txt $D/titles.json CC-MAIN-2026-51   # one linking domain per line
    node deploy/build.mjs $D/out $D/titles.json site https://buy.stripe.com/8x25kC34o7eN0a70WW6oo09
    node deploy/make-report.mjs site lawyers example.ca report/         # one report as files

`titles.py` needs the crawl's `cluster.idx` saved as `/tmp/CC-MAIN-2026-51.idx`. Common Crawl answers 403 when asked too fast: wait, then continue.

## What we tested and dropped

"Your site blocks AI search" as the product. `pipeline/cc.py` read archived copies of a random sample of 1,500 businesses:
643 had a readable robots.txt, and none of them blocked ChatGPT's search crawler. It stays as one small check in the report
(`deploy/check.js`). Firewall blocks can't be seen this way.

## Limits

- A mention without a link is not counted. Google, Yelp and Facebook are missing.
- About a quarter of the businesses have no links in the data at all.
- Some map listings carry the wrong website.
- Website types are guesses from titles.

Tests: `python -m pytest tests` and `node --test tests/*.mjs`
