"""Throwaway: (1) open-set scorer variants, (2) recognising us in noise.

(1) Same stranger proxy as openset_pace.py (enrol one walker, the other is the stranger, leave-one-round-out), with
    two scorers: Gaussian template (shrunk Mahalanobis) and k-NN (mean distance to the 7 nearest enrolled steps,
    standardised features). Reported as AUC per walk, both directions.
(2) Noise: each held-out pass (leave-one-round-out) gets real background added: the start-silence (_01) and the
    end-silence (_24) recordings, scaled so the added noise has rms 0.1 ... 3 mV in 5-400 Hz (native background is
    about 0.12 mV; steps peak at 2-350 mV). Steps are re-detected on the noisy pass (threshold follows the noise
    floor, as a device would), then identified by Fisher-LDA trained (a) on clean steps, (b) on noise-augmented
    steps. Reported: share of the clean steps still found, false steps per pass, walk accuracy.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from sklearn.covariance import LedoitWolf
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).parent))
from common import DEFAULT_ROOT, load  # noqa: E402
from fp_features import all_feats  # noqa: E402
from steps import K_NOISE, POST, PRE, THR_MIN_V, detect, envelope  # noqa: E402

ROUNDS = [f"R{i}" for i in range(1, 9)]
SEED = 0
NOISE_MV = [0.0, 0.3, 1.0, 2.0, 3.0]


def gauss_scorer(Xtr):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    P = LedoitWolf().fit((Xtr - mu) / sd).precision_
    return lambda X: np.einsum("ij,jk,ik->i", (X - mu) / sd, P, (X - mu) / sd) / X.shape[1]


def knn_scorer(Xtr, k=7):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    Z = (Xtr - mu) / sd

    def f(X):
        D = np.sqrt((((X - mu) / sd)[:, None, :] - Z[None]) ** 2).sum(-1)
        return np.sort(D, 1)[:, :k].mean(1)

    return f


def lda():
    return make_pipeline(StandardScaler(), LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto"))


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
    an = root / "_analysis"
    S = dict(np.load(an / "steps.npz"))
    F = dict(np.load(an / "features.npz"))
    y, rnd = S["person"], S["rnd"]
    main_m = ~S["suppressed"]
    walk_id = np.char.add(np.char.add(S["sfx"], "_"), S["pass"].astype(str))

    print("OPEN SET scorers, AUC per walk (1.0 = strangers always farther than own held-out walks):")
    for fname, X in (("spec", F["spec"]), ("spec+shape", np.hstack([F["spec"], F["shape"]]))):
        for sname, mk in (("gauss", gauss_scorer), ("kNN-7", knn_scorer)):
            res = []
            for enrolled, stranger in (("P1", "P2"), ("P2", "P1")):
                own, strg = [], []
                for r in ROUNDS:
                    sc = mk(X[main_m & (y == enrolled) & (rnd != r)])
                    for who, lst in ((enrolled, own), (stranger, strg)):
                        m = main_m & (y == who) & (rnd == r)
                        d = sc(X[m])
                        lst += [d[walk_id[m] == w].mean() for w in np.unique(walk_id[m])]
                res.append(roc_auc_score([0] * len(own) + [1] * len(strg), own + strg))
            print(f"  {fname:11s} {sname:6s}: enrol P1 {res[0]:.2f}, enrol P2 {res[1]:.2f}")

    # ---------------- noise ----------------
    rng = np.random.default_rng(SEED)
    bg = []
    for sfx in ("01", "24"):
        r = load(sfx, root)
        lab = [x for x in r.labels if x["label"] == "silence"][0]
        b = r.filt[lab["i0"] // 2 : lab["i1"] // 2].astype(np.float64)
        bg.append(b / b.std())  # unit rms, real spectrum and real two-channel correlation
    P = [p for p in np.load(an / "passes.npy", allow_pickle=True) if not p["suppressed"]]

    def noise_like(n, rms_v):
        src = bg[rng.integers(0, 2)]
        o = rng.integers(0, len(src) - n)
        return src[o : o + n] * rms_v

    # noise-augmented training features: every training step also seen with 0.3-3 mV of added background
    Waug = S["windows"].astype(np.float64) + np.stack(
        [noise_like(500, rng.choice([0.3e-3, 1e-3, 3e-3])) for _ in range(len(y))]
    )
    Faug = all_feats(Waug.astype(np.float32))["spec"]

    print("\nNOISE: real background scaled up and added to the held-out passes; Fisher-LDA on footstep_v2 bands")
    print(
        f"{'noise rms':>9s} {'SNR*':>6s} {'steps found':>11s} {'false/pass':>10s} {'walk acc (clean-trained)':>25s} {'walk acc (noise-trained)':>25s} {'walks w/ steps':>14s}"
    )
    for nmv in NOISE_MV:
        found, false, ok_c, ok_a, n_w, n_all = [], [], [], [], 0, 0
        for r in ROUNDS:
            tr = main_m & (rnd != r)
            m_clean = lda().fit(F["spec"][tr], y[tr])
            m_aug = lda().fit(np.vstack([F["spec"][tr], Faug[tr]]), np.concatenate([y[tr], y[tr]]))
            for p in [p for p in P if p["rnd"] == r]:
                n_all += 1
                x = p["x"].astype(np.float64)
                if nmv > 0:
                    x = x + noise_like(len(x), nmv * 1e-3)
                env = envelope(x)
                meds = [np.median(env[i : i + 200]) for i in range(0, len(env) - 200, 100)]
                thr = max(THR_MIN_V, K_NOISE * float(np.percentile(meds, 10)))
                st = [(on, pk) for on, pk in detect(env, p["a"], p["b"], thr) if on - PRE >= 0 and on + POST <= len(x)]
                # clean reference steps of this pass
                ref = S["t_s"][(S["sfx"] == p["sfx"]) & (S["pass"] == p["k"])]
                ref_on = np.round((ref - ref.min()) * 1000).astype(int) if len(ref) else np.array([], int)
                det_on = np.array([on for on, _ in st])
                if len(ref) and len(det_on):
                    # align: clean onsets in pass coordinates = detected clean onsets (same code path at 0 noise)
                    clean_env = envelope(p["x"].astype(np.float64))
                    cst = np.array([on for on, _ in detect(clean_env, p["a"], p["b"], THR_MIN_V if True else 0)])
                    hit = np.array([np.any(np.abs(det_on - c) < 50) for c in cst]) if len(cst) else np.array([])
                    found += hit.tolist()
                    false.append(
                        int(np.sum([not np.any(np.abs(cst - d) < 50) for d in det_on])) if len(cst) else len(det_on)
                    )
                elif len(ref):
                    found += [False] * len(ref)
                    false.append(0)
                if not st:
                    continue
                n_w += 1
                W = np.stack([x[on - PRE : on + POST] for on, _ in st]).astype(np.float32)
                Xs = all_feats(W)["spec"]
                for mdl, acc in ((m_clean, ok_c), (m_aug, ok_a)):
                    lp = np.log(np.clip(mdl.predict_proba(Xs), 1e-6, 1)).mean(0)
                    acc.append(mdl.classes_[lp.argmax()] == p["person"])
        snr = 20 * np.log10(0.030 / (nmv * 1e-3)) if nmv else np.inf
        print(
            f"{nmv:7.1f}mV {snr:5.0f}dB {np.mean(found):10.0%} {np.mean(false):10.2f} {np.mean(ok_c):24.0%} {np.mean(ok_a):24.0%} {n_w:6d} of {n_all}"
        )
    print("*SNR against a typical 30 mV step (median peak); far steps are 2-10 mV, so their SNR is 10-20 dB lower")


if __name__ == "__main__":
    main()
