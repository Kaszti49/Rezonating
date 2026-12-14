"""Who walked: step finding, the step fingerprint and the first person model of ``footstep-id`` (D-031, D-033).

Exact definitions (the firmware twin must match; vectors in ``ml/tests/vectors/footprint_v1.json``)::

    Input: the pack-rate signal x[n] (1 kSPS, after the pack's dsp filters), two channels.
    Envelope (D-031):
        h_c = x_c through a 4th-order Butterworth high-pass at 30 Hz (scipy butter(4, 30, "highpass", fs, "sos"),
              two biquads, causal, state starting at 0)
        e[n] = sqrt( (1/10) * sum_{j=0..9} (h_0[n-j]^2 + h_1[n-j]^2) )        (samples before 0 count as 0)
    Floor: the 10th percentile of the medians of e over 1 s windows starting every 0.5 s (the whole signal given).
    Steps: peaks of e (scipy find_peaks, distance 280 samples) at or above max(thr_min, 12 * floor), in time order;
        a peak less than 450 samples after the last kept step and below 0.12 times that step's peak is dropped.
    Anchor of a step found at sample f (by this or any other detector):
        p = argmax e[f - 50 .. f + 200)   (clipped to the signal; first index on ties)
        onset = 1 + the last n in [p - 120, p) with e[n] < 0.1 * e[p]; p - 120 if there is none
    Step window: x[onset - 100 .. onset + 400), 500 samples per channel; none if it leaves the signal.
    Fingerprint (D-033): footstep_v2 (D-028) of each channel's window, bands 0..39, averaged over the channels.
    Model (D-033): z = (fingerprint - mean) / scale;  s_k = coef_k . z + intercept_k
        two classes (one coef row):  p(classes[1]) = 1 / (1 + exp(-s_0)),  p(classes[0]) = 1 - that
        more classes:                p = softmax(s)
    Walk: rezonating_ml.walk.vote_walk(p over the walk's steps, classes, unknown_threshold).

Fitting and enrolment (Python only): :func:`fit_footprint_model` (Ledoit-Wolf shrinkage LDA, the unknown threshold
from leave-one-recording-out walk confidences) and :func:`enrol` (``walk`` labels of the recordings under a data root).
Command line: ``python -m rezonating_ml.footprint enrol --data-root R --out-dir D``; vectors ``--write`` / ``--check``.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from scipy import signal, special

from .features_v2 import footstep_v2
from .walk import cadence_spm, fit_pace_model, fit_unknown_threshold, vote_walk

__all__ = [
    "FS_HZ",
    "VECTOR_FILE",
    "FootprintModel",
    "anchor",
    "build_footprint_vectors",
    "check_footprint_vectors",
    "default_pack_path",
    "enrol",
    "envelope",
    "filter_raw",
    "find_steps",
    "fingerprint",
    "fit_footprint_model",
    "noise_floor",
    "step_window",
    "steps_in",
]

FS_HZ = 1000.0  # the footstep-id pack rate
HP_HZ = 30.0
ENV_N = 10
FLOOR_WIN, FLOOR_HOP, FLOOR_PCT = 1000, 500, 10.0
K_NOISE = 12.0
THR_MIN_V = 1.5e-3  # D-031: one floor for everyone (volts)
MIN_GAP = 280
TAIL_N, TAIL_REL = 450, 0.12
ANCHOR_BEFORE, ANCHOR_AFTER, ANCHOR_BACK, ANCHOR_REL = 50, 200, 120, 0.1
PRE, POST = 100, 400
N_BANDS = 40
VECTOR_FILE = "footprint_v1.json"
MODEL_VERSION = 1

_SOS = signal.butter(4, HP_HZ, "highpass", fs=FS_HZ, output="sos")


def envelope(x: np.ndarray) -> np.ndarray:
    """x: (n, 2) float, pack rate -> e: (n,) float64, the 30 Hz+ envelope of both channels (causal)."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != 2:
        raise ValueError(f"x must be (n, 2), got {x.shape}")
    h = signal.sosfilt(_SOS, x, axis=0)
    e2 = (h**2).sum(axis=1)
    return np.sqrt(np.convolve(e2, np.full(ENV_N, 1.0 / ENV_N))[: len(e2)])


