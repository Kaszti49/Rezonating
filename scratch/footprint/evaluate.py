"""Throwaway: who walked, scored honestly on day 1.

Split: leave-one-round-out. Round Rk of BOTH walkers is the test set, the other 7 rounds train; 8 folds. A round is
one recording per walker, so no step of a test recording is ever in training. The spare passes of the suppressed
recordings (_05, _08, _14) are a second test set for a model trained on all 16 counting recordings.
Per walk = one pass: mean log-probability over its steps (walk.vote_walk on log-probs).
Controls:
  * leak test: the same features on 500 ms quiet windows (no step) from the same recordings
  * noise swap: each step gets a real background snippet of the OTHER block added (start silence _01 for P1, end
    silence _24 with the 38 Hz machine for P2), so the background no longer differs by person
Usage: python evaluate.py [data_root]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import NearestCentroid
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

sys.path.insert(0, str(Path(__file__).parent))
from common import DEFAULT_ROOT, load  # noqa: E402
from fp_features import all_feats  # noqa: E402

ROUNDS = [f"R{i}" for i in range(1, 9)]
SEED = 0


def models() -> dict:
    return {
        "nearest centroid": make_pipeline(StandardScaler(), NearestCentroid()),
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=4000)),
        "LDA (Fisher, shrinkage)": make_pipeline(StandardScaler(), LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto")),
        "SVM rbf": make_pipeline(StandardScaler(), SVC(C=3.0, gamma="scale", probability=True, random_state=SEED)),
    }  # fmt: skip


def logp(model, X):
    if hasattr(model, "predict_proba"):
        try:
            return np.log(np.clip(model.predict_proba(X), 1e-6, 1)), list(model.classes_)
        except AttributeError:
            pass
    pred = model.predict(X)
    cl = list(model.classes_)
    return np.log(np.where(pred[:, None] == np.array(cl)[None], 0.99, 0.01)), cl


def score(X, y, rnd, walk_id, cond, test_mask_fn, model_fn):
    """Returns per-step and per-walk correctness arrays over all folds, plus per-condition walk accuracy."""
    step_ok, walk_rows = [], []
    for tr, te in test_mask_fn():
        m = model_fn()
        m.fit(X[tr], y[tr])
        lp, cl = logp(m, X[te])
        step_ok.append(np.array(cl)[lp.argmax(1)] == y[te])
        for w in np.unique(walk_id[te]):
            s = walk_id[te] == w
            pred = cl[int(lp[s].mean(0).argmax())]
            walk_rows.append((pred == y[te][s][0], cond[te][s][0], y[te][s][0]))
    step_ok = np.concatenate(step_ok)
    walk_ok = np.array([r[0] for r in walk_rows])
    by_cond = {c: np.mean([r[0] for r in walk_rows if r[1] == c]) for c in ("normal", "slow", "fast", "socks")}
    by_person = {p: np.mean([r[0] for r in walk_rows if r[2] == p]) for p in ("P1", "P2")}
    return step_ok.mean(), walk_ok.mean(), len(walk_ok), by_cond, by_person


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
    an = root / "_analysis"
    S = dict(np.load(an / "steps.npz"))
    F = dict(np.load(an / "features.npz"))
    y = S["person"]
    rnd = S["rnd"]
    main_m = ~S["suppressed"]
    cond = np.where(~S["shoes"], "socks", S["pace"])
    walk_id = np.char.add(np.char.add(S["sfx"], "_"), S["pass"].astype(str))

    def loro():
        for r in ROUNDS:
            yield main_m & (rnd != r), main_m & (rnd == r)

    def spare():
        yield main_m, S["suppressed"]

    sets = {
        "spec (footstep_v2 bands)": F["spec"],
        "shape (how the foot lands)": F["shape"],
        "spec + shape": np.hstack([F["spec"], F["shape"]]),
    }
    print(
        f"steps: {main_m.sum()} counting ({(main_m & (y == 'P1')).sum()} P1, {(main_m & (y == 'P2')).sum()} P2), {S['suppressed'].sum()} spare"
    )
    print(
        "baseline (majority class): per step {:.0%}, per walk {:.0%}".format(
            max(np.mean(y[main_m] == "P1"), np.mean(y[main_m] == "P2")), 0.5
        )
    )
    print("\nLEAVE-ONE-ROUND-OUT (8 folds), clean steps:")
    print(
        f"{'features':28s} {'model':24s} {'step':>5s} {'walk':>5s}  walk by condition (normal/slow/fast/socks)  by person"
    )
    for fn, X in sets.items():
        for mn in models():
            st, wk, n, bc, bp = score(X, y, rnd, walk_id, cond, loro, lambda mn=mn: models()[mn])
            print(
                f"{fn:28s} {mn:24s} {st:5.0%} {wk:5.0%}  "
                + " ".join(f"{bc[c]:4.0%}" for c in bc)
                + f"   P1 {bp['P1']:.0%} P2 {bp['P2']:.0%}"
            )

    # --- leak test: quiet 500 ms windows between passes, same spectral features ---
    rng = np.random.default_rng(SEED)
    P = np.load(an / "passes.npy", allow_pickle=True)
    qX, qy, qr = [], [], []
    from steps import envelope  # noqa: E402

    for seg in P:
        if seg["suppressed"]:
            continue
        x = seg["x"]
        env = envelope(x)
        # quiet = before the label start (inside the margin), 500 ms with the lowest envelope
        cand = [(np.median(env[i : i + 500]), i) for i in range(0, max(1, seg["a"] - 500), 50)]
        if not cand:
            continue
        _, i = min(cand)
        qX.append(all_feats(x[i : i + 500][None])["spec"][0])
        qy.append(seg["person"])
        qr.append(seg["rnd"])
    qX, qy, qr = np.array(qX), np.array(qy), np.array(qr)
    acc = []
    for r in ROUNDS:
        m = models()["logistic"]
        m.fit(qX[qr != r], qy[qr != r])
        acc.append(m.predict(qX[qr == r]) == qy[qr == r])
    print(
        f"\nLEAK TEST: quiet windows (no step), spec features, logistic, LORO: {np.concatenate(acc).mean():.0%} (chance 50 %, n={len(qy)})"
    )

    # --- noise swap: other block's real background added to every step ---
    sil = {sfx: load(sfx, root) for sfx in ("01", "24")}
    bg = {}
    for sfx, r in sil.items():
        lab = [x for x in r.labels if x["label"] == "silence"][0]
        bg[sfx] = r.filt[lab["i0"] // 2 : lab["i1"] // 2]
    W = S["windows"].astype(np.float64).copy()
    for i in range(len(W)):
        src = bg["01"] if y[i] == "P1" else bg["24"]
        o = rng.integers(0, len(src) - 500)
        W[i] += src[o : o + 500]
    F2 = all_feats(W.astype(np.float32))
    np.savez_compressed(an / "features_swap.npz", **F2)
    print("\nLEAVE-ONE-ROUND-OUT with NOISE SWAP (background equalised across people):")
    for fn, X in {"spec": F2["spec"], "spec + shape": np.hstack([F2["spec"], F2["shape"]])}.items():
        for mn in ("LDA (Fisher, shrinkage)", "SVM rbf"):
            st, wk, n, bc, bp = score(X, y, rnd, walk_id, cond, loro, lambda mn=mn: models()[mn])
            print(
                f"{fn:28s} {mn:24s} {st:5.0%} {wk:5.0%}  "
                + " ".join(f"{bc[c]:4.0%}" for c in bc)
                + f"   P1 {bp['P1']:.0%} P2 {bp['P2']:.0%}"
            )
    # strong steps only: background is < 2 % of the step
    strong = S["abs_peak"] > 10e-3
    print(f"\nstrong steps only (peak > 10 mV, {strong[main_m].sum()} steps), clean, spec + shape:")
    Xs = np.hstack([F["spec"], F["shape"]])

    def loro_strong():
        for r in ROUNDS:
            yield main_m & strong & (rnd != r), main_m & strong & (rnd == r)

    for mn in ("LDA (Fisher, shrinkage)", "SVM rbf"):
        st, wk, n, bc, bp = score(Xs, y, rnd, walk_id, cond, loro_strong, lambda mn=mn: models()[mn])
        print(
            f"{'spec + shape':28s} {mn:24s} {st:5.0%} {wk:5.0%}  "
            + " ".join(f"{bc[c]:4.0%}" for c in bc)
            + f"   P1 {bp['P1']:.0%} P2 {bp['P2']:.0%}"
        )

    print("\nSPARE PASSES (_05, _08, _14; model trained on all 16 counting recordings), spec + shape:")
    for mn in ("LDA (Fisher, shrinkage)", "SVM rbf"):
        st, wk, n, bc, bp = score(Xs, y, rnd, walk_id, cond, spare, lambda mn=mn: models()[mn])
        print(f"  {mn:24s} step {st:.0%}, walk {wk:.0%} of {n}")


if __name__ == "__main__":
    main()
