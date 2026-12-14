import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tracker

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sample_bank():
    with open(os.path.join(HERE, "data", "sample_bank.json")) as f:
        return json.load(f)


def test_weights_sum_to_one():
    assert abs(sum(tracker.PHASE_WEIGHTS.values()) - 1) < 1e-9


def test_finished_bank_scores_full():
    bank = sample_bank()
    bank["phases"] = {k: 1.0 for k in tracker.PHASE_WEIGHTS}
    assert abs(tracker.readiness_score(bank) - 1) < 1e-9


def test_finish_year():
    assert tracker.finish_year(0.5, 0.1, 2027) == 2032
    assert tracker.finish_year(1.0, 0.0, 2027) == 2027
    assert tracker.finish_year(0.5, 0.0, 2027) == float("inf")


def test_sample_bank_misses_2035():
    assessment = tracker.assess(sample_bank())
    full = assessment[assessment["scope"] == "all systems"].iloc[0]
    assert full["years_late"] > 0
    assert full["pace_needed_per_year"] > full["current_pace_per_year"]


def test_timeline_rows_have_sources():
    timeline = tracker.load_timeline()
    assert timeline["source"].notna().all()
    assert (timeline["jurisdiction"] == "Canada").sum() >= 3