def noise_floor(e: np.ndarray) -> float:
    """The quiet level of an envelope: 10th percentile of its 1 s medians (every 0.5 s). The median of all of e for
    signals shorter than 1 s."""
    e = np.asarray(e, dtype=np.float64)
    if len(e) < FLOOR_WIN:
        return float(np.median(e)) if len(e) else 0.0
    meds = [np.median(e[i : i + FLOOR_WIN]) for i in range(0, len(e) - FLOOR_WIN + 1, FLOOR_HOP)]
    return float(np.percentile(meds, FLOOR_PCT))


def find_steps(e: np.ndarray, thr: float, a: int = 0, b: int | None = None) -> list[int]:
    """Peak indices of the steps in e[a:b] (absolute indices), at or above ``thr``; a loud step's decay is dropped."""
    b = len(e) if b is None else min(b, len(e))
    if b - a < 1:
        return []
    pk, _ = signal.find_peaks(e[a:b], height=thr, distance=MIN_GAP)
    out: list[int] = []
    for p in (pk + a).tolist():
        if out and p - out[-1] < TAIL_N and e[p] < TAIL_REL * e[out[-1]]:
            continue
        out.append(p)
    return out


def anchor(e: np.ndarray, found: int) -> int:
    """The onset of the step found near ``found`` (D-031): independent of the detector and of the signal's scale."""
    lo, hi = max(0, found - ANCHOR_BEFORE), min(len(e), found + ANCHOR_AFTER)
    if hi <= lo:
        raise ValueError("found lies outside the signal")
    p = lo + int(np.argmax(e[lo:hi]))
    s = max(0, p - ANCHOR_BACK)
    below = np.flatnonzero(e[s:p] < ANCHOR_REL * e[p])
    return s + int(below[-1]) + 1 if below.size else s


def step_window(x: np.ndarray, onset: int) -> np.ndarray | None:
    """x[onset - 100 : onset + 400] as (500, 2) float32, or None when it leaves the signal."""
    if onset - PRE < 0 or onset + POST > len(x):
        return None
    return np.asarray(x[onset - PRE : onset + POST], dtype=np.float32)


def fingerprint(window: np.ndarray) -> np.ndarray:
    """(500, 2) step window -> (40,) float32: footstep_v2 bands 0..39 of each channel, averaged (D-033)."""
    w = np.asarray(window, dtype=np.float32)
    v = np.stack([footstep_v2(w[:, c], FS_HZ)[:N_BANDS] for c in range(w.shape[1])])
    return v.mean(axis=0).astype(np.float32)


def steps_in(x: np.ndarray, a: int = 0, b: int | None = None, thr_min: float = THR_MIN_V) -> list[int]:
    """Anchored onsets of the steps in x[a:b] (D-031), floor taken over all of x. ``thr_min`` in x's units."""
    e = envelope(x)
    thr = max(thr_min, K_NOISE * noise_floor(e))
    return [anchor(e, p) for p in find_steps(e, thr, a, b)]


def default_pack_path() -> Path:
    """packs/footstep-id/pack.json of this checkout (the package lives in ml/src/rezonating_ml)."""
    return Path(__file__).resolve().parents[3] / "packs" / "footstep-id" / "pack.json"


def filter_raw(
    raw: np.ndarray, pack: Mapping[str, Any] | str | Path | None = None, input_fs_hz: float = 2000.0
) -> np.ndarray:
    """(n, 2) adc_raw samples (volts or codes) -> (m, 2) float32 at the pack rate, through the pack's dsp."""
    from .pipeline import run_pipeline

    pk = default_pack_path() if pack is None else pack
    raw = np.asarray(raw)
    ys = [run_pipeline(pk, raw[:, c].astype(np.float32), input_fs_hz=input_fs_hz).filtered for c in range(2)]
    n = min(len(y) for y in ys)
    return np.stack([y[:n] for y in ys], axis=1)


# ------------------------------------------------------------------------------------------------------- model


