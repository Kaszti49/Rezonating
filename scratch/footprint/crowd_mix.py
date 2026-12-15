"""Throwaway: can one geophone tell that a known walker is in a group walking at the same time? (EXP-010)

Simulation from real passes (2026-12-14, boots rounds): floor vibration adds up, so n passes of one held-out round are
summed with random start offsets. "Present" = 1 pass of the target + n-1 passes of the other walker; "absent" = n
passes of the other walker. All walkers pass at the same distance (1 m), so no one is favoured.
CAVEAT: only two people exist, so the crowd is the other walker n times, not n different people.

Per mixture: steps found and fingerprinted by rezonating_ml.footprint on ONE channel; the step log-odds of the target
are averaged ("mean") or only the best 3 count ("top 3"). AUC = chance that a "present" mixture scores above an
"absent" one (0.5 = guessing). "x5" averages the score over 5 independent mixtures (someone walking around longer).
Models, both trained on the other rounds only: "clean" = single walks (D-033); "mixed" = a present/absent model
trained on mixtures of the same n.
Usage: python crowd_mix.py [data_root]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).parent))
from common import COUNTING, DEFAULT_ROOT, load  # noqa: E402

from rezonating_ml import footprint as fp  # noqa: E402

SEED, N_TEST, N_TRAIN, LEN, MAX_OFF = 0, 60, 40, 6000, 1000
BOOTS = ["R1", "R2", "R3", "R4", "R6", "R7", "R8"]


def passes(root: Path, ch: int) -> dict:
    out: dict = {}
    for sfx, (person, rnd) in COUNTING.items():
        if rnd not in BOOTS:
            continue
        r = load(sfx, root)
        for lb in r.labels:
            if lb["label"] == "walk":
                a, b = int(lb["i0"] / 2), int(lb["i1"] / 2)
                out.setdefault((person, rnd), []).append(r.filt[max(0, a - 200) : b + 200, ch].astype(float))
    return out


def mixture(parts: list[np.ndarray], rng) -> np.ndarray:
    y = np.zeros(LEN)
    for p in parts:
        o = int(rng.integers(0, MAX_OFF))
        n = min(len(p), LEN - o)
        y[o : o + n] += p[:n]
    return y


def feats(y: np.ndarray) -> np.ndarray:
    x = np.column_stack([y, y])
    e = fp.envelope(x)
    # fixed volt threshold: a 6 s mixture has no quiet stretch to take a floor from
    on = [fp.anchor(e, p) for p in fp.find_steps(e, fp.THR_MIN_V)]
    w = [fp.fingerprint(s) for o in on if (s := fp.step_window(x, o)) is not None]
    return np.array(w).reshape(-1, fp.N_BANDS)


def make(P, rounds, target, other, n, present, rng) -> np.ndarray:
    r = rounds[rng.integers(len(rounds))]
    k = n - 1 if present else n
    o = [P[other, r][i] for i in rng.choice(len(P[other, r]), k, replace=False)]
    if present:
        o.append(P[target, r][rng.integers(len(P[target, r]))])
    return feats(mixture(o, rng))


def fit(X, y):
    mean, scale, coef, icpt, classes = fp._lda(X, np.asarray(y))
    return lambda Z, pos: (((Z - mean) / scale) @ coef[0] + icpt[0]) * (1 if classes[1] == pos else -1)


def agg(s: np.ndarray) -> tuple[float, float]:
    return (float(s.mean()), float(np.sort(s)[-3:].mean())) if len(s) else (0.0, 0.0)


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
    for ch in (0, 1):
        P = passes(root, ch)
        print(f"== ch{ch}: AUC (clean mean, clean top3 | mixed mean, mixed top3 | mixed mean x5), steps per mixture", flush=True)
        for n in (1, 2, 3, 5):
            for target, other in (("P1", "P2"), ("P2", "P1")):
                rng = np.random.default_rng(SEED)
                res = {k: [] for k in ("cm", "ct", "mm", "mt", "m5")}
                nst = []
                for r in BOOTS:
                    tr = [q for q in BOOTS if q != r]
                    Xc, yc = [], []
                    for q in tr:
                        for who in (target, other):
                            for p in P[who, q]:
                                f = feats(mixture([p], rng))
                                Xc.append(f), yc.extend([who] * len(f))
                    clean = fit(np.concatenate(Xc), yc)
                    Xm, ym = [], []
                    for _ in range(N_TRAIN * 2):
                        for pres in (True, False):
                            f = make(P, tr, target, other, n, pres, rng)
                            Xm.append(f), ym.extend(["in" if pres else "out"] * len(f))
                    mixed = fit(np.concatenate(Xm), ym)
                    S = {True: [], False: []}
                    for pres in (True, False):
                        for _ in range(N_TEST):
                            f = make(P, [r], target, other, n, pres, rng)
                            nst.append(len(f))
                            S[pres].append(agg(clean(f, target)) + agg(mixed(f, "in")))
                    a, b = np.array(S[True]), np.array(S[False])
                    lab = [1] * len(a) + [0] * len(b)
                    for i, k in enumerate(("cm", "ct", "mm", "mt")):
                        res[k].append(roc_auc_score(lab, np.r_[a[:, i], b[:, i]]))
                    g = lambda v: v[:, 2].reshape(-1, 5).mean(1)  # noqa: E731
                    res["m5"].append(roc_auc_score([1] * 12 + [0] * 12, np.r_[g(a), g(b)]))
                m = {k: np.mean(v) for k, v in res.items()}
                print(f"  {n} walking, target {target}: {m['cm']:.2f} {m['ct']:.2f} | {m['mm']:.2f} {m['mt']:.2f} | {m['m5']:.2f}   {np.mean(nst):.1f} steps", flush=True)


if __name__ == "__main__":
    main()
