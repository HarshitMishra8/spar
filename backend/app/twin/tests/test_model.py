import math

import pytest

from app.twin import model


def test_expected_is_half_when_equal():
    assert model.expected(1500, 1500) == pytest.approx(0.5)


def test_expected_400_points_is_ten_to_one():
    assert model.expected(1600, 1200) == pytest.approx(10 / 11)
    assert model.expected(1200, 1600) == pytest.approx(1 / 11)


def test_update_splits_k_across_skills():
    r = model.update({"a": 1200, "b": 1200}, ["a", "b"], 1200, outcome=1)
    # E = 0.5, delta = 32 * 0.5 / 2 = 8 for each skill
    assert r["a"] == pytest.approx(1208)
    assert r["b"] == pytest.approx(1208)


def test_update_failure_lowers_rating_and_starts_unknown_at_1200():
    r = model.update({}, ["x"], 1200, outcome=0)
    assert r["x"] == pytest.approx(1184)


def test_update_does_not_mutate_input():
    src = {"a": 1300.0}
    model.update(src, ["a"], 1500, 1)
    assert src == {"a": 1300.0}


def test_effective_rating_mixes_min_and_mean():
    assert model.effective_rating({"a": 1000, "b": 1400}, ["a", "b"]) == pytest.approx(0.5 * 1000 + 0.5 * 1200)


def test_p_solve_matches_formula():
    ratings = {"a": 1000, "b": 1400}
    r_eff = 1100
    expected = 1 / (1 + math.pow(10, (1300 - r_eff) / 400))
    assert model.p_solve(ratings, ["a", "b"], 1300) == pytest.approx(expected)


def _sub(cid, idx, t, verdict, rating=1200, tags=("dp",)):
    return {"creationTimeSeconds": t, "verdict": verdict,
            "problem": {"contestId": cid, "index": idx, "name": f"P{cid}{idx}", "rating": rating, "tags": list(tags)}}


def test_first_attempt_outcomes_eventual_ac_counts_as_one():
    subs = [_sub(1, "A", 30, "OK"), _sub(1, "A", 10, "WRONG_ANSWER"), _sub(2, "B", 20, "WRONG_ANSWER")]
    out = model.first_attempt_outcomes(subs)
    assert [(a.problem_id, a.outcome, a.first_time) for a in out] == [("1A", 1, 10), ("2B", 0, 20)]


def test_first_attempt_outcomes_skips_unrated():
    subs = [_sub(1, "A", 10, "OK", rating=None)]
    assert model.first_attempt_outcomes(subs) == []


def test_build_ratings_replays_in_order_and_counts():
    attempts = model.first_attempt_outcomes([_sub(1, "A", 10, "OK"), _sub(2, "B", 20, "WRONG_ANSWER")])
    ratings, counts = model.build_ratings(attempts, lambda a: ["dp"], ["dp", "greedy"])
    r = model.update({"dp": 1200}, ["dp"], 1200, 1)
    r = model.update(r, ["dp"], 1200, 0)
    assert ratings["dp"] == pytest.approx(r["dp"])
    assert ratings["greedy"] == 1200
    assert counts == {"dp": 2, "greedy": 0}


def test_weakest_prefers_skills_with_evidence():
    ratings = {"a": 1100, "b": 1300, "c": 1200}
    counts = {"a": 3, "b": 2, "c": 0}
    assert model.weakest(ratings, counts, 3) == ["a", "b", "c"]
