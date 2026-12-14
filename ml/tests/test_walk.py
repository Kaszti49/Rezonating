"""Walk-level outputs (D-029, D-030): cadence, pace, walk vote, unknown threshold, and the shared vectors."""

from __future__ import annotations

import json

import numpy as np
import pytest

from rezonating_ml import walk as W
from rezonating_ml.vectors import default_vector_dir


def test_cadence_from_the_two_shortest_intervals():
    assert W.cadence_spm([0.0, 0.5, 1.0, 1.5]) == pytest.approx(120.0)
    # one missed step (a 1.0 s gap) is never chosen
    assert W.cadence_spm([0.0, 0.5, 1.0, 2.0, 2.5, 3.0]) == pytest.approx(120.0)
    # order does not matter; the mean of the two shortest intervals
    assert W.cadence_spm([3.3, 1.0, 2.1, 1.5, 4.0]) == pytest.approx(60.0 / ((0.5 + 0.6) / 2))


def test_cadence_ignores_double_hits_and_the_stopping_step():
    # 0.7 s steps, a 0.3 s double hit, and a slow last step of 1.13 s (D-032)
    assert W.cadence_spm([0.0, 0.7, 1.0, 1.72, 2.85]) == pytest.approx(60.0 / ((0.7 + 0.72) / 2))
    # the median of D-030 would have said 60 / 0.71 only by luck; with two stopping steps it drifts, this does not
    assert W.cadence_spm([0.0, 0.7, 1.4, 2.5, 3.6]) == pytest.approx(60.0 / 0.7)
    assert W.cadence_spm([0.0, 0.35, 1.0]) == pytest.approx(60.0 / ((0.35 + 0.65) / 2))  # 0.35 s is kept


def test_cadence_needs_three_steps_and_an_interval_of_at_least_035_s():
    assert W.cadence_spm([]) is None
    assert W.cadence_spm([0.0, 0.5]) is None
    assert W.cadence_spm([0.0, 0.2, 0.4, 0.6]) is None  # only double hits
    assert W.cadence_spm([1.0, 1.0, 1.0, 2.0]) == pytest.approx(60.0)  # zero intervals dropped


def test_pace_limits_are_strict():
    assert W.pace_of(None, 100, 120) is None
    assert W.pace_of(99.9, 100, 120) == "slow"
    assert W.pace_of(100.0, 100, 120) == "normal"
    assert W.pace_of(120.0, 100, 120) == "normal"
    assert W.pace_of(120.1, 100, 120) == "fast"


def test_unknown_walkers_use_the_pooled_cadence():
    m = W.PaceModel({"P1": 100.0, "P2": 120.0, W.POOLED: 110.0}, 0.1, 0.1)
    assert m.limits("P1") == pytest.approx((90.0, 110.0))
    assert m.limits(W.UNKNOWN) == pytest.approx((99.0, 121.0))
    assert m.limits("P9") == m.limits(None) == m.limits(W.UNKNOWN)
    # 105 steps/min: fast for P1, slow for P2, normal for a stranger
    assert [m.pace(105.0, p) for p in ("P1", "P2", W.UNKNOWN)] == ["normal", "slow", "normal"]
    assert m.pace(111.0, "P1") == "fast"
    assert W.PaceModel({"P1": 100.0}, 0.1, 0.1).limits(W.UNKNOWN) is None


def _labelled_walks(rng: np.random.Generator):
    """Two people, normal 105 and 120 steps/min, slow 15 % below and fast 15 % above their own normal."""
    cad, who, pace = [], [], []
    for person, normal in (("P1", 105.0), ("P2", 120.0)):
        for label, f, n in (("normal", 1.0, 30), ("slow", 0.85, 10), ("fast", 1.15, 10)):
            cad += list(normal * f * (1 + rng.normal(0, 0.02, n)))
            who += [person] * n
            pace += [label] * n
    return np.array(cad), who, pace


