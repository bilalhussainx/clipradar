"""python -m pytest outlier-desk -q"""
import datetime as dt
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import desk  # noqa: E402
import learn  # noqa: E402


def video(n, views, account="a", days=10, **more):
    posted = (desk.NOW - dt.timedelta(days=days)).isoformat()
    return desk.row("tiktok", account, f"https://x/{account}/{n}", more.pop("text", "plain words"), views, posted, **more)


def test_multiple_uses_the_accounts_other_videos():
    rows = [video(i, 10_000) for i in range(9)] + [video(99, 50_000)]
    out, table = desk.compare(rows, 1000)
    assert out[0]["x"] == 5.0 and out[0]["base"] == 10_000 and table[0]["used"]


def test_big_views_on_a_big_account_are_not_an_outlier():
    rows = [video(i, 1_000_000, "big") for i in range(10)] + [video(i, 5_000, "small") for i in range(9)] + [video(50, 40_000, "small")]
    out, _ = desk.compare(rows, 1000)
    assert [v["account"] for v in out if v["x"] >= desk.OUTLIER] == ["small"]


def test_impostors_quiet_accounts_and_fresh_videos():
    rows = [video(i, 200, "fake") for i in range(12)] + [video(i, 9_000, "quiet") for i in range(3)]
    out, table = desk.compare(rows, 1000)
    assert not out and not any(t["used"] for t in table)
    out, _ = desk.compare([video(i, 9_000) for i in range(9)] + [video(77, 100, days=1)], 1000)
    fresh = next(v for v in out if v["views"] == 100)
    assert fresh["running"] and fresh["base"] == 9_000


def test_learns_a_real_effect_and_ignores_noise():
    rnd = random.Random(1)
    vs = []
    for i in range(240):
        q = i % 3 == 0
        vs.append({"platform": "tiktok", "account": f"a{i % 5}", "posted": f"2026-{1 + i // 24:02d}-{1 + i % 24:02d}", "base": 1000,
                   "views": 1000 * 2 ** (rnd.gauss(1.2 if q else 0, 1)), "text": "Why does this happen?" if q else "This happens.", "seconds": 30})
    lessons = learn.learn(vs)["tiktok"]
    assert lessons["first line is a question=yes"]["verdict"] == "do more"
    good = learn.backtest(vs)
    assert good["chance_of_luck"] < 0.05 and good["picked_third_median_x"] > good["others_median_x"]
    for v in vs:
        v["views"] = 1000 * 2 ** rnd.gauss(0, 1)
    assert learn.backtest(vs)["chance_of_luck"] > 0.05


def test_few_videos_stay_too_early():
    vs = [{"platform": "tiktok", "account": "a", "base": 100, "views": 100, "text": "x"} for _ in range(20)]
    vs += [{"platform": "tiktok", "account": "a", "base": 100, "views": 6400, "text": "7 things"} for _ in range(3)]
    assert learn.learn(vs)["tiktok"]["first line has a number=yes"]["verdict"] == "too early"


def test_a_platform_having_a_good_month_is_not_a_lesson():
    """Newer videos do well on one platform and badly on the other for no reason we recorded: nothing to learn."""
    rnd, vs = random.Random(3), []
    for i in range(200):
        p, late = ("tiktok", "youtube")[i % 2], i >= 140
        lift = (2 if p == "youtube" else -2) if late else (0.5 if p == "youtube" else -0.5)
        vs.append({"platform": p, "account": f"a{i % 7}", "posted": f"2026-01-01T{i:05d}", "base": 1000, "views": 1000 * 2 ** (lift + rnd.gauss(0, 1)),
                   "text": rnd.choice(["Why?", "This happens.", "7 things you miss", "Stop doing this"]), "seconds": rnd.choice([10, 30, 60])})
    assert learn.backtest(vs)["chance_of_luck"] > 0.05


def test_reads_the_shorts_tab_with_or_without_the_overlay():
    a = {"shortsLockupViewModel": {"entityId": "shorts-shelf-item-abc", "accessibilityText": "Why, really? 7 facts, 1.2 million views - play Short"}}
    b = {"shortsLockupViewModel": {"onTap": {"x": {"videoId": "def"}}, "overlayMetadata": {"primaryText": {"content": "Two"}, "secondaryText": {"content": "34K views"}}}}
    c = {"shortsLockupViewModel": {"entityId": "shorts-shelf-item-ghi", "accessibilityText": "Three, 22 thousand views - play Short"}}
    page = "<script>var ytInitialData = " + desk.json.dumps({"items": [a, b, c]}) + ";</script>"
    rows = desk.parse_shorts(page, "@Me")
    assert [(r["url"][-3:], r["views"], r["text"]) for r in rows] == [("abc", 1_200_000, "Why, really? 7 facts"), ("def", 34_000, "Two"), ("ghi", 22_000, "Three")]
