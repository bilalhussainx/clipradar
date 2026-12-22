#!/usr/bin/env python3
"""Answer people who comment PROMPT on our videos, through Upload-Post's AutoDM rules.

    python prompt_replies.py                     show what would be switched on (sends nothing)
    python prompt_replies.py on instagram        switch one platform on (or: tiktok, youtube)
    python prompt_replies.py list                show the rules on the account
    python prompt_replies.py pause <rule_id>     also: resume, delete

It only answers someone who wrote the word first. Instagram gets a private message with
two buttons. TikTok and YouTube allow no private message, so they get a public reply.
The key is read from UPLOAD_POST_API_KEY and never printed or saved.
API: https://docs.upload-post.com/api/autodms
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("UPLOAD_POST_API", "https://api.upload-post.com/api/uploadposts/autodms/rules")
PAGE = "https://bilalhussainx.github.io/clipradar/brief/prompts/"
SIGNUP = "https://bigideasbrief.beehiiv.com/subscribe?utm_source=instagram&utm_medium=dm&utm_campaign=prompt-pack"
# people also type "prompts" or "send me the prompt please"; Upload-Post ignores case and accents
WORDS = ["PROMPT", "PROMPTS"]

RULES = {
    "instagram": {
        "reply_message": (
            "Thanks for the comment. Here is the prompt from the video, in full and free. "
            "The first button opens it with a Copy button, no email needed.\n\n"
            "There are two more prompts and our tool notes in the full pack. If you want that, the second "
            "button signs you up to Big Ideas Brief, our free newsletter, and the pack is in the welcome "
            "email. You can unsubscribe any time.\n\nThis is an automatic reply. We do read answers."
        ),
        "buttons": [{"title": "Open the prompt", "url": PAGE + "?utm_source=instagram&utm_medium=dm"},
                    {"title": "Get the full pack", "url": SIGNUP}],
        "triggers": ["comment"],
        "per_user_cooldown_hours": 24,
    },
    "tiktok": {
        # our TikTok profile has no website field, so this points to the YouTube channel, which carries the link
        "reply_message": "Here you go! TikTok won't let us link it here. It's the link on our YouTube channel page, @podclipsideas. Free, no email needed.",
        "reply_messages": ["It's yours. Open @podclipsideas on YouTube and tap the link on the channel page. Free, no email needed.",
                           "The prompt is on our YouTube channel page: @podclipsideas, tap Free prompts. Tell us what you make with it!"],
        "triggers": ["comment"],
        "per_user_cooldown_hours": 24,
    },
    "youtube": {
        "reply_message": "Here you go! The full prompt is on the page linked from our channel. Free, and no email needed.",
        "reply_messages": ["It's yours. Open our channel page, tap the link and press Copy. Free, no email needed.",
                           "The prompt is at the top of the page linked on our channel. Tell us what you make with it!"],
        "triggers": ["comment"],
        "per_user_cooldown_hours": 24,
        "monitoring_interval": 30,
    },
}


def body_for(platform, profile):
    return {"platform": platform, "profile_username": profile, "trigger_keywords": WORDS, **RULES[platform]}


def problems(b):
    """The limits in Upload-Post's docs, checked here so a mistake never reaches a commenter."""
    out, p = [], b["platform"]
    limit = {"instagram": 640 if b.get("buttons") else 1000, "tiktok": 150, "youtube": 1000}[p]
    texts = [b["reply_message"], *b.get("reply_messages", [])]
    out += [f"{p}: a reply is {len(t)} characters, the limit is {limit}" for t in texts if len(t) > limit]
    if len(b.get("reply_messages", [])) > 5:
        out.append(f"{p}: more than 5 alternative replies")
    if p == "instagram" and "reply_messages" in b:
        out.append("instagram: alternative replies are not supported")
    if p != "instagram" and "buttons" in b:
        out.append(f"{p}: buttons are not supported")
    if len(b.get("buttons", [])) > 3:
        out.append(f"{p}: more than 3 buttons")
    out += [f"{p}: button '{x['title']}' is over 20 characters" for x in b.get("buttons", []) if len(x["title"]) > 20]
    return out


def call(method, path="", body=None, query=None):
    key = os.environ.get("UPLOAD_POST_API_KEY")
    if not key:
        sys.exit("UPLOAD_POST_API_KEY is not set. Run 'Save my API keys' on the desktop, then open a new window.")
    url = API + path + ("?" + urllib.parse.urlencode(query) if query else "")
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Apikey {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        text = e.read().decode(errors="replace")
        hint = ""
        if "duplicate_rule" in text:
            hint = "\nThis rule already exists. Run 'list' to see it."
        elif "reconnect" in text:
            hint = "\nThe account needs reconnecting on upload-post.com (Manage Users) with permission to read and answer comments."
        sys.exit(f"Upload-Post said {e.code}: {text}{hint}")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach Upload-Post: {e.reason}")


def page_is_live():
    try:
        with urllib.request.urlopen(urllib.request.Request(os.environ.get("PROMPT_PAGE", PAGE), method="HEAD"), timeout=20) as r:
            return r.status == 200
    except OSError:
        return False


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("command", nargs="?", default="show", choices=["show", "on", "list", "pause", "resume", "delete"])
    a.add_argument("target", nargs="?", help="a platform for 'on', a rule id for pause, resume and delete")
    a.add_argument("--profile", default="bigideasclips", help="Upload-Post profile name (default: %(default)s)")
    o = a.parse_args()

    bodies = {p: body_for(p, o.profile) for p in RULES}
    bad = [x for b in bodies.values() for x in problems(b)]
    if bad:
        sys.exit("\n".join(bad))

    if o.command == "show":
        for p, b in bodies.items():
            print(f"--- {p} ({len(b['reply_message'])} characters)\n{b['reply_message']}")
            for x in b.get("reply_messages", []):
                print(f"  or: {x}")
            for x in b.get("buttons", []):
                print(f"  [{x['title']}] {x['url']}")
            print()
        print("Nothing was sent. To switch one on: python prompt_replies.py on instagram")
    elif o.command == "on":
        if o.target not in RULES:
            a.error("say which one: on instagram, on tiktok or on youtube")
        if not page_is_live():
            sys.exit(f"The prompt page is not live yet, so replies would lead nowhere: {PAGE}")
        print(json.dumps(call("POST", body=bodies[o.target]), indent=2))
        print(f"\n{o.target} is on for profile '{o.profile}'. Comment PROMPT from another account to test it.")
    elif o.command == "list":
        print(json.dumps(call("GET", query={"profile_username": o.profile}), indent=2))
    else:
        if not o.target:
            a.error(f"{o.command} needs a rule id; run 'list' to see them")
        print(json.dumps(call("POST", "/" + o.command, {"rule_id": o.target}), indent=2))


if __name__ == "__main__":
    main()