def test_fit_pace_model_finds_own_normal_and_shared_margins():
    cad, who, pace = _labelled_walks(np.random.default_rng(1))
    m = W.fit_pace_model(cad, who, pace, info={"day": "A"})
    assert m.normal_spm["P1"] == pytest.approx(105.0, rel=0.02)
    assert m.normal_spm["P2"] == pytest.approx(120.0, rel=0.02)
    assert 0.03 < m.slow_margin < 0.12 and 0.03 < m.fast_margin < 0.12
    assert m.info["day"] == "A" and m.info["walks"] == {"slow": 20, "normal": 60, "fast": 20}
    # scored on another synthetic day: nearly all walks right
    cad_b, who_b, pace_b = _labelled_walks(np.random.default_rng(2))
    got = [m.pace(c, p) for c, p in zip(cad_b, who_b, strict=True)]
    assert np.mean(np.array(got) == np.array(pace_b)) > 0.95
    # round trip through the JSON the Lab reads
    m2 = W.PaceModel.from_dict(json.loads(json.dumps(m.to_dict())))
    assert m2.limits("P2") == pytest.approx(m.limits("P2"))


def test_fit_pace_model_refuses_missing_labels():
    with pytest.raises(ValueError, match="no normal walks"):
        W.fit_pace_model([100, 90], ["P1", "P2"], ["normal", "slow"])
    with pytest.raises(ValueError, match="slow and fast"):
        W.fit_pace_model([100, 101, 90], ["P1", "P1", "P1"], ["normal", "normal", "slow"])
    with pytest.raises(ValueError, match="unknown pace"):
        W.fit_pace_model([100], ["P1"], ["jog"])
    with pytest.raises(ValueError):
        W.PaceModel.from_dict({"version": 1, "normal_spm": {"P1": 0}, "slow_margin": 0.1, "fast_margin": 0.1})


def test_split_walks_on_gaps():
    walks = W.split_walks([0.0, 0.5, 1.0, 5.0, 5.6, 6.1, 6.7, 20.0])
    assert [len(w) for w in walks] == [3, 4, 1]
    assert W.split_walks([]) == []


def test_vote_names_or_rejects():
    s = np.array([[0.8, 0.2], [0.6, 0.4], [0.7, 0.3]])
    assert W.vote_walk(s, ["P1", "P2"], 0.6) == ("P1", pytest.approx(0.7))
    assert W.vote_walk(s, ["P1", "P2"], 0.75)[0] == W.UNKNOWN
    assert W.vote_walk(np.array([[0.5, 0.5]]), ["P1", "P2"], 0.5) == ("P1", 0.5)  # tie: first class, on threshold
    assert W.vote_walk(np.zeros((0, 2)), ["P1", "P2"], 0.5) == (None, None)
    with pytest.raises(ValueError):
        W.vote_walk(s, ["P1", W.UNKNOWN], 0.5)
    with pytest.raises(ValueError):
        W.vote_walk(s, ["P1", "P2", "P3"], 0.5)


def test_vote_outvotes_a_single_wrong_step():
    s = np.array([[0.9, 0.1]] * 5 + [[0.05, 0.95]])
    assert W.vote_walk(s, ["P1", "P2"], 0.6)[0] == "P1"


def test_unknown_threshold_keeps_the_asked_share_of_known_walks():
    conf = np.linspace(0.5, 0.99, 50)
    th = W.fit_unknown_threshold(conf, keep=0.9)
    assert np.mean(conf >= th) >= 0.9 and np.mean(conf >= th) < 0.92
    assert W.fit_unknown_threshold([0.7, 0.8], keep=1.0) == 0.7
    assert W.fit_unknown_threshold([0.9], keep=0.5) == 0.9
    with pytest.raises(ValueError):
        W.fit_unknown_threshold([])
    with pytest.raises(ValueError):
        W.fit_unknown_threshold([0.5], keep=0.0)


def test_shared_vectors_match():
    assert W.check_walk_vectors(default_vector_dir()) == [], "run: python -m rezonating_ml.walk --write"


def test_vectors_round_trip_and_detect_changes(tmp_path):
    p = W.write_walk_vectors(tmp_path)
    assert W.check_walk_vectors(tmp_path) == []
    v = json.loads(p.read_text(encoding="utf-8"))
    assert {"name", "decisions", "description", "generator", "tolerance", "cadence", "pace", "limits", "vote"} <= set(v)
    v["vote"][1]["expected"]["label"] = "P2"
    v["cadence"][2]["expected_spm"] = 1.0
    p.write_text(json.dumps(v), encoding="utf-8")
    assert len(W.check_walk_vectors(tmp_path)) == 2
    assert W.main(["--check", "--dir", str(tmp_path / "nowhere")]) == 1
