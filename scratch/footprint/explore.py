"""Throwaway: first look at the day-1 passes. Usage: python explore.py [data_root] [out_dir]"""

import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from common import DEFAULT_ROOT, FS, SILENCE, all_walk_sessions, load  # noqa: E402

root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
out = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "_analysis"
out.mkdir(exist_ok=True)

for sfx in SILENCE:
    r = load(sfx, root)
    for lab in r.labels:
        a, b = lab["i0"] // 2, lab["i1"] // 2
        seg = r.filt[a:b]
        print(f"_{sfx} silence x{r.gain}: rms {1e3 * seg.std(0)} mV, p99.9 {1e3 * np.percentile(abs(seg), 99.9, 0)} mV")

fig, axes = plt.subplots(8, 2, figsize=(22, 26))
for sfx in all_walk_sessions():
    r = load(sfx, root)
    walks = [lab for lab in r.labels if lab["label"] == "walk"]
    on0, on1 = r.meta["pack_onsets"]
    rows = []
    for k, lab in enumerate(walks):
        a, b = lab["i0"] // 2, lab["i1"] // 2
        n0 = int(((on0 >= a) & (on0 < b)).sum())
        n1 = int(((on1 >= a) & (on1 < b)).sum())
        pk = 1e3 * np.abs(r.filt[a:b]).max(0)
        rows.append(f"{n0}/{n1} ({pk[0]:.0f},{pk[1]:.0f} mV, {(b - a) / FS:.1f}s)")
    print(f"_{sfx} {r.person} {r.rnd} x{r.gain} {walks[0]['pace']:6s} shoes={walks[0]['shoes']}: " + " ".join(rows))
    if r.suppressed or r.rnd is None:
        continue
    i = int(r.rnd[1]) - 1
    j = 0 if r.person == "P1" else 1
    lab = walks[min(1, len(walks) - 1)]
    a, b = lab["i0"] // 2, lab["i1"] // 2
    t = np.arange(a, b) / FS
    ax = axes[i, j]
    ax.plot(t, 1e3 * r.filt[a:b, 0], lw=0.5, label="ch0 right")
    ax.plot(t, 1e3 * r.filt[a:b, 1], lw=0.5, alpha=0.7, label="ch1 left")
    for o in on0[(on0 >= a) & (on0 < b)]:
        ax.axvline(o / FS, color="r", lw=0.6)
    ax.set_title(f"_{sfx} {r.person} {r.rnd} {lab['pace']} {'boots' if lab['shoes'] else 'socks'} x{r.gain}")
    ax.set_ylabel("mV")
axes[0, 0].legend()
fig.tight_layout()
fig.savefig(out / "explore_passes.png", dpi=70)
print("saved", out / "explore_passes.png")