@dataclass(frozen=True)
class FootprintModel:
    """Enrolled walkers (pseudonyms) and the linear model over the step fingerprint. ``coef``: (1, 40) for two
    walkers, else (k, 40); ``intercept`` likewise (1,) or (k,)."""

    classes: tuple[str, ...]
    mean: np.ndarray
    scale: np.ndarray
    coef: np.ndarray
    intercept: np.ndarray
    unknown_threshold: float
    info: Mapping[str, Any] = field(default_factory=dict)

    def proba(self, fp: np.ndarray) -> np.ndarray:
        """(n, 40) fingerprints -> (n, len(classes)) probabilities, columns in ``classes`` order."""
        z = (np.atleast_2d(np.asarray(fp, dtype=np.float64)) - self.mean) / self.scale
        s = z @ self.coef.T + self.intercept
        if len(self.classes) == 2:
            p1 = special.expit(s[:, 0])
            return np.column_stack([1.0 - p1, p1])
        s = s - s.max(axis=1, keepdims=True)
        ex = np.exp(s)
        return ex / ex.sum(axis=1, keepdims=True)

    def walk(self, fps: np.ndarray) -> tuple[str, float] | tuple[None, None]:
        """Who walked, from the walk's step fingerprints: (label or "unknown", confidence), (None, None) for none."""
        fps = np.asarray(fps, dtype=np.float64).reshape(-1, N_BANDS)
        if len(fps) == 0:
            return None, None
        return vote_walk(self.proba(fps), list(self.classes), self.unknown_threshold)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": MODEL_VERSION,
            "decisions": ["D-031", "D-033"],
            "fingerprint": "footstep_v2 bands 0-39, mean of the two channels",
            "classes": list(self.classes),
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "coef": self.coef.tolist(),
            "intercept": self.intercept.tolist(),
            "unknown_threshold": self.unknown_threshold,
            "info": dict(self.info),
        }

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> FootprintModel:
        if d.get("version") != MODEL_VERSION:
            raise ValueError(f"footprint model version {d.get('version')!r}, expected {MODEL_VERSION}")
        classes = tuple(str(c) for c in d["classes"])
        mean, scale = np.asarray(d["mean"], float), np.asarray(d["scale"], float)
        coef, icpt = np.atleast_2d(np.asarray(d["coef"], float)), np.atleast_1d(np.asarray(d["intercept"], float))
        rows = 1 if len(classes) == 2 else len(classes)
        if len(classes) < 2 or mean.shape != (N_BANDS,) or scale.shape != (N_BANDS,) or coef.shape != (rows, N_BANDS):
            raise ValueError("footprint model: needs >= 2 classes, 40 means and scales, and one coef row per score")
        if icpt.shape != (rows,) or not np.all(scale > 0):
            raise ValueError("footprint model: intercept shape or a scale <= 0")
        return cls(classes, mean, scale, coef, icpt, float(d["unknown_threshold"]), dict(d.get("info") or {}))


def _lda(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, tuple[str, ...]]:
    from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

    mean = X.mean(axis=0)
    scale = X.std(axis=0)
    scale = np.where(scale > 0, scale, 1.0)
    m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto").fit((X - mean) / scale, y)
    return mean, scale, np.atleast_2d(m.coef_), np.atleast_1d(m.intercept_), tuple(str(c) for c in m.classes_)


def fit_footprint_model(
    X: np.ndarray,
    y: Sequence[str],
    walks: Sequence[str],
    groups: Sequence[str],
    keep: float = 0.9,
    info: Mapping[str, Any] | None = None,
) -> tuple[FootprintModel, dict[str, Any]]:
    """Fit on step fingerprints X (n, 40) with walker labels ``y``, walk ids and recording ids (``groups``).

    The unknown threshold comes from held-out walks: each recording is left out in turn, the model is fitted on the
    rest, and its walks' vote confidences are collected (D-029: strangers are never used). Returns the model and a
    report with the held-out walk accuracy.
    """
    X = np.asarray(X, dtype=np.float64)
    y, walks, groups = np.asarray(y, object), np.asarray(walks, object), np.asarray(groups, object)
    if len(set(y.tolist())) < 2:
        raise ValueError("need steps of at least two walkers")
    conf, right, rows = [], [], []
    for g in sorted(set(groups.tolist())):
        tr, te = groups != g, groups == g
        if len(set(y[tr].tolist())) < len(set(y.tolist())):
            continue  # this recording holds a walker's only data: no held-out score for it
        mean, scale, coef, icpt, classes = _lda(X[tr], y[tr])
        m = FootprintModel(classes, mean, scale, coef, icpt, 0.0)
        for w in sorted(set(walks[te].tolist())):
            sel = te & (walks == w)
            label, c = m.walk(X[sel])
            conf.append(c)
            right.append(label == y[sel][0])
            rows.append({"walk": str(w), "group": str(g), "person": str(y[sel][0]), "said": label, "confidence": c})
    if not conf:
        raise ValueError("no recording could be held out (each walker needs two recordings)")
    thr = fit_unknown_threshold(conf, keep=keep)
    mean, scale, coef, icpt, classes = _lda(X, y)
    meta = {"steps": int(len(y)), "walks": int(len(set(walks.tolist()))), "recordings": int(len(set(groups.tolist())))}
    meta.update(info or {})
    model = FootprintModel(classes, mean, scale, coef, icpt, thr, meta)
    report = {
        "heldout_walks": len(right),
        "heldout_walk_accuracy": float(np.mean(right)),
        "unknown_threshold": thr,
        "heldout": rows,  # each held-out walk: its vote before the unknown threshold ("said") and confidence
    }
    return model, report


