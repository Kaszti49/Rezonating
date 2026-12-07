"""``footstep_v2``: per-step features for the footstep-id pack in 5 Hz bands (D-028). Shared with firmware (Tier 1).

The Stanford footstep features (Dong, Fagert, Noh 2023: mean amplitude per 5 Hz band, 0-200 Hz), divided by their
sum so the loudness (mostly the step's distance) sits in one separate feature.

Input: one event window ``x[start:end]`` of the *filtered* pack-rate signal (1 kSPS and 500 samples for footstep-id),
float32. Output: ``(N_FEATURES,)`` float32 in the order of :data:`FEATURE_NAMES`. Any window length
``2 <= n <= N_FFT`` is accepted.

Exact definitions (``n`` = window length, ``fs`` = ``fs_hz``, ``x[i]`` float32, ``EPS = 1e-12``)::

    Spectrum: X = real DFT of x zero-padded to N_FFT = 1024 points, rectangular window (no taper);
              A[k] = |X[k]| for k = 0..N_FFT/2.
    Bands b = 0..39, band b covers 5b .. 5b + 5 Hz:
              bins k_lo[b] <= k < k_hi[b], k_lo[b] = ceil(5b * N_FFT / fs), k_hi[b] = ceil(5(b + 1) * N_FFT / fs),
              clipped to N_FFT/2 + 1. At fs = 1000: [0,6) [6,11) [11,16) [16,21) ... [200,205).
              M[b] = mean of A[k] over the band's bins (0 when the band has no bin); S = sum of M[b].
     0..39 band_<lo>_<hi>_frac = M[b] / S                (0 when S == 0); the forty fractions sum to 1
    40     log_amp_sum   = ln(S + EPS)

The Python reference computes the DFT, the means and the log in float64 and rounds the results to float32; a
float32 firmware (a radix-2 float32 FFT of 1024 points) differs slightly, which :data:`VECTOR_TOL_REL` (relative to
``max(|expected|, 1)``) allows for.

Test vectors: ``python -m rezonating_ml.features_v2 --write`` / ``--check`` (``ml/tests/vectors/footstep_v2.json``).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

__all__ = [
    "BAND_WIDTH_HZ",
    "EPS",
    "FEATURE_NAMES",
    "F_MAX_HZ",
    "N_BANDS",
    "N_FEATURES",
    "N_FFT",
    "VECTOR_FILE",
    "VECTOR_TOL_REL",
    "band_bins",
    "build_feature_vectors",
    "check_feature_vectors",
    "footstep_v2",
    "write_feature_vectors",
]

N_FFT = 1024
EPS = 1e-12
BAND_WIDTH_HZ = 5.0
F_MAX_HZ = 200.0
N_BANDS = int(F_MAX_HZ / BAND_WIDTH_HZ)  # 40
FEATURE_NAMES: tuple[str, ...] = (
    *(f"band_{int(b * BAND_WIDTH_HZ)}_{int((b + 1) * BAND_WIDTH_HZ)}_frac" for b in range(N_BANDS)),
    "log_amp_sum",
)
N_FEATURES = len(FEATURE_NAMES)  # 41
VECTOR_FILE = "footstep_v2.json"
VECTOR_TOL_REL = 1e-4


def band_bins(fs_hz: float) -> list[tuple[int, int]]:
    """Half-open DFT bin ranges ``[k_lo, k_hi)`` of the 40 bands at ``fs_hz`` (see the module docstring)."""
    k_max = N_FFT // 2 + 1
    edges = [min(math.ceil(b * BAND_WIDTH_HZ * N_FFT / fs_hz), k_max) for b in range(N_BANDS + 1)]
    return list(zip(edges[:-1], edges[1:], strict=True))


def footstep_v2(window: np.ndarray, fs_hz: float) -> np.ndarray:
    """Features of one event window.

    window: (n,), float32, filtered pack-rate samples ``x[start:end]``; ``2 <= n <= N_FFT``.
    Returns (N_FEATURES,), float32, in :data:`FEATURE_NAMES` order.
    """
    x32 = np.asarray(window)
    if x32.ndim != 1 or not 2 <= x32.size <= N_FFT:
        raise ValueError(f"window must be 1-D with 2..{N_FFT} samples, got shape {x32.shape}")
    if fs_hz <= 0:
        raise ValueError(f"fs_hz must be > 0, got {fs_hz}")
    x32 = x32.astype(np.float32, copy=False)
    if not np.all(np.isfinite(x32)):
        raise ValueError("window contains NaN or inf")
    amp = np.abs(np.fft.rfft(x32.astype(np.float64), N_FFT))
    means = np.array([amp[lo:hi].mean() if hi > lo else 0.0 for lo, hi in band_bins(fs_hz)])
    total = float(means.sum())
    frac = means / total if total > 0 else np.zeros(N_BANDS)
    out = [*frac.tolist(), math.log(total + EPS)]
    return np.asarray(out, dtype=np.float64).astype(np.float32)


def _edge_cases(n_win: int, filt: np.ndarray, onset: int, fs_hz: float) -> list[tuple[str, np.ndarray]]:
    """Hand-made windows that pin down the definitions a firmware port is most likely to get wrong."""
    impulse = np.zeros(n_win, dtype=np.float32)
    impulse[123] = -2.5  # flat spectrum: every bin has amplitude 2.5, so every band mean is 2.5
    t = np.arange(n_win) / fs_hz
    # 52.5 Hz sits inside band 10 (50-55 Hz); 300 Hz is above the last band (only its leakage counts).
    sine = (0.8 * np.sin(2 * np.pi * 52.5 * t)).astype(np.float32)
    above = (0.8 * np.sin(2 * np.pi * 300.0 * t)).astype(np.float32)
    short = filt[onset - 5 : onset + 32].astype(np.float32)  # n < 500: zero padding to N_FFT
    longest = np.resize(filt[onset - 100 : onset + 400], N_FFT).astype(np.float32)  # n == N_FFT: no padding
    return [
        ("all zeros", np.zeros(n_win, dtype=np.float32)),
        ("impulse -2.5 at index 123", impulse),
        ("sine 52.5 Hz, amplitude 0.8", sine),
        ("sine 300 Hz (above the 200 Hz bands)", above),
        (f"short window n=37 (onset {onset} - 5 .. + 32)", short),
        (f"window of exactly N_FFT = {N_FFT} samples", longest),
        ("two samples", np.array([1.0, -1.0], dtype=np.float32)),
    ]


def build_feature_vectors(seed: int | None = None) -> dict[str, Any]:
    """The ``footstep_v2`` vector file: the synthetic clip through decimator, dsp and STA/LTA, then features.

    Inputs are the full event windows of the clip plus the edge cases of :func:`_edge_cases`.
    ``seed`` defaults to ``rezonating_ml.vectors.CLIP_SEED``.
    """
    from .dsp import Decimator2, filter_chain_from_pack
    from .trigger import StaLta, StaLtaParams
    from .vectors import CLIP_SEED, FOOTSTEP_ID_DSP, FOOTSTEP_ID_TRIGGER, _f32_list, synthetic_footstep_clip

    seed = CLIP_SEED if seed is None else seed
    x_raw, _ = synthetic_footstep_clip(seed)
    fs_hz = 1000.0
    dec = Decimator2().process(x_raw)
    filt = filter_chain_from_pack(FOOTSTEP_ID_DSP, fs_hz).process(dec)
    _, events = StaLta(StaLtaParams.from_pack(FOOTSTEP_ID_TRIGGER), fs_hz).process(filt)
    kept = [ev for ev in events if ev.start >= 0 and ev.end <= len(filt)]
    if not kept:
        raise RuntimeError(f"seed {seed}: no complete event window in the synthetic clip")
    n_win = kept[0].end - kept[0].start
    edge = _edge_cases(n_win, filt, kept[0].onset, fs_hz)
    cases = [filt[ev.start : ev.end] for ev in kept] + [w for _, w in edge]
    names = [f"event onset {ev.onset}" for ev in kept] + [name for name, _ in edge]
    expected = [footstep_v2(w, fs_hz) for w in cases]
    return {
        "name": "footstep_v2",
        "decisions": ["D-028"],
        "description": (__doc__ or "").split("Exact definitions", 1)[1].split("The Python reference", 1)[0].strip(),
        "generator": "python -m rezonating_ml.features_v2 --write",
        "clip": f"rezonating_ml.vectors.synthetic_footstep_clip(seed={seed}) -> decimator -> dsp -> sta_lta",
        "fs_hz": fs_hz,
        "n_fft": N_FFT,
        "eps": EPS,
        "band_bins": [list(b) for b in band_bins(fs_hz)],
        "feature_names": list(FEATURE_NAMES),
        "tolerance": {"rel": VECTOR_TOL_REL, "note": "per feature: |got - expected| <= rel * max(|expected|, 1)"},
        "input_note": f"Window lengths vary (2..{N_FFT}).",
        "case_names": names,
        "events": [ev.as_dict() for ev in kept],
        "input": [_f32_list(w) for w in cases],
        "expected": [_f32_list(f) for f in expected],
    }


def write_feature_vectors(out_dir: Path, seed: int | None = None) -> Path:
    from .vectors import _dumps

    path = Path(out_dir) / VECTOR_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_dumps(build_feature_vectors(seed)), encoding="utf-8")
    return path


def check_feature_vectors(vec_dir: Path) -> list[str]:
    """Run :func:`footstep_v2` on the file's inputs and compare with its expected outputs. Returns the problems."""
    path = Path(vec_dir) / VECTOR_FILE
    if not path.is_file():
        return [f"{VECTOR_FILE}: missing"]
    v = json.loads(path.read_text(encoding="utf-8"))
    problems: list[str] = []
    if v["feature_names"] != list(FEATURE_NAMES):
        problems.append(f"{VECTOR_FILE}: feature_names differ from FEATURE_NAMES")
    if v["band_bins"] != [list(b) for b in band_bins(v["fs_hz"])]:
        problems.append(f"{VECTOR_FILE}: band bins differ")
    rel = v["tolerance"]["rel"]
    for name, inp, exp in zip(v["case_names"], v["input"], v["expected"], strict=True):
        got = footstep_v2(np.asarray(inp, dtype=np.float64).astype(np.float32), v["fs_hz"]).astype(np.float64)
        e = np.asarray(exp, dtype=np.float64).astype(np.float32).astype(np.float64)
        if got.shape != e.shape:
            problems.append(f"{VECTOR_FILE} [{name}]: shape {got.shape} != {e.shape}")
            continue
        bad = np.abs(got - e) > rel * np.maximum(np.abs(e), 1.0)
        for i in np.flatnonzero(bad):
            problems.append(f"{VECTOR_FILE} [{name}]: {FEATURE_NAMES[i]} = {got[i]:.7g}, expected {e[i]:.7g}")
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m rezonating_ml.features_v2", description="footstep_v2 test vectors")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help=f"regenerate {VECTOR_FILE}")
    mode.add_argument("--check", action="store_true", help=f"compare the current code with {VECTOR_FILE}")
    ap.add_argument("--dir", type=Path, default=None, help="vector folder (default: ml/tests/vectors)")
    args = ap.parse_args(argv)
    if args.dir is not None:
        vec_dir = args.dir
    else:
        from .vectors import default_vector_dir

        vec_dir = default_vector_dir()
    if args.write:
        print(f"wrote {write_feature_vectors(vec_dir)}")
        return 0
    problems = check_feature_vectors(vec_dir)
    for p in problems:
        print(p, file=sys.stderr)
    print("footstep_v2 vectors OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
