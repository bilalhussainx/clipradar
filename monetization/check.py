"""Re-checks every watched monetization page with Scrapling, flags changes, and re-ranks the options.

Writes monetization/ranking.md and monetization/state.json (page hashes + extracted numbers).
"""
import datetime as dt
import hashlib
import json
import pathlib
import re

import yaml
from scrapling.fetchers import Fetcher

ROOT = pathlib.Path(__file__).resolve().parent
cfg = yaml.safe_load((ROOT / "options.yaml").read_text())
state_f = ROOT / "state.json"
state = json.loads(state_f.read_text()) if state_f.exists() else {}
today = dt.datetime.utcnow().strftime("%Y-%m-%d")
W = cfg["weights"]
NUM = re.compile(r"(\$\s?[\d,.]+(?:\s?(?:k|K|M))?(?:\s?(?:per|/)\s?(?:1,000|1000|thousand|month|mo|view|subscriber))?|"
                 r"[\d,.]+\s?(?:million|M|k|K)?\s(?:followers|subscribers|views|watch hours|qualified)[^.]{0,40})")

changes = []
for o in cfg["options"]:
    for url in o.get("watch", []):
        rec = state.get(url, {})
        try:
            p = Fetcher.get(url, stealthy_headers=True, timeout=25, follow_redirects=True)
            if p.status != 200:
                rec.update(last_status=p.status, last_checked=today)
                state[url] = rec
                continue
            text = " ".join(p.css("main ::text, article ::text").getall()) or p.get_all_text(separator=" ")
            text = re.sub(r"\s+", " ", text)
            h = hashlib.sha256(text.encode()).hexdigest()[:16]
            nums = sorted(set(m.group(0).strip() for m in NUM.finditer(text)))[:40]
            if rec.get("hash") and rec["hash"] != h:
                added = sorted(set(nums) - set(rec.get("numbers", [])))
                removed = sorted(set(rec.get("numbers", [])) - set(nums))
                if added or removed:  # ignore layout/ad churn that changes no figures
                    changes.append({"option": o["id"], "url": url, "added": added[:10], "removed": removed[:10]})
                    rec["changed"] = today
            rec.update(hash=h, numbers=nums, last_status=200, last_checked=today)
        except Exception as e:  # noqa: BLE001
            rec.update(last_status=repr(e)[:80], last_checked=today)
        state[url] = rec

state_f.write_text(json.dumps(state, indent=1, sort_keys=True))

for o in cfg["options"]:
    o["total"] = round(sum(W[k] * o["scores"][k] / 5 for k in W), 1)
opts = sorted(cfg["options"], key=lambda o: -o["total"])

L = [f"# Ways to earn from our views and traffic, ranked ({today})", "",
     "Scored for Big Ideas Clips today: new accounts, Canada, clips of interviews, no ad budget.",
     "Weights: " + ", ".join(f"{k} {v}" for k, v in W.items()) + ". Scores 0-5, 5 = best for us.", ""]
L += ["| # | Option | Total /100 | Eligible now | Speed | Pay | Reliability | Safety | Fit |",
      "|---|---|---|---|---|---|---|---|---|"]
for i, o in enumerate(opts, 1):
    s = o["scores"]
    L.append(f"| {i} | {o['name']} | {o['total']} | {s['eligible_now']} | {s['speed']} | {s['pay']} | "
             f"{s['reliability']} | {s['safety']} | {s['fit']} |")
L += [""]
for o in opts:
    L += [f"### {o['name']} ({o['total']})", "", f"- Numbers: {o['numbers']}", f"- Verdict: {o['verdict']}",
          "- Evidence: " + ", ".join(f"<{e}>" for e in o["evidence"]), f"- Last reviewed: {o['reviewed']}", ""]
L += ["## Traffic tactics, ranked (genuine growth only)", "", "| Tactic | Impact | Effort | How |", "|---|---|---|---|"]
for t in sorted(cfg["traffic_tactics"], key=lambda t: (-t["impact"], t["effort"])):
    L.append(f"| {t['name']} | {t['impact']} | {t['effort']} | {t['how']} |")
L += ["", "## Watched pages", ""]
for url, rec in sorted(state.items()):
    L.append(f"- {url}: status {rec.get('last_status')}, checked {rec.get('last_checked')}"
             f"{', CHANGED ' + rec['changed'] if rec.get('changed') else ''}")
if changes:
    L += ["", "## Changed since last run (re-score these)", ""]
    for c in changes:
        L.append(f"- {c['option']} <{c['url']}>: new numbers {c['added']}, gone {c['removed']}")
(ROOT / "ranking.md").write_text("\n".join(L) + "\n")
(ROOT / "changes.json").write_text(json.dumps(changes, indent=1))
print("ranked", len(opts), "options;", len(changes), "watched pages changed")
