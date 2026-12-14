"""Throwaway: what in a single step tells P1 from P2, and does it hold across shoes and paces?

Usage: python analyze.py [data_root]   (needs steps.npz from steps.py; writes features.npz and figures)
"""

import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from common import DEFAULT_ROOT, FS  # noqa: E402
from fp_features import POS_NAMES, SHAPE_NAMES, SPEC_NAMES, all_feats  # noqa: E402

from rezonating_ml.walk import cadence_spm  # noqa: E402

root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
an = root / "_analysis"
S = dict(np.load(an / "steps.npz"))
F = all_feats(S["windows"])
np.savez_compressed(an / "features.npz", **F)

cond = np.where(~S["shoes"], "socks", S["pace"])
main = ~S["suppressed"]
person = S["person"]
names = SPEC_NAMES + SHAPE_NAMES + POS_NAMES
X = np.hstack([F["spec"], F["shape"], F["pos"]])


def cohen_d(a, b):
    s = np.sqrt((a.var(ddof=1) * (len(a) - 1) + b.var(ddof=1) * (len(b) - 1)) / (len(a) + len(b) - 2)) + 1e-15
    return (a.mean() - b.mean()) / s


conds = ["normal", "slow", "fast", "socks"]
print("steps per person x condition (counting recordings only):")
for c in conds:
    print(
        f"  {c:6s} P1 {np.sum(main & (cond == c) & (person == 'P1')):3d}  P2 {np.sum(main & (cond == c) & (person == 'P2')):3d}"
    )

D = np.array(
    [
        [
            cohen_d(X[main & (cond == c) & (person == "P1"), j], X[main & (cond == c) & (person == "P2"), j])
            for c in conds
        ]
        for j in range(len(names))
    ]
)
D_all = np.array([cohen_d(X[main & (person == "P1"), j], X[main & (person == "P2"), j]) for j in range(len(names))])
consistent = np.all(np.sign(D) == np.sign(D_all)[:, None], axis=1) & (np.min(np.abs(D), axis=1) > 0.3)
order = np.argsort(-np.abs(D_all))
print(
    "\nfeature effect size P1 vs P2 (Cohen's d; + = larger for P1), per condition; * = same sign and |d|>0.3 in all four"
)
print(f"{'feature':14s} {'all':>6s} " + " ".join(f"{c:>6s}" for c in conds))
for j in order[:25]:
    print(f"{names[j]:14s} {D_all[j]:6.2f} " + " ".join(f"{v:6.2f}" for v in D[j]) + ("  *" if consistent[j] else ""))
print(f"\nconsistent features: {[names[j] for j in np.flatnonzero(consistent)]}")

# --- figures ---
fig, ax = plt.subplots(2, 3, figsize=(20, 10))
f = np.arange(40) * 5 + 2.5
for i, c in enumerate(conds):
    a = ax.flat[i]
    for p, col in (("P1", "C3"), ("P2", "C0")):
        m = main & (cond == c) & (person == p)
        v = F["spec"][m]
        a.plot(f, np.median(v, 0), color=col, label=f"{p} (n={m.sum()})")
        a.fill_between(f, np.percentile(v, 25, 0), np.percentile(v, 75, 0), color=col, alpha=0.15)
    a.set_title(f"step spectrum, {c} (median, 25-75 %)")
    a.set_xlabel("Hz")
    a.legend()
a = ax.flat[4]
a.bar(np.arange(len(names)), D_all, color=["C2" if c else "0.7" for c in consistent])
a.set_xticks(np.arange(len(names))[::3], [names[j] for j in range(0, len(names), 3)], rotation=90, fontsize=7)
a.set_title("Cohen's d P1 vs P2 per feature (green: same sign, |d|>0.3 in every condition)")
a = ax.flat[5]
for p, col in (("P1", "C3"), ("P2", "C0")):
    m = main & (person == p)
    a.scatter(
        F["pos"][m, 0] / np.log(10) + 3,
        F["shape"][m, SHAPE_NAMES.index("lf_hf_log")],
        s=6,
        color=col,
        label=p,
        alpha=0.6,
    )
a.set_xlabel("log10 peak (mV)")
a.set_ylabel("lf_hf_log")
a.legend()
a.set_title("low/high energy vs loudness (distance)")
fig.tight_layout()
fig.savefig(an / "fingerprint_features.png", dpi=70)

# mean 30 Hz+ envelope per person, aligned at onset, normalised to peak
from scipy import signal  # noqa: E402

sos = signal.butter(4, 30.0, "highpass", fs=FS, output="sos")
fig, ax = plt.subplots(1, 4, figsize=(20, 4))
for i, c in enumerate(conds):
    for p, col in (("P1", "C3"), ("P2", "C0")):
        m = main & (cond == c) & (person == p) & (F["pos"][:, 0] > np.log(5e-3))
        if not m.any():
            continue
        d = signal.sosfiltfilt(sos, S["windows"][m].astype(np.float64), axis=1)
        e = np.sqrt((d**2).sum(2))
        e /= e.max(1, keepdims=True)
        t = (np.arange(e.shape[1]) - 100) / FS * 1e3
        ax[i].plot(t, np.median(e, 0), color=col, label=f"{p} n={m.sum()}")
        ax[i].fill_between(t, np.percentile(e, 25, 0), np.percentile(e, 75, 0), color=col, alpha=0.15)
    ax[i].set_xlim(-20, 250)
    ax[i].set_title(f"impact envelope, {c} (steps > 5 mV)")
    ax[i].set_xlabel("ms from onset")
    ax[i].legend()
fig.tight_layout()
fig.savefig(an / "fingerprint_envelope.png", dpi=70)

# cadence per pass
print("\ncadence per pass (steps/min, median interval of the detected steps; >=3 steps):")
keys = sorted({(s, k) for s, k in zip(S["sfx"], S["pass"])})
cad = {}
for s, k in keys:
    m = (S["sfx"] == s) & (S["pass"] == k)
    c = cadence_spm(S["t_s"][m])
    if c is not None:
        cad.setdefault((person[m][0], cond[m][0], bool(S["suppressed"][m][0])), []).append(c)
for (p, c, sup), v in sorted(cad.items()):
    print(
        f"  {p} {c:6s}{' (spare)' if sup else '        '}: n={len(v):2d} median {np.median(v):5.1f}  range {min(v):5.1f}-{max(v):5.1f}"
    )