# --------------------------------------------------------------------------------------------------- enrolment


def _load_recording(d: Path) -> tuple[dict[str, Any], np.ndarray] | None:
    from .io import read_wav

    side_p = next(iter(sorted(d.glob("*.adc.json"))), None)
    wav_p = next(iter(sorted(d.glob("*.adc.wav"))), None)
    if side_p is None or wav_p is None:
        return None
    side = json.loads(side_p.read_text(encoding="utf-8"))
    codes, _ = read_wav(wav_p)
    scale = np.array([float(c["scale"]) for c in side["channels"][:2]])
    return side, codes[:, :2].astype(np.float64) * scale


def collect_steps(
    data_root: Path, pack: Mapping[str, Any] | str | Path | None = None, protocol: str = "walk-pass-v2"
) -> dict[str, Any]:
    """Every ``walk`` label with a person under ``data_root`` (one folder per recording; folders starting with ``_``
    are skipped, so are ``bad`` labels and other protocols) -> step fingerprints. Returns {"X" (n, 40), "y", "walks",
    "groups" (recording names), "cadence", "cadence_person", "cadence_pace"} (one cadence per walk that has one)."""
    X, y, walks, groups, cad, cad_p, cad_q = [], [], [], [], [], [], []
    for d in sorted(p for p in Path(data_root).iterdir() if p.is_dir() and not p.name.startswith(("_", "."))):
        got = _load_recording(d)
        if got is None:
            continue
        side, volts = got
        labs = [lb for lb in side.get("labels") or [] if lb.get("label") == "walk" and lb.get("person")]
        if side.get("protocol") != protocol or not labs:
            continue
        x = filter_raw(volts, pack)
        e = envelope(x)
        thr = max(THR_MIN_V, K_NOISE * noise_floor(e))
        ratio = len(x) / len(volts)
        for k, lb in enumerate(labs):
            a, b = int(lb["i0"] * ratio), int(lb["i1"] * ratio)
            onsets = [anchor(e, p) for p in find_steps(e, thr, a, b)]
            wid = f"{d.name}#{k}"
            n_ok = 0
            for on in onsets:
                w = step_window(x, on)
                if w is None:
                    continue
                X.append(fingerprint(w))
                y.append(str(lb["person"]))
                walks.append(wid)
                groups.append(d.name)
                n_ok += 1
            c = cadence_spm(np.asarray(onsets, float) / FS_HZ)
            if c is not None and lb.get("pace"):
                cad.append(c)
                cad_p.append(str(lb["person"]))
                cad_q.append(str(lb["pace"]))
    if not X:
        raise ValueError(f"no labelled walks under {data_root}")
    return {
        "X": np.stack(X),
        "y": y,
        "walks": walks,
        "groups": groups,
        "cadence": cad,
        "cadence_person": cad_p,
        "cadence_pace": cad_q,
    }


