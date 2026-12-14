"""Throwaway: (1) is it one of us at all? (2) pace.

(1) Open set. Each enrolled walker gets a template: mean and shrunk covariance (Ledoit-Wolf) of their training steps'
    features. A walk's distance to a walker = mean over its steps of the squared Mahalanobis distance / n_features.
    Stranger proxy with two people: enrol ONE walker, the other plays the stranger (both directions). Leave-one-round-
    out: the enrolled walker's held-out round must be accepted, all of the stranger's walks rejected. The threshold
    is the 90th percentile of the enrolled walker's held-out-round distances in the OTHER folds (never the test fold).
    Also: coin taps next to the case (2026-11-26 _03/_04, no person) must be rejected.
(2) Pace. walk.cadence_spm (median interval, shared code) vs a missed-step-aware period: the T in 0.35-1.3 s that best
    explains all intervals as whole multiples of T. walk.fit_pace_model leave-one-round-out.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from sklearn.covariance import LedoitWolf
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).parent))
from common import DEFAULT_ROOT  # noqa: E402
from fp_features import all_feats  # noqa: E402
from steps import PRE, POST, detect, envelope  # noqa: E402

from rezonating_ml.io import read_wav  # noqa: E402
from rezonating_ml.pipeline import run_pipeline  # noqa: E402
from rezonating_ml.walk import cadence_spm, fit_pace_model  # noqa: E402

ROUNDS = [f"R{i}" for i in range(1, 9)]


class Template:
    def fit(self, X):
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-9
        Z = (X - self.mu) / self.sd
        self.P = LedoitWolf().fit(Z).precision_
        return self

    def dist(self, X):
        Z = (X - self.mu) / self.sd
        return np.einsum("ij,jk,ik->i", Z, self.P, Z) / X.shape[1]


def robust_cadence(t: np.ndarray) -> float | None:
    t = np.sort(t)
    if len(t) < 3:
        return None
    d = np.diff(t)
    Ts = np.linspace(0.35, 1.3, 400)
    cost = [
        np.sum(
            np.minimum(np.abs(d / T - np.round(d / T)), 0.5) ** 2 * (np.round(d / T) >= 1) + (np.round(d / T) < 1) * 1.0
        )
        for T in Ts
    ]
    # prefer the longest period with near-minimal cost (a period of T/2 also explains everything)
    c = np.array(cost)
    ok = np.flatnonzero(c <= c.min() + 0.02)
    return 60.0 / Ts[ok.max()]


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
    an = root / "_analysis"
    S = dict(np.load(an / "steps.npz"))
    F = dict(np.load(an / "features.npz"))
    X = F["spec"]
    y, rnd = S["person"], S["rnd"]
    main_m = ~S["suppressed"]
    walk_id = np.char.add(np.char.add(S["sfx"], "_"), S["pass"].astype(str))

    def walk_dist(tmpl, mask):
        d = tmpl.dist(X[mask])
        ids = walk_id[mask]
        return {w: float(d[ids == w].mean()) for w in np.unique(ids)}

    # coin taps (no person), 2026-11-26 _03 / _04
    tapX = []
    for s in ("03", "04"):
        d = root / f"2026-11-26_office_pc-10_{s}"
        import json

        side = json.loads((d / f"2026-11-26_office_pc-10_{s}.adc.json").read_text())
        codes, _ = read_wav(d / f"2026-11-26_office_pc-10_{s}.adc.wav")
        x = codes.astype(np.float64) * np.array([c["scale"] for c in side["channels"]])
        filt = np.stack(
            [
                run_pipeline(
                    root.parent / "Rezonating" / "packs" / "footstep-id" / "pack.json"
                    if False
                    else __import__("common").PACK,
                    x[:, c].astype(np.float32),
                ).filtered
                for c in range(2)
            ],
            1,
        )
        env = envelope(filt)
        for on, pk in detect(env, 2000, len(env) - 1000, 1.5e-3):
            if on + POST <= len(filt):
                tapX.append(filt[on - PRE : on + POST])
    tapF = all_feats(np.array(tapX, dtype=np.float32))["spec"] if tapX else np.zeros((0, X.shape[1]))
    print(f"coin-tap events found: {len(tapF)}")

    print("\nOPEN SET (stranger proxy), spec features, per walk, leave-one-round-out:")
    for enrolled, stranger in (("P1", "P2"), ("P2", "P1")):
        # held-out distances of the enrolled walker per fold, to set thresholds without the test fold
        own = {}
        for r in ROUNDS:
            t = Template().fit(X[main_m & (y == enrolled) & (rnd != r)])
            own[r] = walk_dist(t, main_m & (y == enrolled) & (rnd == r))
        acc_own, rej_str, rej_tap, auc_s, auc_l = [], [], [], [], []
        for r in ROUNDS:
            thr = np.percentile([v for rr, d in own.items() if rr != r for v in d.values()], 90)
            t = Template().fit(X[main_m & (y == enrolled) & (rnd != r)])
            mine = list(own[r].values())
            strg = list(walk_dist(t, main_m & (y == stranger) & (rnd == r)).values())
            acc_own += [v <= thr for v in mine]
            rej_str += [v > thr for v in strg]
            auc_s.append((mine, strg))
            if len(tapF):
                rej_tap.append(np.mean(t.dist(tapF) > thr))
        allm = [v for a, _ in auc_s for v in a]
        alls = [v for _, b in auc_s for v in b]
        auc = roc_auc_score([0] * len(allm) + [1] * len(alls), allm + alls)
        print(
            f"  enrol {enrolled}, stranger {stranger}: own walks accepted {np.mean(acc_own):.0%}, stranger walks rejected {np.mean(rej_str):.0%}, AUC {auc:.2f}; single coin taps rejected {np.mean(rej_tap):.0%}"
        )

    print("\nPACE, leave-one-round-out (fit_pace_model on 7 rounds, score the 8th), walks with >= 3 steps:")
    cond = np.where(~S["shoes"], "normal", S["pace"])  # socks rounds were walked at normal pace
    keys = sorted({(s, k) for s, k in zip(S["sfx"][main_m], S["pass"][main_m])})
    rows = []
    for s, k in keys:
        m = (S["sfx"] == s) & (S["pass"] == k)
        rows.append((y[m][0], rnd[m][0], cond[m][0], cadence_spm(S["t_s"][m]), robust_cadence(S["t_s"][m])))
    for name, ci in (("median interval (walk.cadence_spm)", 3), ("missed-step-aware period", 4)):
        ok, n_none = [], 0
        conf = {}
        for r in ROUNDS:
            tr = [x for x in rows if x[1] != r and x[ci] is not None]
            te = [x for x in rows if x[1] == r]
            pm = fit_pace_model([x[ci] for x in tr], [x[0] for x in tr], [x[2] for x in tr])
            for x in te:
                if x[ci] is None:
                    n_none += 1
                    continue
                pred = pm.pace(x[ci], x[0])
                ok.append(pred == x[2])
                conf[(x[2], pred)] = conf.get((x[2], pred), 0) + 1
        print(f"  {name:36s}: {np.mean(ok):.0%} of {len(ok)} walks right ({n_none} walks < 3 steps, no pace)")
        print("     true->pred: " + ", ".join(f"{a}->{b}: {n}" for (a, b), n in sorted(conf.items())))
    pm = fit_pace_model([x[4] for x in rows if x[4]], [x[0] for x in rows if x[4]], [x[2] for x in rows if x[4]])
    print(
        f"  all rounds, missed-step-aware: normal cadence { ({k: round(v, 1) for k, v in pm.normal_spm.items()}) }, slow below -{pm.slow_margin:.0%}, fast above +{pm.fast_margin:.0%}"
    )


if __name__ == "__main__":
    main()
