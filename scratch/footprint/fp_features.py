"""Throwaway: per-step fingerprint features from the saved step windows (both channels, volts, 1 kHz, -100..+400 ms).

Groups (all scale-free except the position cues):
  spec   footstep_v2 (D-028) per channel, the 40 normalised 5 Hz bands averaged over the two channels (40)
  shape  how the foot lands, from the 30 Hz+ envelope of both channels and the window spectrum (11)
  pos    loudness and left/right balance: where the step landed, NOT who (kept for conditioning and checks only)
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy import signal, stats

sys.path.insert(0, str(Path(__file__).parent))
from common import FS  # noqa: E402

from rezonating_ml.features_v2 import footstep_v2

PRE = 100
SHAPE_NAMES = [
    "rise_ms", "decay_ms", "dur10_ms", "n_impacts", "impact2_ms", "impact2_ratio",
    "lf_hf_log", "centroid_hz", "spread_hz", "crest", "kurt",
]  # fmt: skip
POS_NAMES = ["log_peak", "lr_balance"]
SPEC_NAMES = [f"b{5 * i:03d}" for i in range(40)]
_HP = signal.butter(4, 30.0, "highpass", fs=FS, output="sos")


def spec_feats(w: np.ndarray) -> np.ndarray:
    v = np.stack([footstep_v2(w[:, c].astype(np.float32), FS) for c in range(w.shape[1])])
    return v[:, :40].mean(0)


def shape_feats(w: np.ndarray) -> np.ndarray:
    d = signal.sosfiltfilt(_HP, w.astype(np.float64), axis=0)
    e = np.sqrt(np.convolve((d**2).sum(1), np.ones(5) / 5, mode="same"))
    seg = e[PRE - 20 : PRE + 300]
    pk = int(np.argmax(seg))
    peak = seg[pk] + 1e-15
    rise = pk - 20
    below = np.flatnonzero(seg[pk:] < 0.2 * peak)
    decay = below[0] if below.size else len(seg) - pk
    dur = int((seg > 0.1 * peak).sum())
    ip, props = signal.find_peaks(seg, height=0.3 * peak, distance=15)
    n_imp = len(ip)
    if n_imp >= 2:
        order = np.argsort(props["peak_heights"])[::-1]
        first, second = sorted(ip[order[:2]])
        imp2_ms, imp2_ratio = float(second - first), float(min(seg[first], seg[second]) / max(seg[first], seg[second]))
    else:
        imp2_ms, imp2_ratio = 0.0, 0.0
    x = w.sum(1).astype(np.float64)
    spec = np.abs(np.fft.rfft(x, 1024))
    f = np.fft.rfftfreq(1024, 1 / FS)
    lf = spec[(f >= 5) & (f < 25)].sum() + 1e-15
    hf = spec[(f >= 25) & (f < 200)].sum() + 1e-15
    m = (f >= 5) & (f < 200)
    p = spec[m] / spec[m].sum()
    cen = float((f[m] * p).sum())
    spr = float(np.sqrt(((f[m] - cen) ** 2 * p).sum()))
    hp = d.sum(1)
    crest = float(np.abs(hp).max() / (hp.std() + 1e-15))
    kurt = float(stats.kurtosis(hp))
    return np.array([rise, decay, dur, n_imp, imp2_ms, imp2_ratio, np.log(lf / hf), cen, spr, crest, kurt])


def pos_feats(w: np.ndarray) -> np.ndarray:
    e = (w.astype(np.float64) ** 2).sum(0) + 1e-20
    return np.array([np.log(np.abs(w).max() + 1e-12), 0.5 * np.log(e[0] / e[1])])


def all_feats(windows: np.ndarray) -> dict[str, np.ndarray]:
    return {
        "spec": np.stack([spec_feats(w) for w in windows]),
        "shape": np.stack([shape_feats(w) for w in windows]),
        "pos": np.stack([pos_feats(w) for w in windows]),
    }
