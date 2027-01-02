#!/usr/bin/env python3
"""Deliver paid Funder Prospect Reports (runs in GitHub Actions, funders-deliver.yml).

  deliver.py --session cs_... --livemode true|false   one order, started by the Stripe webhook in the Worker
  deliver.py --sweep                                  safety net: every paid session of the payment link
  deliver.py --migrate <rid>                          copy an old report from site/r/<rid>/ into private storage
  deliver.py --alert "<text>"                         email an alert to ALERT_TO

Reports and orders are stored only in the Worker's private KV (PUT /funders/_api/...), authenticated with this
job's GitHub OIDC token. Nothing about a buyer is written to the repo or printed to the (public) job log: the log
shows report ids and statuses only.

Env: STRIPE_KEY (live), STRIPE_TEST_KEY (test mode), WORKER_BASE, SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS,
MAIL_FROM, ALERT_TO. Test hooks: STRIPE_API_BASE, OIDC_TOKEN (skip the Actions token request)."""
import argparse, base64, json, os, smtplib, ssl, sys, urllib.error, urllib.parse, urllib.request
from email.message import EmailMessage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, report

PLINK = os.environ.get("STRIPE_FUNDERS_LINK", "plink_1Uh2DLCvx3JX9BYYIKEG832d")
WORKER = os.environ.get("WORKER_BASE", "https://bilalhussain.dev/funders").rstrip("/")
STRIPE_API = os.environ.get("STRIPE_API_BASE", "https://api.stripe.com").rstrip("/")
PUBLIC = "https://bilalhussain.dev/funders"


def log(*a):
    print("deliver:", *a, flush=True)


# ---------- Stripe ----------
def stripe_get(path, params, live):
    key = os.environ.get("STRIPE_KEY" if live else "STRIPE_TEST_KEY")
    if not key:
        raise RuntimeError(f"{'STRIPE_KEY' if live else 'STRIPE_TEST_KEY'} not set")
    url = f"{STRIPE_API}/v1/{path}?" + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, headers={"Authorization": "Basic " + base64.b64encode(f"{key}:".encode()).decode()})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


# ---------- Worker private API ----------
_tok = None


def oidc():
    global _tok
    if _tok:
        return _tok
    if os.environ.get("OIDC_TOKEN"):
        _tok = os.environ["OIDC_TOKEN"]
        return _tok
    u, t = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"), os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
    if not u:
        raise RuntimeError("no OIDC token available (workflow needs permissions: id-token: write)")
    req = urllib.request.Request(u + "&audience=funders-worker", headers={"Authorization": "Bearer " + t})
    with urllib.request.urlopen(req, timeout=30) as r:
        _tok = json.load(r)["value"]
    return _tok


