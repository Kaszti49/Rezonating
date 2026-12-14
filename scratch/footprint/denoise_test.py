"""Throwaway: footstep_v2 with the background spectrum subtracted (spectral subtraction, a cheap Wiener stand-in).

Per pass the device knows its quiet floor: the mean |FFT| (N_FFT 1024, 500-sample windows, same as footstep_v2) of
the quietest 500 ms windows in the pass segment (its 1 s margins included). Per step and channel:
  A[k] = max(|X[k]| - ALPHA * N[k], 0), then footstep_v2's 40 bands (mean of bins, divided by their sum).
Train on clean steps denoised the same way (with their own pass's floor), test on noisy held-out passes.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from common import DEFAULT_ROOT, FS, load  # noqa: E402
from noise_test import NOISE_MV, ROUNDS, SEED, lda  # noqa: E402
from steps import K_NOISE, POST, PRE, THR_MIN_V, detect, envelope  # noqa: E402

from rezonating_ml.features_v2 import band_bins  # noqa: E402

BINS = band_bins(FS)
ALPHA = 1.5


def mag(w):  # (500, 2) -> (513, 2)
    return np.abs(np.fft.rfft(w, 1024, axis=0))


def floor_of(x, env):
    starts = range(0, len(x) - 500, 100)
    cand = sorted((np.median(env[i : i + 500]), i) for i in starts)[:4]
    return np.mean([mag(x[i : i + 500]) for _, i in cand], axis=0)


def bands(A):  # (513, 2) -> (40,)
    v = np.stack([[A[lo:hi, c].mean() if hi > lo else 0.0 for lo, hi in BINS] for c in range(A.shape[1])])
    s = v.sum(1, keepdims=True)
    return (v / np.where(s > 0, s, 1)).mean(0)


def step_feats(x, ons, nfloor, alpha):
    return np.stack([bands(np.maximum(mag(x[on - PRE : on + POST]) - alpha * nfloor, 0)) for on in ons])


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
    an = root / "_analysis"
    rng = np.random.default_rng(SEED)
    bg = []
    for sfx in ("01", "24"):
        r = load(sfx, root)
        lab = [x for x in r.labels if x["label"] == "silence"][0]
        b = r.filt[lab["i0"] // 2 : lab["i1"] // 2].astype(np.float64)
        bg.append(b / b.std())
    P = [p for p in np.load(an / "passes.npy", allow_pickle=True) if not p["suppressed"]]

    def noise_like(n, rms_v):
        src = bg[rng.integers(0, 2)]
        o = rng.integers(0, len(src) - n)
        return src[o : o + n] * rms_v

    # clean training features per pass, plain (alpha 0) and denoised
    clean = {}
    for i, p in enumerate(P):
        x = p["x"].astype(np.float64)
        env = envelope(x)
        ons = [on for on, _ in detect(env, p["a"], p["b"], THR_MIN_V) if on - PRE >= 0 and on + POST <= len(x)]
        if ons:
            nf = floor_of(x, env)
            clean[i] = {0.0: step_feats(x, ons, nf, 0.0), ALPHA: step_feats(x, ons, nf, ALPHA)}

    print(f"Fisher-LDA, walk accuracy on noisy held-out passes (leave-one-round-out), alpha={ALPHA}")
    print(f"{'noise rms':>9s} {'plain bands':>12s} {'bg subtracted':>14s} {'walks':>6s}")
    for nmv in NOISE_MV:
        res = {0.0: [], ALPHA: []}
        n_w = 0
        for r in ROUNDS:
            tr = [i for i in clean if P[i]["rnd"] != r]
            mdl = {}
            for a in (0.0, ALPHA):
                X = np.vstack([clean[i][a] for i in tr])
                yy = np.concatenate([[P[i]["person"]] * len(clean[i][a]) for i in tr])
                mdl[a] = lda().fit(X, yy)
            for p in [p for p in P if p["rnd"] == r]:
                x = p["x"].astype(np.float64)
                if nmv > 0:
                    x = x + noise_like(len(x), nmv * 1e-3)
                env = envelope(x)
                meds = [np.median(env[i : i + 200]) for i in range(0, len(env) - 200, 100)]
                thr = max(THR_MIN_V, K_NOISE * float(np.percentile(meds, 10)))
                ons = [on for on, _ in detect(env, p["a"], p["b"], thr) if on - PRE >= 0 and on + POST <= len(x)]
                if not ons:
                    continue
                n_w += 1
                nf = floor_of(x, env)
                for a in (0.0, ALPHA):
                    Xs = step_feats(x, ons, nf, a)
                    lp = np.log(np.clip(mdl[a].predict_proba(Xs), 1e-6, 1)).mean(0)
                    res[a].append(mdl[a].classes_[lp.argmax()] == p["person"])
        print(f"{nmv:7.1f}mV {np.mean(res[0.0]):12.0%} {np.mean(res[ALPHA]):14.0%} {n_w // 2:6d}")


if __name__ == "__main__":
    main()
