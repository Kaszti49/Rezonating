"""Throwaway: background level (30 Hz+ envelope and spectrum) in the two silences and between passes, in time order."""

import sys
from pathlib import Path

import matplotlib
import numpy as np
from scipy import signal

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from common import DEFAULT_ROOT, FS, load  # noqa: E402
from steps import envelope  # noqa: E402

root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
order = ["01", "03", "04", "06", "07", "09", "10", "11", "12", "13", "15", "16", "17", "18", "19", "22", "23", "24"]
fig, ax = plt.subplots(1, 2, figsize=(16, 6))
for sfx in order:
    r = load(sfx, root)
    env = envelope(r.filt)
    if r.person is None:
        lab = [x for x in r.labels if x["label"] == "silence"][0]
        quiet = r.filt[lab["i0"] // 2 : lab["i1"] // 2]
        e = env[lab["i0"] // 2 : lab["i1"] // 2]
    else:
        # the quietest 2 s outside labels
        outside = np.ones(len(env), bool)
        for lab in r.labels:
            outside[lab["i0"] // 2 : lab["i1"] // 2] = False
        idx = np.flatnonzero(outside)
        best, bi = 1e9, 0
        for i in range(0, len(idx) - 2000, 250):
            seg = idx[i : i + 2000]
            if seg[-1] - seg[0] != 1999:
                continue
            m = np.median(env[seg])
            if m < best:
                best, bi = m, seg[0]
        quiet = r.filt[bi : bi + 2000]
        e = env[bi : bi + 2000]
    f, p = signal.welch(quiet[:, 0], fs=FS, nperseg=512)
    ax[0].semilogy(
        f,
        p,
        lw=0.8,
        label=f"_{sfx} {r.person or 'silence'} x{r.gain}",
        color="C0" if r.person == "P2" else ("C3" if r.person == "P1" else "k"),
    )
    print(
        f"_{sfx} {r.person or 'silence':7s} x{r.gain}: 30Hz+ env median {1e3 * np.median(e):.3f} mV; band rms 5-30 {1e3 * np.sqrt(p[(f >= 5) & (f < 30)].sum() * (f[1] - f[0])):.3f}, 30-100 {1e3 * np.sqrt(p[(f >= 30) & (f < 100)].sum() * (f[1] - f[0])):.3f}, 100-400 {1e3 * np.sqrt(p[(f >= 100) & (f < 400)].sum() * (f[1] - f[0])):.3f} mV"
    )
ax[0].set_xlabel("Hz")
ax[0].set_title("quiet background ch0 (blue P2 block, red P1 block, black silences)")
ax[0].legend(fontsize=6)
fig.savefig(root / "_analysis" / "noise_check.png", dpi=80)