def enrol(
    data_root: Path, pack: Mapping[str, Any] | str | Path | None = None, protocol: str = "walk-pass-v2"
) -> dict[str, Any]:
    """``collect_steps`` -> the person model and the pace model. Returns {"model", "pace", "report", "steps"};
    nothing is written here."""
    s = collect_steps(data_root, pack, protocol)
    model, report = fit_footprint_model(
        s["X"], s["y"], s["walks"], s["groups"], info={"protocol": protocol, "data_root_name": Path(data_root).name}
    )
    pace = fit_pace_model(
        s["cadence"], s["cadence_person"], s["cadence_pace"], info={"walks_with_cadence": len(s["cadence"])}
    )
    report["walkers"] = {p: int(sum(1 for v in s["y"] if v == p)) for p in model.classes}
    return {"model": model, "pace": pace, "report": report, "steps": len(s["X"])}


# ------------------------------------------------------------------------------------------------ test vectors


def _vector_signal(seed: int = 2031) -> tuple[np.ndarray, list[int]]:
    """Two channels, 4 s at 1 kSPS: low noise and five decaying knocks of different loudness (steps)."""
    rng = np.random.default_rng(seed)
    n = 4000
    x = 2e-5 * rng.standard_normal((n, 2))
    starts = [600, 1250, 1900, 2560, 3300]
    t = np.arange(400) / FS_HZ
    for i, s in enumerate(starts):
        amp = [0.02, 0.004, 0.08, 0.01, 0.003][i]
        f = 35.0 + 10 * i
        knock = amp * np.exp(-t / 0.03) * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 3.1 * f * t))
        x[s : s + 400, 0] += knock
        x[s + 1 : s + 401, 1] += 0.8 * knock
    return x, starts


def build_footprint_vectors() -> dict[str, Any]:
    x, _ = _vector_signal()
    e = envelope(x)
    floor = noise_floor(e)
    thr = max(THR_MIN_V, K_NOISE * floor)
    peaks = find_steps(e, thr)
    onsets = [anchor(e, p) for p in peaks]
    anchors_from = [{"found": int(p + d), "expected": anchor(e, p + d)} for p in peaks[:2] for d in (-40, 0, 90)]
    fps = [fingerprint(step_window(x, o)) for o in onsets if step_window(x, o) is not None]
    rng = np.random.default_rng(7)
    model = FootprintModel(
        ("P1", "P2"), rng.uniform(0, 0.05, N_BANDS), rng.uniform(0.01, 0.05, N_BANDS),
        rng.normal(0, 0.3, (1, N_BANDS)), np.array([0.1]), 0.6,
    )  # fmt: skip
    model3 = FootprintModel(
        ("P1", "P2", "P3"), model.mean, model.scale, rng.normal(0, 0.3, (3, N_BANDS)), rng.normal(0, 0.1, 3), 0.5
    )
    return {
        "name": "footprint_v1",
        "decisions": ["D-031", "D-033"],
        "description": (__doc__ or "").split("Exact definitions", 1)[1].split("Fitting and enrolment", 1)[0].strip(),
        "generator": "python -m rezonating_ml.footprint --write",
        "tolerance": {"envelope_rel": 1e-4, "fingerprint_abs": 1e-5, "proba_abs": 1e-6, "index_abs": 0},
        "fs_hz": FS_HZ,
        "x": np.round(x, 9).tolist(),
        "envelope_every_50": e[::50].tolist(),
        "floor": floor,
        "threshold": thr,
        "peaks": peaks,
        "onsets": onsets,
        "anchor_cases": anchors_from,
        "fingerprints": [f.tolist() for f in fps],
        "models": [
            {"model": m.to_dict(), "proba": m.proba(np.stack(fps)).tolist(), "walk": list(m.walk(np.stack(fps)))}
            for m in (model, model3)
        ],
    }


def write_footprint_vectors(out_dir: Path) -> Path:
    from .vectors import _dumps

    path = Path(out_dir) / VECTOR_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_dumps(build_footprint_vectors()), encoding="utf-8")
    return path


