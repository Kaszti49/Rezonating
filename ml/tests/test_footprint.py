"""Who walked (D-031, D-033): envelope, noise-floor steps, the anchor, the fingerprint, the LDA model, vectors."""

from __future__ import annotations

import json

import numpy as np
import pytest

from rezonating_ml import footprint as FP
from rezonating_ml.vectors import default_vector_dir

FS = FP.FS_HZ


def knocks(starts, amps, n=6000, f=40.0, seed=0, noise=2e-5, f2=3.1):
    rng = np.random.default_rng(seed)
    x = noise * rng.standard_normal((n, 2))
    t = np.arange(400) / FS
    for s, a in zip(starts, amps, strict=True):
        k = a * np.exp(-t / 0.03) * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f2 * f * t))
        x[s : s + 400, 0] += k
        x[s : s + 400, 1] += 0.7 * k
    return x


def test_every_step_is_found_also_a_quiet_one_after_a_loud_one():
    starts = [800, 1500, 2200, 2900, 3600]
    x = knocks(starts, [0.2, 0.004, 0.05, 0.005, 0.01])  # 200 mV, then 4 mV 0.7 s later
    on = FP.steps_in(x)
    assert len(on) == 5
    assert np.all(np.abs(np.array(on) - starts) <= 8)


def test_a_loud_steps_decay_is_not_a_second_step():
    x = knocks([1000], [0.3])
    assert len(FP.steps_in(x)) == 1


def test_noise_alone_gives_no_step():
    assert FP.steps_in(knocks([], [])) == []


def test_anchor_does_not_depend_on_where_the_step_was_found_or_on_scale():
    x = knocks([1000, 2000], [0.05, 0.02])
    e = FP.envelope(x)
    ref = FP.anchor(e, 1010)
    assert all(FP.anchor(e, f) == ref for f in (960, 1000, 1050, 1150))
    assert FP.anchor(FP.envelope(x * 1e4), 1000) == ref  # codes instead of volts


def test_fingerprint_is_40_bands_free_of_loudness():
    x = knocks([1000], [0.05])
    on = FP.steps_in(x)[0]
    a = FP.fingerprint(FP.step_window(x, on))
    b = FP.fingerprint(FP.step_window(x * 7.0, on))
    assert a.shape == (40,) and a.dtype == np.float32
    assert np.allclose(a, b, atol=1e-6)
    assert a.sum() == pytest.approx(1.0, abs=1e-5)


def test_step_window_refuses_the_edges():
    x = np.zeros((600, 2))
    assert FP.step_window(x, 50) is None
    assert FP.step_window(x, 300) is None
    assert FP.step_window(x, 100).shape == (500, 2)


def _two_walkers(seed=0, per=6):
    """Walker A knocks at 40 Hz, walker B at 70 Hz; 3 recordings each, 2 walks per recording, 4 steps per walk."""
    X, y, walks, groups = [], [], [], []
    rng = np.random.default_rng(seed)
    for who, f in (("P1", 40.0), ("P2", 70.0)):
        for r in range(3):
            for w in range(2):
                for _ in range(4):
                    x = knocks(
                        [600],
                        [rng.uniform(0.005, 0.1)],
                        n=1400,
                        f=f * rng.uniform(0.9, 1.1),
                        seed=int(rng.integers(1e9)),
                    )
                    on = FP.steps_in(x)[0]
                    X.append(FP.fingerprint(FP.step_window(x, on)))
                    y.append(who)
                    walks.append(f"{who}{r}#{w}")
                    groups.append(f"{who}{r}")
    return np.stack(X), y, walks, groups


def test_fit_names_two_walkers_and_sets_the_unknown_threshold_on_held_out_walks():
    X, y, walks, groups = _two_walkers()
    m, rep = FP.fit_footprint_model(X, y, walks, groups)
    assert m.classes == ("P1", "P2") and m.coef.shape == (1, 40)
    assert rep["heldout_walk_accuracy"] >= 0.9
    rows = rep["heldout"]
    assert len(rows) == rep["heldout_walks"] == len(set(walks))
    assert sum(r["said"] == r["person"] for r in rows) / len(rows) == rep["heldout_walk_accuracy"]
    p = m.proba(X)
    assert np.allclose(p.sum(1), 1.0)
    assert m.walk(X[np.array(y) == "P1"][:4])[0] == "P1"
    assert m.walk(X[np.array(y) == "P2"][:4])[0] == "P2"
    assert m.walk(np.zeros((0, 40))) == (None, None)
    # a walk half one, half the other sits near 0.5 and is unknown
    mixed = np.vstack([X[np.array(y) == "P1"][:2], X[np.array(y) == "P2"][:2]])
    label, conf = m.walk(mixed)
    assert conf < m.unknown_threshold and label == "unknown" or conf >= m.unknown_threshold


def test_model_round_trips_and_refuses_broken_files():
    X, y, walks, groups = _two_walkers(seed=1)
    m, _ = FP.fit_footprint_model(X, y, walks, groups)
    m2 = FP.FootprintModel.from_dict(json.loads(json.dumps(m.to_dict())))
    assert np.allclose(m.proba(X), m2.proba(X))
    d = m.to_dict()
    d["version"] = 99
    with pytest.raises(ValueError):
        FP.FootprintModel.from_dict(d)
    d = m.to_dict()
    d["coef"] = [[0.0] * 39]
    with pytest.raises(ValueError):
        FP.FootprintModel.from_dict(d)


def test_fit_needs_two_walkers_and_two_recordings_each():
    X, y, walks, groups = _two_walkers()
    with pytest.raises(ValueError):
        FP.fit_footprint_model(X, ["P1"] * len(y), walks, groups)
    with pytest.raises(ValueError):
        FP.fit_footprint_model(X, y, walks, [g[:2] for g in groups])  # one recording per walker


def test_shared_vectors_match():
    assert FP.check_footprint_vectors(default_vector_dir()) == []


def test_vectors_detect_a_change(tmp_path):
    FP.write_footprint_vectors(tmp_path)
    assert FP.check_footprint_vectors(tmp_path) == []
    p = tmp_path / FP.VECTOR_FILE
    v = json.loads(p.read_text())
    v["onsets"][0] += 1
    v["models"][0]["walk"][1] += 0.01
    p.write_text(json.dumps(v))
    assert len(FP.check_footprint_vectors(tmp_path)) >= 2
