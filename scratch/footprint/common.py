"""Throwaway (scratch/): shared loading for the day-1 footprint analysis (walk-pass-v2, 2026-12-14).

Reads only the `walk` and `silence` labels of the 18 recordings that count, plus the `walk` labels of the
three suppressed recordings that still hold good passes (_05, _08, _14; `bad` labels are never read).
Data root is an argument (default: the pc-10 Recordings folder); nothing here is imported by ml/.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
import os
from pathlib import Path

import numpy as np

from rezonating_ml.io import read_wav
from rezonating_ml.pipeline import run_pipeline

REPO = Path(__file__).resolve().parents[2]
PACK = REPO / "packs" / "footstep-id" / "pack.json"
DEFAULT_ROOT = Path(os.environ.get("RZ_RECORDINGS", Path(__file__).resolve().parents[3] / "Recordings"))  # next to the repo
FS = 1000.0  # pack rate after the 2:1 decimator

# session suffix -> (person, round); the 18 that count (data/2026-12-14_office_lab_sessions.md)
COUNTING = {
    "03": ("P2", "R1"), "04": ("P2", "R2"), "06": ("P2", "R3"), "07": ("P2", "R4"),
    "09": ("P2", "R5"), "10": ("P2", "R6"), "11": ("P2", "R7"), "12": ("P2", "R8"),
    "13": ("P1", "R1"), "15": ("P1", "R2"), "16": ("P1", "R3"), "17": ("P1", "R4"),
    "18": ("P1", "R5"), "19": ("P1", "R6"), "22": ("P1", "R7"), "23": ("P1", "R8"),
}  # fmt: skip
SILENCE = ("01", "24")
SUPPRESSED_WALK = {"05": ("P2", "R3x"), "08": ("P2", "R5x"), "14": ("P1", "R2x")}  # spare passes, extra test only


def session_name(sfx: str) -> str:
    return f"2026-12-14_office_lab_{sfx}"


@dataclass
class Rec:
    sfx: str
    person: str | None
    rnd: str | None
    gain: int
    full_scale_v: float
    labels: list[dict]
    filt: np.ndarray  # (n, 2) float32 volts, pack rate, 5-400 Hz (pack dsp)
    raw_clip: np.ndarray  # (n,) bool at pack rate: a raw sample within 0.5 % of full scale nearby
    suppressed: bool = False
    meta: dict = field(default_factory=dict)


def load(sfx: str, root: Path = DEFAULT_ROOT) -> Rec:
    sup = sfx in SUPPRESSED_WALK
    d = (root / "_suppressed" if sup else root) / session_name(sfx)
    side = json.loads((d / f"{session_name(sfx)}.adc.json").read_text(encoding="utf-8"))
    codes, fs_in = read_wav(d / f"{session_name(sfx)}.adc.wav")
    scale = np.array([c["scale"] for c in side["channels"]])
    gain = int(side["channels"][0]["gain"])
    full = (2**23) * scale[0]
    x = codes.astype(np.float64) * scale  # volts, input-referred
    filt, onsets = [], []
    for ch in range(2):
        out = run_pipeline(PACK, x[:, ch].astype(np.float32), input_fs_hz=2000.0)
        filt.append(out.filtered)
        onsets.append(np.array([e.onset for e in out.events], dtype=np.int64))
    n = min(len(f) for f in filt)
    filt = np.stack([f[:n] for f in filt], axis=1)
    clip_raw = (np.abs(codes) >= 0.995 * 2**23).any(axis=1)
    clip = np.zeros(n, bool)
    idx = np.flatnonzero(clip_raw) // 2
    clip[idx[idx < n]] = True
    if sfx in COUNTING:
        person, rnd = COUNTING[sfx]
    elif sup:
        person, rnd = SUPPRESSED_WALK[sfx]
    else:
        person, rnd = None, None
    keep = {"walk", "silence"}
    labels = [lab for lab in side["labels"] if lab["label"] in keep]
    meta = {"fs_measured": side["sample_rate_measured"], "pack_onsets": onsets}
    return Rec(sfx, person, rnd, gain, full, labels, filt, clip, sup, meta)


def all_walk_sessions(include_suppressed: bool = True) -> list[str]:
    s = list(COUNTING)
    if include_suppressed:
        s += list(SUPPRESSED_WALK)
    return s
