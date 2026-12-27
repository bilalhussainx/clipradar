"""The learning step: which choices make a video beat its own account's normal, and how sure we are.

A video's result is log2(views / the account's normal views): 0 is normal, 1 is double, -1 is half.
Each choice (a hook, a length, an hour) gets the average result of the videos that used it, pulled
towards zero when there are few of them, so three lucky videos cannot rewrite the playbook.
"""
import json
import math
import pathlib
import random
import re
import statistics as st
import sys

PULL = 6            # a choice needs about this many videos before half of its measured effect is believed
MIN_VIDEOS = 5      # fewer than this is "too early", whatever the numbers say
MIN_ACCOUNTS = 2    # one creator's habit is not a rule for the niche


# ---------- what a video chose ----------
def tags(v):
    """Choices readable from the words, length and time of a video. Extra ones can come in v['tags']."""
    text = (v.get("opening") or v.get("text") or "").strip()
    first = re.split(r"(?<=[.!?…])\s|\n", text)[0][:160]
    low, out = first.lower(), dict(v.get("tags") or {})
    words = len(first.split())
    out["first line has a number"] = "yes" if re.search(r"\d", re.sub(r"#\S+", "", first)) else "no"
    out["first line is a question"] = "yes" if re.search(r"[?¿]", first) else "no"
    out["first line"] = "under 6 words" if words < 6 else "6 to 14 words" if words < 15 else "15 words or more"
    out["speaks to you"] = "yes" if re.search(r"\b(you|your|you're|tu|tú|tus|te|usted)\b", low) else "no"
    out["warns or forbids"] = "yes" if re.search(r"\b(never|stop|don't|dont|avoid|worst|mistake|wrong|danger\w*|nunca|no digas|deja de|evita|error\w*|peor)\b", low) else "no"
    out["teaches how"] = "yes" if re.search(r"\b(how to|here's how|ways? to|steps?|tips?|c[oó]mo|aprende|trucos?)\b", low) else "no"
    out["asks for a comment"] = "yes" if re.search(r"\b(comment|comenta|escribe)\b\W+\S+.{0,60}\b(send|dm|link|get|env[ií]o|mando)\b", (v.get("text") or "").lower()) else "no"
    s = v.get("seconds")
    if s:
        out["length"] = "under 20 s" if s < 20 else "20 to 45 s" if s < 45 else "45 to 90 s" if s < 90 else "over 90 s"
    return out


def result(v):
    return math.log2(max(v["views"], 1) / v["base"]) if v.get("views") is not None and v.get("base") else None


# ---------- learning ----------
def learn(videos):
    """{'length=20 to 45 s': {effect, videos, accounts, verdict}}: effect is in doublings against each choice's own platform."""
    groups = {}
    for p in sorted({v["platform"] for v in videos}):
        same = [(v, result(v)) for v in videos if v["platform"] == p and result(v) is not None]
        if not same:
            continue
        middle = st.median(r for _, r in same)
        for v, r in same:
            for k, val in tags(v).items():
                groups.setdefault((p, f"{k}={val}"), []).append((max(-4, min(4, r - middle)), v.get("account")))
    out = {}
    for (p, name), rows in groups.items():
        rs = [r for r, _ in rows]
        n, accounts = len(rs), len({a for _, a in rows})
        effect = sum(rs) / (n + PULL)
        spread = st.pstdev(rs) if n > 1 else 0
        sure = n > 1 and abs(sum(rs) / n) > 1.64 * max(spread, 0.3) / math.sqrt(n)
        enough = n >= MIN_VIDEOS and accounts >= min(MIN_ACCOUNTS, len({v.get("account") for v in videos if v["platform"] == p}))
        verdict = "too early" if not enough else "no clear effect" if not sure or abs(effect) < 0.15 else "do more" if effect > 0 else "do less"
        out.setdefault(p, {})[name] = {"effect": round(effect, 3), "times": round(2 ** effect, 2), "videos": n, "accounts": accounts, "verdict": verdict}
    return out


def expected(v, lessons):
    """How well the lessons think a video will do, in doublings. Averages its choices, so one tag cannot decide alone."""
    known = [lessons.get(v["platform"], {}).get(f"{k}={val}") for k, val in tags(v).items()]
    known = [x["effect"] for x in known if x and x["videos"] >= MIN_VIDEOS]
    return sum(known) / len(known) if known else 0.0


# ---------- does it work? ----------
def ranks(xs):
    order, out = sorted(range(len(xs)), key=xs.__getitem__), [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2
        i = j + 1
    return out


def correlation(a, b):
    ra, rb = ranks(a), ranks(b)
    ma, mb = st.mean(ra), st.mean(rb)
    top = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    low = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return top / low if low else 0.0


def backtest(videos, share=0.7, shuffles=4000):
    """Learn from each platform's older videos, then guess the newer ones it has not seen."""
    old, new = [], []
    for p in {v["platform"] for v in videos}:
        same = sorted((v for v in videos if v["platform"] == p and v.get("posted") and result(v) is not None), key=lambda v: v["posted"])
        cut = int(len(same) * share)
        old += same[:cut]
        new += same[cut:]
    if len(new) < 12:
        return {"tested_on": len(new), "says": "not enough newer videos to test"}
    lessons = learn(old)
    guess, real = [expected(v, lessons) for v in new], [result(v) for v in new]
    r = correlation(guess, real)
    rnd, shuffled = random.Random(7), real[:]
    beat = 0
    for _ in range(shuffles):
        rnd.shuffle(shuffled)
        beat += correlation(guess, shuffled) >= r
    order = sorted(range(len(new)), key=lambda i: -guess[i])
    third = max(4, len(new) // 3)
    top, rest = [2 ** real[i] for i in order[:third]], [2 ** real[i] for i in order[third:]]
    luck = (beat + 1) / (shuffles + 1)
    says = ("the lessons picked better videos than chance" if luck < 0.05 else "a hint only: could still be luck" if luck < 0.2 else "no better than chance")
    return {"learned_from": len(old), "tested_on": len(new), "correlation": round(r, 3), "chance_of_luck": round(luck, 3),
            "picked_third_median_x": round(st.median(top), 2), "others_median_x": round(st.median(rest), 2), "says": says}


def next_mix(lessons, slots=10):
    """7 of 10 videos use what works, 3 try what has not been tried enough, so the desk keeps finding out."""
    flat = [(p, k, x) for p, d in lessons.items() for k, x in d.items()]
    keep = sorted((x for x in flat if x[2]["verdict"] == "do more"), key=lambda x: -x[2]["effect"])
    trial = sorted((x for x in flat if x[2]["verdict"] == "too early" and not x[1].endswith("=no")), key=lambda x: (x[2]["videos"], -x[2]["effect"]))
    tries = round(slots * 0.3) if keep else slots
    return {"proven_slots": slots - tries, "trial_slots": tries,
            "proven": [f"{p}: {k}" for p, k, _ in keep[:6]], "trial": [f"{p}: {k}" for p, k, _ in trial[:6]]}


def main(path):
    d = json.loads(pathlib.Path(path).read_text())
    videos = d["videos"] if isinstance(d, dict) else d
    print(json.dumps({"backtest": backtest(videos), "lessons": learn(videos)}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
