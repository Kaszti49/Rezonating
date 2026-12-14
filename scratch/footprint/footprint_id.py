"""Throwaway prototype of the footstep-id chain on our floor: enrol walkers, then name the walker and pace of every walk.

  enrol    python footprint_id.py enrol [--exclude R8] [--root DATA_ROOT] [--out model.json]
           Day-1 walk labels (walk-pass-v2) -> step fingerprints -> Fisher-LDA (shrinkage) over footstep_v2 bands,
           the unknown threshold from leave-one-round-out walk confidences (walk.fit_unknown_threshold, keep 0.9),
           and the pace model (walk.fit_pace_model) on the missed-step-aware cadence. Also writes a per-step table
           (held-out predictions) to <root>/_analysis/steps_fingerprint.csv.
  identify python footprint_id.py identify SESSION_DIR [--model model.json]
           Every step in the recording (noise-floor detector), walks = steps closer than 2 s, one answer per walk.

The model file holds pseudonyms only. Names come from the Lab's private name list, never from here.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).parent))
from common import DEFAULT_ROOT, FS, PACK  # noqa: E402
from fp_features import all_feats  # noqa: E402
from steps import K_NOISE, POST, PRE, THR_MIN_V, detect, envelope  # noqa: E402

from rezonating_ml.io import read_wav  # noqa: E402
from rezonating_ml.pipeline import run_pipeline  # noqa: E402
from rezonating_ml.walk import PaceModel, fit_pace_model, fit_unknown_threshold, split_walks, vote_walk  # noqa: E402

MIN_IV_S = 0.35  # intervals shorter than this are double hits (heel + toe, scuff), not steps


def cadence(t: np.ndarray) -> float | None:
    """Missed-step-aware cadence: 60 / mean of the two shortest intervals >= 0.35 s (one if only one); >= 3 steps."""
    t = np.sort(np.asarray(t, float))
    if len(t) < 3:
        return None
    d = np.diff(t)
    d = np.sort(d[d >= MIN_IV_S])
    return 60.0 / float(d[:2].mean()) if len(d) else None


class Lda:
    def __init__(self, d: dict | None = None):
        if d:
            self.mu, self.sc = np.array(d["mean"]), np.array(d["scale"])
            self.w, self.b, self.classes = np.array(d["coef"]), float(d["intercept"]), list(d["classes"])

    def fit(self, X, y):
        s = StandardScaler().fit(X)
        m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto").fit(s.transform(X), y)
        self.mu, self.sc, self.w, self.b, self.classes = (
            s.mean_,
            s.scale_,
            m.coef_[0],
            float(m.intercept_[0]),
            [str(c) for c in m.classes_],
        )
        return self

    def proba(self, X):  # (n, 2), columns in self.classes order
        p1 = 1.0 / (1.0 + np.exp(-(((X - self.mu) / self.sc) @ self.w + self.b)))
        return np.column_stack([1 - p1, p1])

    def to_dict(self):
        return {
            "mean": self.mu.tolist(),
            "scale": self.sc.tolist(),
            "coef": self.w.tolist(),
            "intercept": self.b,
            "classes": self.classes,
        }


def walk_answer(lda: Lda, X: np.ndarray, thr: float):
    return vote_walk(lda.proba(X), lda.classes, thr)


def enrol(args) -> None:
    an = args.root / "_analysis"
    S = dict(np.load(an / "steps.npz"))
    F = dict(np.load(an / "features.npz"))
    X, y, rnd = F["spec"], S["person"], S["rnd"]
    use = ~S["suppressed"] & ~np.isin(rnd, args.exclude)
    rounds = sorted(str(r) for r in set(rnd[use]))
    walk_id = np.char.add(np.char.add(S["sfx"], "_"), S["pass"].astype(str))
    # held-out walk confidences -> unknown threshold; held-out step predictions -> table
    conf, held = [], {}
    for r in rounds:
        m = Lda().fit(X[use & (rnd != r)], y[use & (rnd != r)])
        te = np.flatnonzero(use & (rnd == r))
        p = m.proba(X[te])
        for i, row in zip(te, p):
            held[i] = row
        for w in np.unique(walk_id[te]):
            _, c = vote_walk(p[walk_id[te] == w], m.classes, 0.0)
            conf.append(c)
    thr = fit_unknown_threshold(conf, keep=0.9)
    lda = Lda().fit(X[use], y[use])
    keys = sorted({(s, k) for s, k in zip(S["sfx"][use], S["pass"][use])})
    cads, pers, paces = [], [], []
    for s, k in keys:
        mm = (S["sfx"] == s) & (S["pass"] == k)
        c = cadence(S["t_s"][mm])
        if c is not None:
            cads.append(c)
            pers.append(y[mm][0])
            paces.append("normal" if not S["shoes"][mm][0] else S["pace"][mm][0])
    pm = fit_pace_model(cads, pers, paces, info={"cadence": "two shortest intervals >= 0.35 s", "day": "2026-12-14"})
    model = {
        "version": 0,
        "features": "footstep_v2 bands 0-39, mean of the two channels",
        "detector": {"hp_hz": 30, "k_noise": K_NOISE, "thr_min_v": THR_MIN_V, "pre": PRE, "post": POST},
        "lda": lda.to_dict(),
        "unknown_threshold": thr,
        "pace": pm.to_dict(),
        "trained_on": {"rounds": rounds, "steps": int(use.sum()), "excluded": args.exclude},
    }
    args.out.write_text(json.dumps(model, indent=1), encoding="utf-8")
    print(f"enrolled {lda.classes} from {use.sum()} steps, rounds {rounds}; unknown below confidence {thr:.3f}")
    print(
        f"pace: normal { ({k: round(v, 1) for k, v in pm.normal_spm.items()}) } spm, slow < -{pm.slow_margin:.0%}, fast > +{pm.fast_margin:.0%}"
    )
    print(f"model -> {args.out}")
    cols = [
        "session",
        "person",
        "round",
        "pace",
        "shoes",
        "pass",
        "step",
        "t_s",
        "peak_mV",
        "clipped",
        "heldout_P1",
        "heldout_P2",
    ]
    with open(an / "steps_fingerprint.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(cols + [f"band_{5 * b}_{5 * b + 5}Hz" for b in range(40)])
        for i in range(len(y)):
            p = held.get(i)
            wr.writerow([S["sfx"][i], y[i], rnd[i], S["pace"][i], S["shoes"][i], S["pass"][i], S["step"][i], f"{S['t_s'][i]:.3f}",
                         f"{1e3 * S['abs_peak'][i]:.2f}", S["clipped"][i], "" if p is None else f"{p[0]:.3f}", "" if p is None else f"{p[1]:.3f}"]
                        + [f"{v:.5f}" for v in X[i]])  # fmt: skip
    print(f"per-step table -> {an / 'steps_fingerprint.csv'}")


def identify(args) -> None:
    model = json.loads(args.model.read_text(encoding="utf-8"))
    lda, thr, pm = Lda(model["lda"]), model["unknown_threshold"], PaceModel.from_dict(model["pace"])
    d = Path(args.session)
    side = json.loads(next(d.glob("*.adc.json")).read_text(encoding="utf-8"))
    codes, _ = read_wav(next(d.glob("*.adc.wav")))
    x = codes.astype(np.float64) * np.array([c["scale"] for c in side["channels"]])
    filt = np.stack([run_pipeline(PACK, x[:, c].astype(np.float32)).filtered for c in range(2)], 1).astype(np.float64)
    env = envelope(filt)
    meds = [np.median(env[i : i + 1000]) for i in range(0, len(env) - 1000, 500)]
    floor = float(np.percentile(meds, 10))
    st = [
        (on, pk)
        for on, pk in detect(env, 0, len(env), max(THR_MIN_V, K_NOISE * floor))
        if on - PRE >= 0 and on + POST <= len(filt)
    ]
    if not st:
        print("no steps")
        return
    on = np.array([o for o, _ in st])
    Xs = all_feats(np.stack([filt[o - PRE : o + POST] for o in on]).astype(np.float32))["spec"]
    t = on / FS
    print(f"{side['session']}: {len(on)} steps, noise floor {1e3 * floor:.3f} mV")
    labels = [lab for lab in side["labels"] if lab["label"] == "walk"]
    for w in split_walks(t):
        m = np.isin(t, w)
        who, conf = walk_answer(lda, Xs[m], thr)
        c = cadence(w)
        pace = pm.pace(c, who) if c else None
        truth = [
            lab
            for lab in labels
            if lab["t0"] - 0.5 <= w[0] <= lab["t1"] + 0.5 or lab["t0"] - 0.5 <= w[-1] <= lab["t1"] + 0.5
        ]
        tr = f"   label: {truth[0]['person']} {truth[0]['pace']}" if truth else "   (unlabelled: turn / walking back)"
        cs = f"{c:5.1f} spm" if c else "   -    "
        print(
            f"  {w[0]:7.1f}-{w[-1]:6.1f} s  {len(w):2d} steps  {who:7s} (conf {conf:.2f}) · {pace or 'no pace':6s} {cs}{tr}"
        )


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("enrol")
    e.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    e.add_argument("--exclude", nargs="*", default=[])
    e.add_argument("--out", type=Path, default=DEFAULT_ROOT / "_analysis" / "footprint_model.json")
    i = sub.add_parser("identify")
    i.add_argument("session")
    i.add_argument("--model", type=Path, default=DEFAULT_ROOT / "_analysis" / "footprint_model.json")
    a = ap.parse_args()
    enrol(a) if a.cmd == "enrol" else identify(a)


if __name__ == "__main__":
    main()
