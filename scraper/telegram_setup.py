#!/usr/bin/env python3
"""Read the bot's Telegram updates once per run.

- Finds the channels the bot was made admin of ("ClipRadar Pro" = title contains "pro", else free).
- Creates the Pro channel's join-request invite link once.
- Queues join requests for stripe_sync.py.
Public, non-secret results (chat ids, invite link) go to data/telegram.json; join requests go to state/pro.json
(Actions cache, never committed).
"""
import json, os, sys, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TG = os.environ.get("TELEGRAM_BOT_TOKEN")
PUB_P = os.path.join(ROOT, "data", "telegram.json")
STATE_P = os.path.join(ROOT, "state", "pro.json")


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


def main():
    if not TG:
        print("telegram_setup: no token, skipping")
        return
    os.makedirs(os.path.dirname(STATE_P), exist_ok=True)
    pub = json.load(open(PUB_P)) if os.path.exists(PUB_P) else {}
    st = json.load(open(STATE_P)) if os.path.exists(STATE_P) else {}
    st.setdefault("offset", 0); st.setdefault("pending", {}); st.setdefault("members", {})

    ups = tg("getUpdates", offset=st["offset"], timeout=0,
             allowed_updates=["my_chat_member", "chat_join_request", "channel_post", "message"]).get("result", [])
    for u in ups:
        st["offset"] = u["update_id"] + 1
        mcm = u.get("my_chat_member")
        if mcm and mcm["chat"].get("type") in ("channel", "supergroup", "group"):
            chat, status = mcm["chat"], mcm["new_chat_member"]["status"]
            key = "pro_chat_id" if "pro" in (chat.get("title") or "").lower() else "free_chat_id"
            print(f"bot status in {chat.get('type')} '{chat.get('title')}': {status}")
            if status in ("administrator", "member"):
                pub[key] = chat["id"]
                if key == "free_chat_id" and chat.get("username"):
                    pub["free_url"] = f"https://t.me/{chat['username']}"
                print(f"bot is admin of {key}: {chat.get('title')}")
        msg = u.get("message") or {}
        if msg.get("chat", {}).get("type") in ("group", "supergroup") and msg.get("migrate_to_chat_id"):
            old = msg["chat"]["id"]
            for k in ("pro_chat_id", "free_chat_id"):
                if pub.get(k) == old:
                    pub[k] = msg["migrate_to_chat_id"]
        cp = u.get("channel_post")
        if cp and "pro" not in (cp["chat"].get("title") or "").lower() and "free_chat_id" not in pub:
            pub["free_chat_id"] = cp["chat"]["id"]
        jr = u.get("chat_join_request")
        if jr and str(jr["chat"]["id"]) == str(pub.get("pro_chat_id")):
            user = (jr["from"].get("username") or "").lower()
            st["pending"][user] = jr["from"]["id"]

    if pub.get("pro_chat_id") and not pub.get("pro_join_url"):
        try:
            link = tg("createChatInviteLink", chat_id=pub["pro_chat_id"], name="ClipRadar Pro", creates_join_request=True)
            pub["pro_join_url"] = link["result"]["invite_link"]
            print("created Pro join-request link")
        except Exception as e:  # noqa: BLE001
            print(f"invite link failed: {e}", file=sys.stderr)
    if pub.get("free_chat_id") and not pub.get("free_url"):
        try:
            link = tg("createChatInviteLink", chat_id=pub["free_chat_id"], name="ClipRadar site")
            pub["free_url"] = link["result"]["invite_link"]
        except Exception as e:  # noqa: BLE001
            print(f"free invite link failed: {e}", file=sys.stderr)

    os.makedirs(os.path.dirname(PUB_P), exist_ok=True)
    json.dump(pub, open(PUB_P, "w"), indent=1)
    json.dump(st, open(STATE_P, "w"))
    print(f"telegram_setup: {len(ups)} updates, found: {sorted(k for k in pub)}")


if __name__ == "__main__":
    main()
