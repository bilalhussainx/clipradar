#!/usr/bin/env python3
"""Telegram alerts. Pro channel: every new campaign, instantly. Free channel: daily top-5 digest.

Env: TELEGRAM_BOT_TOKEN, PRO_CHAT_ID, FREE_CHAT_ID, CLIPRADAR_PRO_URL, CLIPRADAR_SITE_URL.
Missing env = dry run (prints messages). State in data/alerted.json so nothing is sent twice.
"""
import json, os, sys, urllib.parse, urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
_pub_p = os.path.join(DATA, "telegram.json")
_pub = json.load(open(_pub_p)) if os.path.exists(_pub_p) else {}
PRO = os.environ.get("PRO_CHAT_ID") or _pub.get("pro_chat_id")
FREE = os.environ.get("FREE_CHAT_ID") or _pub.get("free_chat_id")
PRO_URL = os.environ.get("CLIPRADAR_PRO_URL", "")
SITE_URL = os.environ.get("CLIPRADAR_SITE_URL", "")


def send(chat, text):
    if not (TOKEN and chat):
        print(f"[dry-run to {chat}]\n{text}\n")
        return
    body = urllib.parse.urlencode({"chat_id": chat, "text": text, "parse_mode": "HTML",
                                   "disable_web_page_preview": "true"}).encode()
    try:
        urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/sendMessage", body, timeout=20)
    except Exception as e:  # noqa: BLE001
        print(f"telegram send failed: {e}", file=sys.stderr)


def m(v):
    return "?" if v is None else (f"${v/1000:.1f}K" if v >= 1000 else f"${v:,.2f}")


def card(c):
    t = (c.get("title") or "Untitled").replace("<", "")
    return (f"<b>{t}</b>\n{m(c.get('rate_per_1k'))}/1K views · {m(c.get('budget_left'))} left · "
            f"{c.get('creators') if c.get('creators') is not None else '?'} clippers · score {c['score']}\n{c['url']}")


def main():
    ranked = json.load(open(os.path.join(DATA, "ranked.json"), encoding="utf-8"))["campaigns"]
    state_p = os.path.join(DATA, "alerted.json")
    state = json.load(open(state_p)) if os.path.exists(state_p) else {"pro": [], "digest": ""}
    seen = set(state["pro"])
    first_run = not seen
    # Only campaigns launched in the last 3 days count as new. Older ones can show up for the
    # first time when the scraper widens its sources, and they should not be announced as new.
    new = [c for c in ranked if c["id"] not in seen and (c.get("budget_left") or 1) > 0
           and (c.get("age_h") if c.get("age_h") is not None else 0) <= 72]
    if first_run:
        print(f"first run: marking {len(new)} existing campaigns as seen, no alerts")
    else:
        for c in sorted(new, key=lambda c: c["score"], reverse=True)[:15]:
            send(PRO, "🚨 New campaign\n" + card(c))
    seen.update(c["id"] for c in ranked)
    state["pro"] = sorted(seen)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    hour = datetime.now(timezone.utc).hour
    if state.get("digest") != today and hour >= 14:  # ~9-10 AM Eastern
        top = [c for c in ranked if c["age_h"] >= 6 and (c.get("budget_left") or 0) > 0][:5]
        if top:
            msg = "📈 Top 5 clipping campaigns today\n\n" + "\n\n".join(card(c) for c in top)
            msg += f"\n\nFull board: {SITE_URL}\nGet new ones instantly: {PRO_URL}"
            send(FREE, msg)
            state["digest"] = today
    json.dump(state, open(state_p, "w"))


if __name__ == "__main__":
    main()