def check_footprint_vectors(vec_dir: Path) -> list[str]:
    path = Path(vec_dir) / VECTOR_FILE
    if not path.is_file():
        return [f"{VECTOR_FILE}: missing"]
    v = json.loads(path.read_text(encoding="utf-8"))
    tol = v["tolerance"]
    x = np.asarray(v["x"], dtype=np.float64)
    e = envelope(x)
    out: list[str] = []
    exp_e = np.asarray(v["envelope_every_50"])
    if not np.allclose(e[::50], exp_e, rtol=tol["envelope_rel"], atol=1e-12):
        out.append(f"{VECTOR_FILE} envelope: max diff {np.max(np.abs(e[::50] - exp_e)):.3g}")
    if not np.isclose(noise_floor(e), v["floor"], rtol=tol["envelope_rel"]):
        out.append(f"{VECTOR_FILE} floor: {noise_floor(e)}, expected {v['floor']}")
    peaks = find_steps(e, v["threshold"])
    if peaks != v["peaks"]:
        out.append(f"{VECTOR_FILE} peaks: {peaks}, expected {v['peaks']}")
    onsets = [anchor(e, p) for p in peaks]
    if onsets != v["onsets"]:
        out.append(f"{VECTOR_FILE} onsets: {onsets}, expected {v['onsets']}")
    for c in v["anchor_cases"]:
        if anchor(e, c["found"]) != c["expected"]:
            out.append(f"{VECTOR_FILE} anchor from {c['found']}: {anchor(e, c['found'])}, expected {c['expected']}")
    fps = [fingerprint(w) for o in v["onsets"] if (w := step_window(x, o)) is not None]
    for i, (a, b) in enumerate(zip(fps, v["fingerprints"], strict=False)):
        if np.max(np.abs(a - np.asarray(b))) > tol["fingerprint_abs"]:
            out.append(f"{VECTOR_FILE} fingerprint {i}: max diff {np.max(np.abs(a - np.asarray(b))):.3g}")
    if len(fps) != len(v["fingerprints"]):
        out.append(f"{VECTOR_FILE} fingerprints: {len(fps)}, expected {len(v['fingerprints'])}")
    F = np.asarray(v["fingerprints"])
    for c in v["models"]:
        m = FootprintModel.from_dict(c["model"])
        if np.max(np.abs(m.proba(F) - np.asarray(c["proba"]))) > tol["proba_abs"]:
            out.append(f"{VECTOR_FILE} proba ({len(m.classes)} classes) differ")
        label, conf = m.walk(F)
        if label != c["walk"][0] or abs(conf - c["walk"][1]) > tol["proba_abs"]:
            out.append(f"{VECTOR_FILE} walk ({len(m.classes)} classes): ({label}, {conf}), expected {c['walk']}")
    return out


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m rezonating_ml.footprint", description="footstep-id person model (D-031, D-033)"
    )
    ap.add_argument("--write", action="store_true", help=f"regenerate {VECTOR_FILE}")
    ap.add_argument("--check", action="store_true", help=f"compare the current code with {VECTOR_FILE}")
    ap.add_argument("--dir", type=Path, default=None, help="vector folder (default: ml/tests/vectors)")
    sub = ap.add_subparsers(dest="cmd")
    e = sub.add_parser("enrol", help="fit footprint.json and pace.json from labelled walk recordings")
    e.add_argument("--data-root", type=Path, required=True, help="one folder per recording (WAV + sidecar)")
    e.add_argument(
        "--out-dir", type=Path, required=True, help="where footprint.json and pace.json go (the Lab's state folder)"
    )
    e.add_argument("--pack", type=Path, default=None, help="pack.json (default: packs/footstep-id of this checkout)")
    args = ap.parse_args(argv)
    if args.cmd == "enrol":
        res = enrol(args.data_root, args.pack)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / "footprint.json").write_text(json.dumps(res["model"].to_dict(), indent=1), encoding="utf-8")
        (args.out_dir / "pace.json").write_text(json.dumps(res["pace"].to_dict(), indent=1), encoding="utf-8")
        r = res["report"]
        print(f"enrolled {list(res['model'].classes)} from {res['steps']} steps {r['walkers']}")
        print(
            f"held-out walks (leave one recording out): {r['heldout_walk_accuracy']:.0%} of {r['heldout_walks']} named right"
        )
        print(
            f"unknown below confidence {r['unknown_threshold']:.3f}; wrote footprint.json and pace.json to {args.out_dir}"
        )
        return 0
    from .vectors import default_vector_dir

    vec_dir = args.dir or default_vector_dir()
    if args.write:
        print(f"wrote {write_footprint_vectors(vec_dir)}")
        return 0
    if args.check:
        problems = check_footprint_vectors(vec_dir)
        for p in problems:
            print(p, file=sys.stderr)
        print("footprint_v1 vectors OK" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
