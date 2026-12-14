"""Walk-level outputs of ``footstep-id``: the pace (D-030, cadence D-032) and who walked, with ``unknown`` (D-029).

A *walk* is one pass past the device: a run of steps with no gap longer than :data:`WALK_GAP_S`.
Per step the classifier gives one score per enrolled walker; the walk's answer comes from all its steps.

Exact definitions (the firmware twin must match; vectors in ``ml/tests/vectors/walk_v2.json``)::

    Cadence (steps per minute) of a walk with step times t[0..n-1] in seconds (D-032):
        n < 3                      -> no cadence (None / null)
        sort t ascending; d[i] = t[i+1] - t[i] (n - 1 intervals)
        keep the d[i] >= 0.35 s (shorter ones are double hits: heel and toe, a scuff)
        none kept                  -> no cadence
        m = mean of the two smallest kept intervals (the one, if only one is kept)
        cadence = 60 / m
    Pace from a cadence c and the walker's limits (slow_below_spm, fast_above_spm):
        c is None                  -> no pace
        c < slow_below_spm         -> "slow"
        c > fast_above_spm         -> "fast"
        otherwise                  -> "normal"            (a cadence exactly on a limit is "normal")
    Limits of a walker with normal cadence N and the shared margins (m_slow, m_fast):
        slow_below_spm = N * (1 - m_slow),   fast_above_spm = N * (1 + m_fast)
        a known walker uses their own N; anyone else (unknown) uses the pooled N ("*").
    Walk vote over per-step scores S[step][class] (classes in the pack's order, without "unknown"):
        no steps                   -> no answer
        mean[k] = mean over steps of S[step][k]
        best = the first k with the largest mean[k];  confidence = mean[best]
        confidence < threshold     -> "unknown", else classes[best]   (equal to the threshold: named)

The Python reference is :func:`cadence_spm`, :func:`pace_of`, :func:`PaceModel.limits` and :func:`vote_walk`.

Fitting (Python only, never on the device):
- :func:`fit_pace_model`: each person's normal cadence N is the median of their ``normal`` walks; the pooled N is
  the median of everyone's ``normal`` walks. The margins are shared by everyone: every labelled walk becomes a
  ratio r = cadence / own N, and the slow (fast) limit on r is the one that best separates slow (fast) walks from
  normal ones (balanced accuracy). Fit on one day, score on another (walk-pass-v2).
- :func:`fit_unknown_threshold`: the ``unknown`` threshold from the confidences of known walkers' walks only (D-029:
  strangers are test data). The confidences must come from walks the model did not train on (for example
  leave-one-walk-out within day A); in-sample confidences are too high and the threshold would be too.

Test vectors: ``python -m rezonating_ml.walk --write`` / ``--check``.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

__all__ = [
    "CADENCE_MIN_STEPS",
    "PACES",
    "POOLED",
    "UNKNOWN",
    "VECTOR_FILE",
    "WALK_GAP_S",
    "PaceModel",
    "build_walk_vectors",
    "cadence_spm",
    "check_walk_vectors",
    "fit_pace_model",
    "fit_unknown_threshold",
    "pace_of",
    "split_walks",
    "vote_walk",
    "write_walk_vectors",
]

CADENCE_MIN_STEPS = 3  # D-030: fewer steps give no cadence
MIN_INTERVAL_S = 0.35  # D-032: shorter intervals are double hits, not steps
WALK_GAP_S = 2.0  # steps closer than this belong to one walk (the Lab's Locate page uses the same)
PACES = ("slow", "normal", "fast")
UNKNOWN = "unknown"
POOLED = "*"  # the key of everyone's pooled normal cadence
VECTOR_FILE = "walk_v2.json"  # walk_v1.json: the median cadence of D-030, kept for the firmware twin in progress
VECTOR_TOL_REL = 1e-6


def cadence_spm(step_times_s: Sequence[float] | np.ndarray) -> float | None:
    """Steps per minute from the two shortest intervals of at least 0.35 s (D-032); ``None`` below 3 steps.

    The stopping step at the end of a walk and a missed step only make intervals longer, so they are never used;
    double hits (< 0.35 s) are dropped. step_times_s: (n_steps,), seconds, any order.
    """
    t = np.sort(np.asarray(step_times_s, dtype=np.float64).ravel())
    if t.size < CADENCE_MIN_STEPS:
        return None
    d = np.diff(t)
    d = np.sort(d[d >= MIN_INTERVAL_S])
    if d.size == 0:
        return None
    return 60.0 / float(d[:2].mean())


def pace_of(cadence: float | None, slow_below_spm: float, fast_above_spm: float) -> str | None:
    """``slow``, ``normal`` or ``fast`` (strict limits: a cadence on a limit is ``normal``); ``None`` without one."""
    if cadence is None:
        return None
    if cadence < slow_below_spm:
        return "slow"
    if cadence > fast_above_spm:
        return "fast"
    return "normal"


@dataclass(frozen=True)
class PaceModel:
    """Normal cadence per person (and pooled, key ``"*"``) and the shared margins. Pseudonyms only."""

    normal_spm: Mapping[str, float]
    slow_margin: float  # slow below normal * (1 - slow_margin)
    fast_margin: float  # fast above normal * (1 + fast_margin)
    info: Mapping[str, Any] = field(default_factory=dict)  # how it was fitted (walk counts, day), not used

    def limits(self, person: str | None) -> tuple[float, float] | None:
        """(slow_below_spm, fast_above_spm) for this walker; unknown or unlisted people use the pooled cadence."""
        n = self.normal_spm.get(person) if person and person != UNKNOWN else None
        if n is None:
            n = self.normal_spm.get(POOLED)
        if n is None:
            return None
        return n * (1.0 - self.slow_margin), n * (1.0 + self.fast_margin)

    def pace(self, cadence: float | None, person: str | None) -> str | None:
        lim = self.limits(person)
        return None if lim is None else pace_of(cadence, *lim)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": 1,
            "decisions": ["D-030"],
            "normal_spm": dict(self.normal_spm),
            "slow_margin": self.slow_margin,
            "fast_margin": self.fast_margin,
            "info": dict(self.info),
        }

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> PaceModel:
        if d.get("version") != 1:
            raise ValueError(f"pace model version {d.get('version')!r}, expected 1")
        normal = {str(k): float(v) for k, v in dict(d["normal_spm"]).items()}
        sm, fm = float(d["slow_margin"]), float(d["fast_margin"])
        if not normal or any(not v > 0 for v in normal.values()) or not 0 <= sm < 1 or not fm >= 0:
            raise ValueError("pace model: normal cadences must be > 0, 0 <= slow_margin < 1, fast_margin >= 0")
        return cls(normal, sm, fm, dict(d.get("info") or {}))


def _best_split(low: np.ndarray, high: np.ndarray) -> float:
    """The cut c that best separates ``low`` (< c) from ``high`` (>= c) by balanced accuracy.

    Candidates are midpoints between neighbouring distinct values; among equally good cuts the middle one is kept.
    """
    vals = np.unique(np.concatenate([low, high]))
    if vals.size < 2:
        return float(vals[0])
    cuts = (vals[:-1] + vals[1:]) / 2.0
    score = np.array([np.mean(low < c) + np.mean(high >= c) for c in cuts])
    best = np.flatnonzero(score >= score.max() - 1e-12)
    return float(cuts[best[len(best) // 2]])


def fit_pace_model(
    cadences: Sequence[float], persons: Sequence[str], paces: Sequence[str], info: Mapping[str, Any] | None = None
) -> PaceModel:
    """Fit from labelled walks (one cadence per walk; walks without a cadence left out by the caller).

    Needs normal walks for every person and at least one slow and one fast walk overall.
    """
    c = np.asarray(cadences, dtype=np.float64)
    p = np.asarray(persons, dtype=object)
    q = np.asarray(paces, dtype=object)
    if not (len(c) == len(p) == len(q)):
        raise ValueError("cadences, persons and paces differ in length")
    if bad := set(q.tolist()) - set(PACES):
        raise ValueError(f"unknown pace labels {sorted(bad)}")
    normal = {}
    for person in sorted(set(p.tolist())):
        sel = (p == person) & (q == "normal")
        if not sel.any():
            raise ValueError(f"{person}: no normal walks, so no normal cadence")
        normal[str(person)] = float(np.median(c[sel]))
    normal[POOLED] = float(np.median(c[q == "normal"]))
    r = c / np.array([normal[str(x)] for x in p])
    if not (q == "slow").any() or not (q == "fast").any():
        raise ValueError("need slow and fast walks to set the margins")
    slow_cut = _best_split(r[q == "slow"], r[q == "normal"])
    fast_cut = _best_split(r[q == "normal"], r[q == "fast"])
    meta = {"walks": {k: int((q == k).sum()) for k in PACES}, "people": sorted(k for k in normal if k != POOLED)}
    meta.update(info or {})
    return PaceModel(normal, max(0.0, 1.0 - slow_cut), max(0.0, fast_cut - 1.0), meta)


def split_walks(step_times_s: Sequence[float] | np.ndarray, gap_s: float = WALK_GAP_S) -> list[np.ndarray]:
    """Group sorted step times into walks: a new walk starts after a gap longer than ``gap_s``."""
    t = np.sort(np.asarray(step_times_s, dtype=np.float64).ravel())
    if t.size == 0:
        return []
    cut = np.flatnonzero(np.diff(t) > gap_s) + 1
    return np.split(t, cut)


def vote_walk(
    step_scores: np.ndarray, classes: Sequence[str], threshold: float
) -> tuple[str, float] | tuple[None, None]:
    """Who walked: the class with the largest mean score over the walk's steps, or ``unknown`` below the threshold.

    step_scores: (n_steps, n_classes), float, for example class probabilities per step; ``classes`` are the enrolled
    walkers in the same order (no ``unknown`` among them). Returns (label, confidence), or (None, None) for no steps.
    """
    s = np.asarray(step_scores, dtype=np.float64)
    if s.ndim != 2 or s.shape[1] != len(classes):
        raise ValueError(f"step_scores must be (n_steps, {len(classes)}), got {s.shape}")
    if UNKNOWN in classes:
        raise ValueError("'unknown' is the reject answer, not a class to score")
    if s.shape[0] == 0:
        return None, None
    mean = s.mean(axis=0)
    best = int(np.argmax(mean))
    conf = float(mean[best])
    return (UNKNOWN if conf < threshold else str(classes[best])), conf


def fit_unknown_threshold(known_confidences: Sequence[float], keep: float = 0.9) -> float:
    """The ``unknown`` threshold: a share ``keep`` of the known walkers' walks keep their name (D-029).

    known_confidences: vote confidences of enrolled walkers' walks the model did not train on. Strangers are never
    used here. The result is one of the given confidences (the largest one with at least ``keep`` of them >= it).
    """
    c = np.sort(np.asarray(known_confidences, dtype=np.float64).ravel())
    if c.size == 0:
        raise ValueError("no known walks to set the threshold on")
    if not 0 < keep <= 1:
        raise ValueError("keep must be in (0, 1]")
    n_drop = int(np.floor((1.0 - keep) * c.size + 1e-9))
    return float(c[n_drop])


# ------------------------------------------------------------------------------------------------ test vectors


def build_walk_vectors() -> dict[str, Any]:
    """Hand-picked cases (edges on purpose) plus seeded random ones. No recording is involved."""
    rng = np.random.default_rng(2030)
    cad_cases: list[tuple[str, list[float]]] = [
        ("no steps", []),
        ("two steps: too few", [0.0, 0.55]),
        ("three steps", [10.0, 10.5, 11.1]),
        ("even interval count, unsorted", [3.3, 1.0, 2.1, 1.5, 4.0]),
        ("same time twice (zero intervals dropped)", [1.0, 1.0, 1.0, 2.0]),
        ("only double hits", [0.0, 0.2, 0.4, 0.6]),
        ("double hit and stopping step", [0.0, 0.7, 1.0, 1.72, 2.85]),
        ("exactly 0.35 s kept", [0.0, 0.35, 1.0]),
        ("slow walk 0.75 s", [0.0, 0.75, 1.5, 2.25, 3.0, 3.75]),
        ("fast walk 0.42 s", [0.0, 0.42, 0.84, 1.26, 1.68]),
        ("one missed step (long interval)", [0.0, 0.55, 1.1, 2.2, 2.75, 3.3]),
    ]
    for i in range(6):
        n = int(rng.integers(3, 12))
        d = rng.uniform(0.35, 0.9, n - 1)
        t = np.concatenate([[rng.uniform(0, 100)], d]).cumsum()
        cad_cases.append((f"random walk {i}", [float(v) for v in rng.permutation(t)]))
    pace_cases = [
        (None, 100.0, 120.0),
        (99.9, 100.0, 120.0),
        (100.0, 100.0, 120.0),
        (110.0, 100.0, 120.0),
        (120.0, 100.0, 120.0),
        (120.1, 100.0, 120.0),
    ]
    model = PaceModel({"P1": 108.0, "P2": 114.0, POOLED: 111.0}, 0.08, 0.1)
    limit_people = ["P1", "P2", UNKNOWN, "P7", None]
    vote_cases: list[tuple[str, list[list[float]], float]] = [
        ("no steps", [], 0.6),
        ("one step, sure", [[0.9, 0.1]], 0.6),
        ("tie: first class wins", [[0.5, 0.5], [0.5, 0.5]], 0.5),
        ("just below threshold", [[0.7, 0.3], [0.4, 0.6]], 0.56),
        ("equal to threshold", [[0.75, 0.25], [0.25, 0.75], [0.5, 0.5], [1.0, 0.0]], 0.625),
    ]
    for i in range(4):
        n = int(rng.integers(1, 9))
        p1 = rng.uniform(0.0, 1.0, n)
        vote_cases.append((f"random walk {i}", [[float(a), float(1.0 - a)] for a in p1], 0.52))
    return {
        "name": "walk_v2",
        "decisions": ["D-029", "D-030", "D-032"],
        "description": (__doc__ or "").split("Exact definitions", 1)[1].split("The Python reference", 1)[0].strip(),
        "generator": "python -m rezonating_ml.walk --write",
        "tolerance": {"rel": VECTOR_TOL_REL, "note": "numbers: |got - expected| <= rel * max(|expected|, 1)"},
        "cadence": [{"name": n, "step_times_s": t, "expected_spm": cadence_spm(t)} for n, t in cad_cases],
        "pace": [
            {"cadence_spm": c, "slow_below_spm": s, "fast_above_spm": f, "expected": pace_of(c, s, f)}
            for c, s, f in pace_cases
        ],
        "limits": {
            "model": model.to_dict(),
            "cases": [{"person": p, "expected": list(model.limits(p) or [])} for p in limit_people],
        },
        "vote": [
            {
                "name": n,
                "classes": ["P1", "P2"],
                "threshold": th,
                "step_scores": s,
                "expected": dict(
                    zip(("label", "confidence"), vote_walk(np.asarray(s).reshape(-1, 2), ["P1", "P2"], th), strict=True)
                ),
            }
            for n, s, th in vote_cases
        ],
    }


def _num_ok(got: float | None, exp: float | None, rel: float) -> bool:
    if got is None or exp is None:
        return got is None and exp is None
    return abs(got - exp) <= rel * max(abs(exp), 1.0)


def write_walk_vectors(out_dir: Path) -> Path:
    from .vectors import _dumps

    path = Path(out_dir) / VECTOR_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_dumps(build_walk_vectors()), encoding="utf-8")
    return path


def check_walk_vectors(vec_dir: Path) -> list[str]:
    """Run the current code on the file's inputs and compare with its expected outputs. Returns the problems."""
    path = Path(vec_dir) / VECTOR_FILE
    if not path.is_file():
        return [f"{VECTOR_FILE}: missing"]
    v = json.loads(path.read_text(encoding="utf-8"))
    rel = v["tolerance"]["rel"]
    problems: list[str] = []
    for c in v["cadence"]:
        got = cadence_spm(c["step_times_s"])
        if not _num_ok(got, c["expected_spm"], rel):
            problems.append(f"{VECTOR_FILE} cadence [{c['name']}]: {got}, expected {c['expected_spm']}")
    for c in v["pace"]:
        got = pace_of(c["cadence_spm"], c["slow_below_spm"], c["fast_above_spm"])
        if got != c["expected"]:
            problems.append(f"{VECTOR_FILE} pace [{c['cadence_spm']}]: {got}, expected {c['expected']}")
    model = PaceModel.from_dict(v["limits"]["model"])
    for c in v["limits"]["cases"]:
        got = list(model.limits(c["person"]) or [])
        if len(got) != len(c["expected"]) or not all(
            _num_ok(a, b, rel) for a, b in zip(got, c["expected"], strict=False)
        ):
            problems.append(f"{VECTOR_FILE} limits [{c['person']}]: {got}, expected {c['expected']}")
    for c in v["vote"]:
        s = np.asarray(c["step_scores"], dtype=np.float64).reshape(-1, len(c["classes"]))
        label, conf = vote_walk(s, c["classes"], c["threshold"])
        e = c["expected"]
        if label != e["label"] or not _num_ok(conf, e["confidence"], rel):
            problems.append(
                f"{VECTOR_FILE} vote [{c['name']}]: ({label}, {conf}), expected ({e['label']}, {e['confidence']})"
            )
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m rezonating_ml.walk", description="walk_v2 test vectors (D-029, D-030, D-032)"
    )
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help=f"regenerate {VECTOR_FILE}")
    mode.add_argument("--check", action="store_true", help=f"compare the current code with {VECTOR_FILE}")
    ap.add_argument("--dir", type=Path, default=None, help="vector folder (default: ml/tests/vectors)")
    args = ap.parse_args(argv)
    if args.dir is not None:
        vec_dir = args.dir
    else:
        from .vectors import default_vector_dir

        vec_dir = default_vector_dir()
    if args.write:
        print(f"wrote {write_walk_vectors(vec_dir)}")
        return 0
    problems = check_walk_vectors(vec_dir)
    for p in problems:
        print(p, file=sys.stderr)
    print("walk_v2 vectors OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
