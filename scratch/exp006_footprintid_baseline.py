"""EXP-006: person ID on the public FootprintID data with our footstep-id chain (throwaway script, scratch/).

Usage:
    .venv/Scripts/python.exe scratch/exp006_footprintid_baseline.py <People.mat> [--out results.json]

Chain: packs/footstep-id/pack.json (dsp 5-400 Hz, STA/LTA, 100+400 ms windows) on each trace at 1000 Hz (decimator
bypassed), then two feature sets on the same windows:
  v1   = footstep_v1 (13 features, rezonating_ml.features; what the pack uses)
  sv5  = Stanford-style: mean FFT amplitude in each 5 Hz band 0-200 Hz (40), divided by their sum, plus the log sum
         (Dong, Fagert, Noh 2023). Candidate only; not shared code (Tier 1 would need a decision).
Scores per step and per walk (mean log-probability over the walk's steps). Split: GroupKFold by walk, so no walk
is in train and test. All traces are one dataset session (no day split exists in FootprintID).
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ml" / "src"))

from rezonating_ml.footprintid import FS_HZ, load_traces  # noqa: E402
from rezonating_ml.pipeline import run_pipeline  # noqa: E402

PACK = ROOT / "packs" / "footstep-id" / "pack.json"
N_FFT = 1000  # 1 Hz bins at 1000 Hz
SEED = 0


def sv5(window: np.ndarray) -> np.ndarray:
    a = np.abs(np.fft.rfft(window.astype(np.float64), N_FFT))
    bands = a[:200].reshape(40, 5).mean(axis=1)
    s = bands.sum()
    frac = bands / s if s > 0 else np.zeros(40)
    return np.concatenate([frac, [np.log(s + 1e-12)]]).astype(np.float32)


def extract(traces):
    rows_v1, rows_sv5, meta = [], [], []
    n_events = []
    for tr in traces:
        x = tr.x - np.float32(np.median(tr.x[: int(FS_HZ)]))
        out = run_pipeline(PACK, x, input_fs_hz=FS_HZ)
        n_events.append(0 if out.feature_windows is None else len(out.feature_windows))
        if out.features is None or len(out.feature_windows) == 0:
            continue
        for f, ev in zip(out.features, out.feature_windows, strict=True):
            rows_v1.append(f)
            rows_sv5.append(sv5(out.filtered[ev.start : ev.end]))
            meta.append((tr.person, tr.sensor, tr.speed, tr.walk_id))
    return np.array(rows_v1), np.array(rows_sv5), meta, np.array(n_events)


MODELS = {
    "logreg": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, random_state=SEED)),
    "svm_rbf": lambda: make_pipeline(StandardScaler(), SVC(kernel="rbf", C=10, gamma="scale", probability=True, random_state=SEED)),
}


def cv_scores(X, y, walks, model_name, n_splits=5, keep_frac=(1.0, 0.8, 0.5)):
    """Per-step and per-walk accuracy, pooled over GroupKFold folds; majority baseline on the same folds."""
    gkf = GroupKFold(n_splits=n_splits)
    step_ok, base_ok = [], []
    walk_rows = []  # (true, pred, confidence)
    for tr_idx, te_idx in gkf.split(X, y, walks):
        m = MODELS[model_name]()
        m.fit(X[tr_idx], y[tr_idx])
        proba = np.clip(m.predict_proba(X[te_idx]), 1e-9, 1.0)
        cls = m.classes_
        step_ok.extend(cls[np.argmax(proba, axis=1)] == y[te_idx])
        d = DummyClassifier(strategy="most_frequent").fit(X[tr_idx], y[tr_idx])
        base_ok.extend(d.predict(X[te_idx]) == y[te_idx])
        te_walks = walks[te_idx]
        for w in np.unique(te_walks):
            sel = te_walks == w
            lp = np.log(proba[sel]).mean(axis=0)
            p = np.exp(lp - lp.max())
            p /= p.sum()
            walk_rows.append((y[te_idx][sel][0], cls[np.argmax(p)], float(p.max()), int(sel.sum())))
    wt = np.array([r[0] for r in walk_rows])
    wp = np.array([r[1] for r in walk_rows])
    wc = np.array([r[2] for r in walk_rows])
    res = {
        "steps": int(len(step_ok)),
        "walks": int(len(walk_rows)),
        "step_acc": float(np.mean(step_ok)),
        "step_majority": float(np.mean(base_ok)),
        "walk_acc": float(np.mean(wt == wp)),
        "median_steps_per_walk": float(np.median([r[3] for r in walk_rows])),
    }
    for k in keep_frac:
        if k < 1.0:
            thr = np.quantile(wc, 1 - k)
            sel = wc >= thr
            res[f"walk_acc_keep{int(k * 100)}"] = float(np.mean(wt[sel] == wp[sel]))
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mat")
    ap.add_argument("--out", default=None)
    ap.add_argument("--combos", type=int, default=30, help="3-person groups to score (seeded sample of the 120)")
    args = ap.parse_args()
    t0 = time.time()
    traces = load_traces(args.mat, gain_x=2000)
    Xv1, Xs, meta, n_events = extract(traces)
    person = np.array([m[0] for m in meta])
    sensor = np.array([m[1] for m in meta])
    speed = np.array([m[2] for m in meta])
    walks = np.array([m[3] for m in meta])
    report = {
        "traces": len(traces),
        "steps": int(len(meta)),
        "events_per_trace_median": float(np.median(n_events)),
        "traces_without_steps": int(np.sum(n_events == 0)),
        "per_sensor": {},
        "three_people": {},
        "cross_speed": {},
    }
    print(f"loaded {len(traces)} traces, {len(meta)} steps, {time.time() - t0:.0f} s", flush=True)

    # 1) 10 people, each sensor on its own (our device sits in one spot), all speeds mixed
    for s in range(1, 6):
        sel = sensor == s
        if sel.sum() < 100:
            continue
        r = {}
        for feat, X in (("v1", Xv1), ("sv5", Xs)):
            for mname in ("logreg", "svm_rbf"):
                r[f"{feat}_{mname}"] = cv_scores(X[sel], person[sel], walks[sel], mname)
                print(f"sensor {s} {feat} {mname}: {r[f'{feat}_{mname}']}", flush=True)
        report["per_sensor"][s] = r

    # 1b) confound check: the same features on the quietest 500 ms of each trace (no step in it). If these still name
    # the person well above chance, recording-session cues (background noise of each person's block) leak into the
    # step scores too.
    qX, qp, qs, qw = [], [], [], []
    for tr in traces:
        x = tr.x - np.float32(np.median(tr.x[: int(FS_HZ)]))
        out = run_pipeline(PACK, x, input_fs_hz=FS_HZ)
        f = out.filtered
        n = 500
        if f.size < 4 * n:
            continue
        blocks = f[: (f.size // n) * n].reshape(-1, n)
        blocks = blocks[2:]  # skip the filter start-up
        q = blocks[np.argmin((blocks.astype(np.float64) ** 2).mean(axis=1))]
        qX.append(sv5(q))
        qp.append(tr.person)
        qs.append(tr.sensor)
        qw.append(tr.walk_id)
    qX, qp, qs, qw = np.array(qX), np.array(qp), np.array(qs), np.array(qw)
    report["quiet_windows"] = {}
    for s in (1, 5):
        sel = qs == s
        r = cv_scores(qX[sel], qp[sel], qw[sel], "svm_rbf")
        report["quiet_windows"][s] = {"acc": r["step_acc"], "majority": r["step_majority"], "n": r["steps"]}
        print(f"quiet windows sensor {s}: {report['quiet_windows'][s]}", flush=True)

    # 2) 3 people (the Charter goal): a seeded sample of 3-person groups, one sensor at a time
    all_combos = list(itertools.combinations(range(1, 11), 3))
    rng = np.random.default_rng(SEED)
    combos = [all_combos[i] for i in sorted(rng.choice(len(all_combos), size=min(args.combos, 120), replace=False))]
    for s in range(1, 6):
        accs = {k: [] for k in ("v1_logreg_walk", "sv5_logreg_walk", "sv5_svm_rbf_walk", "sv5_svm_rbf_step")}
        for c in combos:
            sel = (sensor == s) & np.isin(person, c)
            if sel.sum() < 60 or len(np.unique(person[sel])) < 3:
                continue
            a = cv_scores(Xv1[sel], person[sel], walks[sel], "logreg")
            b = cv_scores(Xs[sel], person[sel], walks[sel], "logreg")
            c2 = cv_scores(Xs[sel], person[sel], walks[sel], "svm_rbf")
            accs["v1_logreg_walk"].append(a["walk_acc"])
            accs["sv5_logreg_walk"].append(b["walk_acc"])
            accs["sv5_svm_rbf_walk"].append(c2["walk_acc"])
            accs["sv5_svm_rbf_step"].append(c2["step_acc"])
        report["three_people"][s] = {
            k: {"mean": float(np.mean(v)), "min": float(np.min(v)), "p10": float(np.percentile(v, 10)), "n": len(v)}
            for k, v in accs.items()
            if v
        }
        print(f"3 people sensor {s}: {report['three_people'][s]}", flush=True)

    # 3) speed: train on mu and self-selected (speeds 1, 8), test on the other speeds, 10 people, svm on sv5
    for s in range(1, 6):
        tr = (sensor == s) & np.isin(speed, (1, 8))
        if tr.sum() < 100:
            continue
        m = MODELS["svm_rbf"]().fit(Xs[tr], person[tr])
        out = {}
        for k in range(2, 8):
            te = (sensor == s) & (speed == k)
            if te.sum() == 0:
                continue
            proba = np.clip(m.predict_proba(Xs[te]), 1e-9, 1)
            ok_w = []
            for w in np.unique(walks[te]):
                sw = walks[te] == w
                ok_w.append(m.classes_[np.argmax(np.log(proba[sw]).mean(axis=0))] == person[te][sw][0])
            out[k] = {"step_acc": float(np.mean(m.classes_[np.argmax(proba, 1)] == person[te])), "walk_acc": float(np.mean(ok_w))}
        report["cross_speed"][s] = out
        print(f"cross speed sensor {s}: {out}", flush=True)

    report["runtime_s"] = round(time.time() - t0)
    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
