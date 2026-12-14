"""Throwaway: plot detected steps on a few passes per condition to check the detector by eye."""

import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from common import DEFAULT_ROOT, FS, load  # noqa: E402
from steps import K_NOISE, detect, envelope  # noqa: E402

root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
picks = [("09", 2), ("18", 0), ("22", 3), ("11", 0), ("06", 1), ("23", 0), ("13", 2), ("03", 9)]
fig, axes = plt.subplots(len(picks), 1, figsize=(20, 3.0 * len(picks)))
for ax, (sfx, k) in zip(axes, picks):
    r = load(sfx, root)
    env = envelope(r.filt)
    lab = [x for x in r.labels if x["label"] == "walk"][k]
    a, b = lab["i0"] // 2, lab["i1"] // 2
    a0, b0 = max(0, a - 1500), min(len(env), b + 1500)
    outside = np.ones(len(env), bool)
    for lb in r.labels:
        outside[lb["i0"] // 2 : lb["i1"] // 2] = False
    e = env[outside]
    noise = float(np.percentile([np.median(e[i : i + 1000]) for i in range(0, len(e) - 1000, 500)], 10))
    thr = K_NOISE * noise
    st = detect(env, a, b, thr)
    t = np.arange(a0, b0) / FS
    ax.plot(t, 1e3 * r.filt[a0:b0, 0], lw=0.4, color="0.6")
    ax2 = ax.twinx()
    ax2.semilogy(t, 1e3 * env[a0:b0] + 1e-4, lw=0.7, color="C0")
    ax2.axhline(1e3 * thr, color="C0", ls="--", lw=0.7)
    for on, pk in st:
        ax.axvline(on / FS, color="r", lw=0.8)
    ax.axvspan(a / FS, b / FS, color="g", alpha=0.06)
    ax.set_title(
        f"_{sfx} {r.person} {r.rnd} {lab['pace']} {'boots' if lab['shoes'] else 'socks'} pass {k}: {len(st)} steps"
    )
fig.tight_layout()
fig.savefig(root / "_analysis" / "check_steps.png", dpi=60)
