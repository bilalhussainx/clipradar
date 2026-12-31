import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import desk

NOW = datetime(2026, 12, 27, tzinfo=timezone.utc)
CAMP = {"name": "T", "platforms": ["tiktok", "youtube"], "caption_must_include": ["@brand", "#ad"], "rate_per_1k": 2.0,
        "min_payout": 2, "max_payout": 100, "starts": "2026-12-20"}


def clip(**k):
    return {"url": "https://www.tiktok.com/@a/video/1", "platform": "tiktok", "author": "a", "postedAt": "2026-12-25T00:00:00Z",
            "caption": "Look at this @brand #ad", "views": 5000, "likes": 200, "accountMedianViews": 4000, **k}


def j(**k):
    return desk.judge(clip(**k), CAMP, NOW)


def test_clean_clip_is_approved_with_pay():
    r = j()
    assert (r["suggest"], r["pay_if_approved"], r["review_days_left"]) == ("approve", 10.0, 5)


def test_pay_cap_and_minimum():
    assert j(views=900_000, likes=40_000, accountMedianViews=500_000)["pay_if_approved"] == 100
    r = j(views=500)
    assert (r["suggest"], r["pay_if_approved"]) == ("wait", 0)


def test_missing_disclosure_is_rejected_and_tags_match_whole():
    r = j(caption="@brand #adventure")
    assert r["suggest"] == "reject" and r["rules"] == ["caption: #ad"]
    assert j(caption="@brandnew #ad")["rules"] == ["caption: @brand"]
    assert j(caption="@BRAND, #Ad.")["suggest"] == "approve"


def test_youtube_caption_is_sent_to_a_person_not_rejected():
    assert j(platform="youtube", caption="Only a title")["suggest"] == "check"


def test_wrong_platform_and_too_early_post():
    assert j(platform="instagram")["suggest"] == "reject"
    assert j(postedAt="2026-12-01")["rules"] == ["dates"]


def test_one_sign_needs_a_look_two_are_flagged_and_neither_is_rejected():
    assert j(views=50_000, likes=3000)["suggest"] == "check"
    assert j(views=50_000, likes=10)["suggest"] == "flag"


def test_small_or_hidden_like_counts_are_not_signs():
    assert j(views=900, likes=0)["signs"] == [] and j(likes=None)["signs"] == []


def test_unreadable_clip_is_checked_even_with_no_caption():
    assert j(views=None, caption=None)["suggest"] == "check"


def test_duplicates_are_judged_once_and_text_cannot_break_the_table():
    r = desk.review([clip(author="x|y\nz"), clip()], CAMP, NOW)
    assert r["clips"] == 1 and "x/y z" in desk.to_markdown(r)


def test_learn_counts_overruled_rules_once(tmp_path):
    q = desk.review([clip(caption="@brand")], CAMP, NOW)
    d = [{"url": clip()["url"], "decision": "Approve"}]
    desk.learn(q, d, tmp_path / "l")
    r = desk.learn(q, d, tmp_path / "l")
    assert (r["decided"], r["agreed"], r["overruled_rules"]) == (1, 0, {"caption: #ad": 1})


def test_big_clips_need_proof_when_the_brief_asks():
    camp = {**CAMP, "proof_over_views": 3000}
    assert desk.judge(clip(), camp, NOW)["suggest"] == "check"
    assert desk.judge(clip(proof="https://x"), camp, NOW)["suggest"] == "approve"