def api(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{WORKER}/_api/{path}", data=data, method=method,
                                 headers={"Authorization": "Bearer " + oidc(), "Content-Type": "application/json", "User-Agent": "funders-deliver"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise RuntimeError(f"worker {method} {path}: HTTP {e.code}")


def patch(rid, **kw):
    return api("POST", "order", {"rid": rid, "patch": kw})


# ---------- email ----------
def send(to, subject, text):
    host = os.environ.get("SMTP_HOST")
    if not host:
        raise RuntimeError("SMTP_HOST not set, cannot email")
    m = EmailMessage()
    m["From"] = os.environ.get("MAIL_FROM") or "Funder Finder Canada <collaboration@bilalhussain.dev>"
    m["To"] = to
    m["Subject"] = subject
    m.set_content(text)
    port = int(os.environ.get("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=30) as s:
        if os.environ.get("SMTP_STARTTLS", "1") != "0":
            s.starttls(context=ssl.create_default_context())
        if os.environ.get("SMTP_USER"):
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        s.send_message(m)


def alert(text):
    to = os.environ.get("ALERT_TO")
    if not to:
        raise RuntimeError("ALERT_TO not set")
    send(to, "[Funder Finder] order needs attention", text + "\n\nOrders: Cloudflare > Workers > KV > FUNDERS (keys order:<id>)\n")


BUYER_OK = """Hello,

Thank you for ordering a Funder Prospect Report. Your report is ready:

{url}

The spreadsheet version is here: {url}report.csv

Keep this email: the link is private to you and does not expire. If the charity in the report is not yours,
or you have a question, just reply to this email.

Funder Finder Canada
https://bilalhussain.dev/funders/
"""
BUYER_MANUAL = """Hello,

Thank you for ordering a Funder Prospect Report. We could not match the charity name you entered to a registered
charity automatically, so we are matching it by hand. You will get your report by email within 24 hours.

If you reply with your charity's 9-digit CRA registration number, it will be faster.

Your report will appear here when it is ready: {url}

Funder Finder Canada
"""


# ---------- one order ----------
_ix = None


def index():
    global _ix
    if _ix is None:
        ch, gifts, dirs = lib.load()
        _ix = lib.Index(ch, gifts, dirs)
    return _ix


def deliver(session_id, live, bn_override=""):
    rid = report.rid_for(session_id)
    order = api("GET", f"order?rid={rid}") or {}
    if order.get("status") in ("delivered", "unmatched") and order.get("emailed") and not bn_override:
        log(rid, "already done, skipping")
        return "duplicate"
    s = stripe_get(f"checkout/sessions/{session_id}", {}, live)
    if s.get("payment_link") != PLINK and live:
        log(rid, "not a Funder Finder session, skipping")
        return "ignored"
    if s.get("payment_status") != "paid":
        log(rid, "not paid, skipping")
        return "unpaid"
    patch(rid, status="building", session_id=session_id, live=live)
    fields = {}
    for cf in s.get("custom_fields", []):
        fields[cf["key"].lower()] = (cf.get("text") or {}).get("value") or ""
    name = next((v for k, v in fields.items() if "charity" in k or "bn" in k), "") or next(iter(fields.values()), "")
    city = next((v for k, v in fields.items() if "city" in k), "")
    email = (s.get("customer_details") or {}).get("email") or s.get("customer_email")
    url = f"{PUBLIC}/r/{rid}/"
    ix = index()
    bn = bn_override if bn_override in ix.ch else report.resolve(ix, name, city)
    if bn_override and order.get("status") == "unmatched":
        order["emailed"] = False  # hand-matched: send the real report this time
    if bn:
        html, csv_text, n = report.build(ix, bn, rid, write=False)
        api("PUT", "report", {"rid": rid, "html": html, "csv": csv_text})
        status, body = "delivered", BUYER_OK.format(url=url)
        log(rid, "report stored,", n, "funders")
    else:
        from shell import page
        html = page("Your report is being matched by hand", "Private.",
                    "<h1>We're matching your charity by hand</h1><div class='card'><p>We couldn't match the name you entered to a registered "
                    "charity automatically. We'll find it and email your report within 24 hours. You can also reply to your receipt "
                    "with your 9-digit registration number.</p></div>", f"r/{rid}/").replace(
                    '<link rel="canonical"', '<meta name="robots" content="noindex,nofollow"><link rel="canonical"')
        api("PUT", "report", {"rid": rid, "html": html})
        status, body = "unmatched", BUYER_MANUAL.format(url=url)
        log(rid, "no charity match, hand-matching page stored")
    patch(rid, status=status, bn=bn or "")
    if order.get("emailed"):
        log(rid, "buyer already emailed")
    elif email:
        send(email, "Your Funder Prospect Report" if bn else "Your Funder Prospect Report: matching by hand", body)
        patch(rid, emailed=True)
        log(rid, "buyer emailed")
    else:
        alert(f"Order {rid}: no buyer email on the Stripe session, report at {url} but nobody was told.")
    if not bn:
        alert(f"Order {rid} ({'live' if live else 'TEST'}): the charity name could not be matched.\n"
              f"Stripe session: {session_id}\nFind the charity's BN, then run the funders-deliver workflow by hand with\n"
              f"session_id={session_id} and bn=<9 digits>, or reply to the buyer.")
    return status


def sweep():
    """Catch anything the webhook missed: every paid live session of the payment link without a finished order."""
    if not os.environ.get("STRIPE_KEY"):
        log("STRIPE_KEY not set, sweep skipped")
        return
    params, done = {"payment_link": PLINK, "status": "complete", "limit": 100}, 0
    while True:
        page = stripe_get("checkout/sessions", params, True)
        for s in page["data"]:
            if s.get("payment_status") != "paid":
                continue
            o = api("GET", f"order?rid={report.rid_for(s['id'])}") or {}
            if o.get("status") in ("delivered", "unmatched") and (o.get("emailed") or o.get("legacy")):
                continue
            deliver(s["id"], True)
            done += 1
        if not page.get("has_more"):
            break
        params["starting_after"] = page["data"][-1]["id"]
    log("sweep finished,", done, "orders processed")


def migrate(rid):
    """Move a report that was delivered into the public repo before this change into private storage.
    Marks it legacy so the sweep never emails that buyer."""
    d = os.path.join(lib.SITE, "r", rid)
    html = open(os.path.join(d, "index.html"), encoding="utf-8").read()
    csvp = os.path.join(d, "report.csv")
    api("PUT", "report", {"rid": rid, "html": html, "csv": open(csvp, encoding="utf-8").read() if os.path.exists(csvp) else None})
    patch(rid, status="delivered", legacy=True)
    log(rid, "migrated to private storage")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--session")
    a.add_argument("--livemode", default="true")
    a.add_argument("--bn", default="", help="9-digit BN to use when the buyer's name could not be matched")
    a.add_argument("--sweep", action="store_true")
    a.add_argument("--migrate")
    a.add_argument("--alert")
    o = a.parse_args()
    try:
        if o.alert:
            alert(o.alert)
        elif o.session:
            deliver(o.session, o.livemode.lower() == "true", (o.bn or "").replace(" ", "")[:9])
        elif o.migrate:
            migrate(o.migrate)
        else:
            sweep()
    except Exception as e:
        log("FAILED:", type(e).__name__, str(e)[:200])
        rid = report.rid_for(o.session) if o.session else ""
        try:
            if rid:
                patch(rid, status="failed", last_error=f"{type(e).__name__}: {str(e)[:200]}")
            alert(f"Delivery failed{' for order ' + rid if rid else ''}: {type(e).__name__}: {e}\n"
                  f"Job log: {os.environ.get('GITHUB_SERVER_URL', '')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}")
        except Exception as e2:
            log("alert also failed:", type(e2).__name__)
        sys.exit(1)


if __name__ == "__main__":
    main()
