"""Runs the learning step on our own posts: python outlier-desk/own_posts.py metrics.json [tags.json]
Reads the clip growth review's files. Prints lessons and the test on newer posts; writes nothing."""
import datetime as dt
import json
import pathlib
import statistics as st
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import learn  # noqa: E402

STYLE = {"growth-nasa": "true story", "vice": "true story", "originals": "original", "spyro": "trailer or scene", "sth-minami": "trailer or scene",
         "get-a-room": "trailer or scene", "canva-cora": "product"}


def load(metrics, tags):
    d = json.loads(pathlib.Path(metrics).read_text())
    end, rows = max(p["posted"] for p in d["posts"] if p.get("posted")), []
    for p in d["posts"]:
        m, camp = p.get("metrics") or {}, p.get("campaign") or "none"
        if m.get("views") is None or (dt.date.fromisoformat(end[:10]) - dt.date.fromisoformat(p["posted"][:10])).days < 3:
            continue
        key = " ".join(str(p.get(k)) for k in ("url", "hook", "title", "slot", "file")).lower()
        tag = next((v for k, v in tags.items() if k.lower() in key), {})
        at = dt.datetime.fromisoformat(p["posted"][:16]) - dt.timedelta(hours=5)      # Toronto, winter time
        rows.append({"platform": p["platform"], "account": p["profile"], "posted": p["posted"], "views": m["views"], "text": p.get("hook") or p.get("title") or p.get("caption") or "",
                     "tags": {"style": tag.get("style") or STYLE.get(camp, "person talking"),
                              "posted": "5 to 9 PM" if 17 <= at.hour < 21 else "11 AM to 5 PM" if 11 <= at.hour < 17 else "other hours",
                              "paid": "no" if camp in ("originals", "growth-nasa", "none") else "yes"}})
    for r in rows:
        r["base"] = max(st.median(o["views"] for o in rows if (o["platform"], o["account"]) == (r["platform"], r["account"])), 1)
    return rows


if __name__ == "__main__":
    rows = load(sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else {})
    lessons = learn.learn(rows)
    print(len(rows), "posts at least 3 days old")
    for name, some in [("all platforms", rows)] + [(p, [r for r in rows if r["platform"] == p]) for p in sorted(lessons)]:
        print(f"test, {name}:", json.dumps(learn.backtest(some)))
    for p, ls in lessons.items():
        for k, x in sorted(ls.items(), key=lambda kv: -kv[1]["effect"]):
            if x["verdict"] in ("do more", "do less"):
                print(f"{p}: {x['verdict']}: {k}: {x['times']}x over {x['videos']} posts")
    print(json.dumps(learn.next_mix(lessons), indent=1))
