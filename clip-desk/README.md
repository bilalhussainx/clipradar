# clip-desk

Sorts the clips sent to a paid clipping campaign, so a person decides on a short list instead of a pile.

Brands on Content Rewards have 7 days to decide on every clip, and nothing is approved on its own. For each clip, clip-desk:

1. checks the written rules: platform, dates, and required caption text, handles and disclosure;
2. looks for signs of bought views: too few likes, a jump far above the account's usual views, views that drop or grow without likes;
3. works out the pay from the rate, the smallest payout and the cap;
4. suggests **approve**, **reject**, **flag**, **check** or **wait**, with the reason in words that can go to the clipper.

It never approves, rejects or pays by itself. Signs of bought views never lead to "reject", only to "check" or "flag": a clip that takes off for real can look the same.

```
python clip-desk/desk.py fetch  --urls urls.txt --name brand-x --out clips.json     # needs APIFY_TOKEN, about $0.004 a clip
python clip-desk/desk.py review --campaign campaigns/brand-x.json --clips clips.json --out out/brand-x
python clip-desk/desk.py learn  --queue out/brand-x.json --decisions decisions.csv --log log.jsonl
```

`learn` compares suggestions with what the person decided (`url,decision`). Rewrite a rule that keeps being overruled.

- A campaign file looks like `campaigns/sample.json`. `sample/` is a run on 8 of our own clips.
- `fetch` reads only the title of a YouTube video, so missing caption text there means "check", not "reject".
- The like rate and jump limits at the top of `desk.py` are starting guesses. They have not been tested on clips known to have bought views.
- `leads.py` ranks brands and agencies by clips to review and money left. Keep that list, and all client data, out of this public repository.
- Do not review a campaign we also send clips to.

Tests: `python -m pytest clip-desk/tests`
