#!/usr/bin/env python3
"""Give paying Stripe customers access to the Pro Telegram channel, and remove them when they cancel.

Flow: buyer pays through the Stripe Payment Link, which asks for their Telegram username (custom field
key "telegram"). After paying they land on /pro-welcome.html with the channel's join-request link.
Every run this script approves join requests whose username matches a paid, active subscription,
and kicks members whose subscription ended.

Env: STRIPE_KEY (restricted key: read Checkout Sessions + Subscriptions), STRIPE_PAYMENT_LINK_ID (plink_...),
TELEGRAM_BOT_TOKEN, PRO_CHAT_ID. State (usernames -> ids) lives in state/ which is kept in the
Actions cache, never committed, because the repo is public.
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_P = os.path.join(ROOT, "state", "pro.json")
SK, PLINK = os.environ.get("STRIPE_KEY"), os.environ.get("STRIPE_PAYMENT_LINK_ID")
TG = os.environ.get("TELEGRAM_BOT_TOKEN")
_pub = os.path.join(ROOT, "data", "telegram.json")
CHAT = os.environ.get("PRO_CHAT_ID") or (json.load(open(_pub)).get("pro_chat_id") if os.path.exists(_pub) else None)


def stripe(path, params=None):
    url = f"https://api.stripe.com/v1/{path}?" + urllib.parse.urlencode(params or {}, doseq=True)
    req = urllib.request.Request(url, headers={"Authorization": "Basic " + base64.b64encode(f"{SK}:".encode()).decode()})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def tg(method, **params):
    def enc(v):
        if isinstance(v, bool):
            return "true" if v else "false"
        return json.dumps(v) if isinstance(v, (list, dict)) else v
    body = urllib.parse.urlencode({k: enc(v) for k, v in params.items()}).encode()
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{TG}/{method}", body, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:  # surface Telegram's reason, e.g. "not enough rights"
        raise RuntimeError(f"{method}: {e.code} {e.read().decode('utf-8', 'replace')[:300]}") from None


def norm(u):
    return (u or "").strip().lstrip("@").lower()


def main():
    if SK and PLINK:
        try:
            n = len(stripe("checkout/sessions", {"payment_link": PLINK, "limit": 1})["data"])
            print(f"stripe key OK (read access works, {n} session(s) on the first page)")
        except Exception as e:  # noqa: BLE001
            print(f"stripe key check failed: {e}")
    if not all([SK, PLINK, TG, CHAT]):
        print("stripe_sync: not configured, skipping")
        return
    os.makedirs(os.path.dirname(STATE_P), exist_ok=True)
    st = json.load(open(STATE_P)) if os.path.exists(STATE_P) else {}
    st.setdefault("offset", 0); st.setdefault("pending", {}); st.setdefault("members", {})

    # 1. who has paid: completed checkout sessions from our payment link, subscription still active
    active = {}
    params = {"payment_link": PLINK, "status": "complete", "limit": 100, "expand[]": ["data.subscription"]}
    while True:
        page = stripe("checkout/sessions", params)
        for s in page["data"]:
            fields = {f["key"]: (f.get("text") or {}).get("value") for f in s.get("custom_fields", [])}
            user = norm(next((v for k, v in fields.items() if "telegram" in k.lower()), None))
            sub = s.get("subscription") or {}
            status = sub.get("status") if isinstance(sub, dict) else "active"
            if user and status in ("active", "trialing", "past_due"):
                active[user] = s["id"]
        if not page.get("has_more"):
            break
        params["starting_after"] = page["data"][-1]["id"]

    # 2. join requests were queued in state by telegram_setup.py

    # 3. approve paid requests
    for user, uid in list(st["pending"].items()):
        if user in active:
            try:
                tg("approveChatJoinRequest", chat_id=CHAT, user_id=uid)
                st["members"][user] = uid
                print(f"approved a member")
            except Exception as e:  # noqa: BLE001
                print(f"approve failed: {e}", file=sys.stderr)
            st["pending"].pop(user)

    # 4. remove members whose subscription ended
    for user, uid in list(st["members"].items()):
        if user not in active:
            try:
                tg("banChatMember", chat_id=CHAT, user_id=uid, until_date=int(time.time()) + 60)
                print("removed an expired member")
            except Exception as e:  # noqa: BLE001
                print(f"remove failed: {e}", file=sys.stderr)
            st["members"].pop(user)

    json.dump(st, open(STATE_P, "w"))
    print(f"stripe_sync: {len(active)} paid, {len(st['members'])} members, {len(st['pending'])} pending")


if __name__ == "__main__":
    main()
