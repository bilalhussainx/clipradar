#!/usr/bin/env python3
"""Deliver paid Funder Prospect Reports.
Reads completed Stripe Checkout Sessions of the report Payment Link, builds each new report at
site/r/<sha256(session)[:24]>/ (the address the buyer's thank-you page polls), and appends the order to
orders/log.csv (no emails or names of people: the repo is public). Env: STRIPE_KEY, STRIPE_FUNDERS_LINK."""
import base64, csv, datetime, json, os, sys, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, report

SK = os.environ.get("STRIPE_KEY")
PLINK = os.environ.get("STRIPE_FUNDERS_LINK", "plink_1Uh2DLCvx3JX9BYYIKEG832d")
LOG = os.path.join(lib.ROOT, "orders", "log.csv")


def stripe(path, params):
    url = f"https://api.stripe.com/v1/{path}?" + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, headers={"Authorization": "Basic " + base64.b64encode(f"{SK}:".encode()).decode()})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def private_status(rid):
    try:
        req = urllib.request.Request(f"https://bilalhussain.dev/funders/r/{rid}/", headers={"user-agent": "funders-deliver"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def main():
    if not SK:
        print("deliver: STRIPE_KEY not set, skipping")
        return
    sessions, params = [], {"payment_link": PLINK, "status": "complete", "limit": 100}
    while True:
        page = stripe("checkout/sessions", params)
        sessions += page["data"]
        if not page.get("has_more"):
            break
        params["starting_after"] = page["data"][-1]["id"]
    paid = [s for s in sessions if s.get("payment_status") == "paid"]
    # Reports are now private (served by the Worker from Cloudflare KV), never committed here.
    # Until the new delivery workflow is merged to main, this job only checks that every paid order
    # has a private report, and fails loudly (GitHub emails the owner) if one is missing.
    todo = [s for s in paid if private_status(report.rid_for(s["id"])) != 200]
    print("paid sessions", len(paid), "waiting", len(todo))
    if todo:
        print("deliver: a paid order has no report yet; run the new delivery workflow. Report ids:", " ".join(report.rid_for(s["id"]) for s in todo))
        sys.exit(1)
    return
    ch, gifts, dirs = lib.load()
    ix = lib.Index(ch, gifts, dirs)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "report_id", "charity_bn", "charity", "status"])
        for s in todo:
            rid = report.rid_for(s["id"])
            fields = {}
            for cf in s.get("custom_fields", []):
                fields[cf["key"].lower()] = (cf.get("text") or {}).get("value") or ""
            name = next((v for k, v in fields.items() if "charity" in k or "bn" in k), "") or next(iter(fields.values()), "")
            city = next((v for k, v in fields.items() if "city" in k), "")
            bn = report.resolve(ix, name, city)
            day = datetime.datetime.utcfromtimestamp(s["created"]).strftime("%Y-%m-%d")
            if bn:
                report.build(ix, bn, rid)
                w.writerow([day, rid, bn, ch[bn]["name"], "delivered"])
                print("built", rid, ch[bn]["name"])
            else:
                out = os.path.join(lib.SITE, "r", rid)
                os.makedirs(out, exist_ok=True)
                from shell import page
                open(os.path.join(out, "index.html"), "w").write(page("Your report is being matched by hand", "Private.",
                    "<h1>We're matching your charity by hand</h1><div class='card'><p>We couldn't match the name you entered to a registered charity automatically. "
                    "We'll find it and email your report within 24 hours. You can also reply to your receipt with your 9-digit registration number.</p></div>", f"r/{rid}/").replace(
                    '<link rel="canonical"', '<meta name="robots" content="noindex,nofollow"><link rel="canonical"'))
                w.writerow([day, rid, "", "", "needs-manual-match"])
                print("unmatched", rid)


if __name__ == "__main__":
    main()
