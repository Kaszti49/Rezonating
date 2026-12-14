"""Who is walking, live on the Locate page (D-033), and a check mode that keeps score. WEB_API.md section 15.

The Locate step finder (``server/locate.py``) reports each step. Once 0.65 s after it is in the ring, the raw
``adc_raw`` samples from 1 s before to 0.65 s after go through the footstep-id pack's dsp, the step is anchored and
fingerprinted (D-031, D-033), and the person model gives its probabilities. All of that maths is
``rezonating_ml.footprint``; this module only feeds it and keeps the walk state (D-017).

Files next to ``locate.json`` (the Lab's state folder; machine state, never in git):
- ``footprint.json``: the person model (``python -m rezonating_ml.footprint enrol``), re-read when it changes.
- ``names.json`` (optional, written by a person): ``{"P1": "a name", ...}``. Names are only shown, never stored
  elsewhere (D-030).
- ``footprint_check.jsonl``: one line per walk scored in check mode (appended).

Check mode: a person says who walks now (a pseudonym, or ``stranger``) and optionally the pace. A walk ends 2 s after
its last step and is then scored against that: **right**, **unknown** or **wrong** (a stranger is right when the
answer is ``unknown``). Walks with fewer than 2 fingerprinted steps are ``too_short`` and not counted.
"""

from __future__ import annotations

import json
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from rezonating_ml import footprint as FP
from rezonating_ml.walk import PACES, UNKNOWN, PaceModel, cadence_spm, vote_walk

BEFORE_S = 1.0  # raw signal before the onset, so the pack filters have settled
AFTER_S = 0.65  # and after it: the anchor searches 0.2 s on, the window ends 0.4 s after the onset
WALK_GAP_S = 2.0  # rezonating_ml.walk.WALK_GAP_S: a walk ends this long after its last step
MIN_SCORED = 2  # fingerprinted steps a walk needs to be scored
STRANGER = "stranger"
CHECK_KEPT = 40


@dataclass
class _Walk:
    no: int
    onsets: list[int] = field(default_factory=list)  # every step Locate found (cadence)
    proba: list[list[float]] = field(default_factory=list)  # fingerprinted steps only
    pending: int = 0
    done: bool = False


def _empty_tally() -> dict:
    return {"right": 0, "unknown": 0, "wrong": 0, "too_short": 0, "pace_right": 0, "pace_n": 0, "by_person": {}}


class PersonTracker:
    def __init__(self, mgr: Any, state_dir: Path | None) -> None:
        self.mgr = mgr
        self.model_path = state_dir / "footprint.json" if state_dir is not None else None
        self.names_path = state_dir / "names.json" if state_dir is not None else None
        self.log_path = state_dir / "footprint_check.jsonl" if state_dir is not None else None
        self.model: FP.FootprintModel | None = None
        self.model_error: str | None = None
        self._model_mtime: float | None = None
        self.names: dict[str, str] = {}
        self._names_mtime: float | None = None
        self._pack = json.loads(FP.default_pack_path().read_text(encoding="utf-8"))
        self._lock = threading.Lock()
        self.truth: dict[str, str | None] = {"person": None, "pace": None}
        self.tally = _empty_tally()
        self.checked: deque[dict] = deque(maxlen=CHECK_KEPT)
        self.current: dict | None = None
        self.skipped = 0
        self.reload()
        self.reset_stream()

    # ------------------------------------------------------------------------------------------- files

    def reload(self) -> None:
        """(Re)read footprint.json and names.json when they changed."""
        if self.model_path is not None:
            try:
                mt = self.model_path.stat().st_mtime
            except OSError:
                self.model, self.model_error, self._model_mtime = None, None, None
            else:
                if mt != self._model_mtime:
                    self._model_mtime = mt
                    try:
                        self.model = FP.FootprintModel.from_dict(
                            json.loads(self.model_path.read_text(encoding="utf-8"))
                        )
                        self.model_error = None
                    except (OSError, ValueError, TypeError, KeyError) as exc:
                        self.model, self.model_error = None, f"{self.model_path.name}: {exc}"
        if self.names_path is not None:
            try:
                mt = self.names_path.stat().st_mtime
            except OSError:
                self.names, self._names_mtime = {}, None
            else:
                if mt != self._names_mtime:
                    self._names_mtime = mt
                    try:
                        d = json.loads(self.names_path.read_text(encoding="utf-8"))
                        self.names = {str(k): str(v) for k, v in d.items()} if isinstance(d, dict) else {}
                    except (OSError, ValueError):
                        self.names = {}

    # ------------------------------------------------------------------------------------------ stream

    def reset_stream(self) -> None:
        with self._lock:
            self._walks: dict[int, _Walk] = {}
            self._queue: list[tuple[int, int]] = []  # (onset, walk no)

    def on_step(self, onset: int, walk_no: int) -> None:
        """A step Locate found (``adc_raw`` index) in walk ``walk_no``."""
        with self._lock:
            w = self._walks.setdefault(walk_no, _Walk(walk_no))
            w.onsets.append(onset)
            if self.model is not None:
                w.pending += 1
                self._queue.append((onset, walk_no))

    def walker_of(self, walk_no: int) -> str | None:
        with self._lock:
            w = self._walks.get(walk_no)
            if w is None or not w.proba or self.model is None:
                return None
            return vote_walk(np.asarray(w.proba), list(self.model.classes), self.model.unknown_threshold)[0]

    def tick(self, ring: Any, fs: float, pace_model: PaceModel | None) -> int:
        """Score the steps whose window is complete, end the walks that are over. Returns the walks checked."""
        before, after = int(BEFORE_S * fs), int(AFTER_S * fs)
        keep: list[tuple[int, int]] = []
        for onset, wn in list(self._queue):
            if onset + after > ring.head:
                keep.append((onset, wn))
                continue
            p = self._score_step(ring, onset, before, after)
            with self._lock:
                w = self._walks.get(wn)
                if w is None:
                    continue
                w.pending -= 1
                if p is None:
                    self.skipped += 1
                    continue
                w.proba.append(p.tolist())
            self._publish_walk(w, fs, pace_model, onset)
        with self._lock:
            self._queue = keep
        return self._finish_walks(ring.head, fs, pace_model)

    def _score_step(self, ring: Any, onset: int, before: int, after: int) -> np.ndarray | None:
        model = self.model
        if model is None:
            return None
        lo, data, ok = ring.read(onset - before, onset + after)
        if lo != onset - before or len(ok) != before + after or not ok.all():
            return None
        x = FP.filter_raw(data[:, :2].astype(np.float64), self._pack)
        approx = int(round(before * len(x) / (before + after)))
        e = FP.envelope(x)
        win = FP.step_window(x, FP.anchor(e, approx))
        if win is None:
            return None
        return model.proba(FP.fingerprint(win))[0]

    def _answer(self, w: _Walk, fs: float, pace_model: PaceModel | None) -> dict:
        m = self.model
        label, conf = (None, None)
        if m is not None and w.proba:
            label, conf = vote_walk(np.asarray(w.proba), list(m.classes), m.unknown_threshold)
        cad = cadence_spm(np.asarray(w.onsets, dtype=np.float64) / fs)
        who = label if label not in (None, UNKNOWN) else None
        pace = pace_model.pace(cad, who) if pace_model is not None else None
        mean = np.asarray(w.proba).mean(axis=0).tolist() if w.proba else []
        return {
            "walk": w.no,
            "walker": label,
            "confidence": conf,
            "p": dict(zip(m.classes, mean, strict=False)) if m is not None and mean else {},
            "steps": len(w.onsets),
            "scored_steps": len(w.proba),
            "cadence_spm": cad,
            "pace": pace,
        }

    def _publish_walk(self, w: _Walk, fs: float, pace_model: PaceModel | None, onset: int) -> None:
        ans = self._answer(w, fs, pace_model)
        ev = {"type": "locate_walker", "index": onset, "step_p": w.proba[-1] if w.proba else None, **ans}
        with self._lock:
            self.current = ev
        self.mgr.publish(ev)

    def _finish_walks(self, head: int, fs: float, pace_model: PaceModel | None) -> int:
        gap = int(WALK_GAP_S * fs)
        done: list[_Walk] = []
        with self._lock:
            for w in list(self._walks.values()):
                if not w.done and w.pending == 0 and w.onsets and head - w.onsets[-1] > gap:
                    w.done = True
                    done.append(w)
            for no in [no for no, w in self._walks.items() if w.done]:
                del self._walks[no]
        return sum(self._check(w, fs, pace_model) for w in done)

    # ------------------------------------------------------------------------------------------- check

    def set_truth(self, person: str | None, pace: str | None) -> None:
        if pace is not None and pace not in PACES:
            raise ValueError(f"pace must be one of {PACES}")
        with self._lock:
            self.truth = {"person": person or None, "pace": pace}

    def reset_check(self) -> None:
        with self._lock:
            self.tally = _empty_tally()
            self.checked.clear()

    def _check(self, w: _Walk, fs: float, pace_model: PaceModel | None) -> int:
        with self._lock:
            truth = dict(self.truth)
        if truth["person"] is None or self.model is None:
            return 0
        ans = self._answer(w, fs, pace_model)
        if ans["scored_steps"] < MIN_SCORED:
            outcome = "too_short"
        elif ans["walker"] == UNKNOWN:
            outcome = "right" if truth["person"] == STRANGER else "unknown"
        elif truth["person"] == STRANGER:
            outcome = "wrong"
        else:
            outcome = "right" if ans["walker"] == truth["person"] else "wrong"
        pace_ok = None
        if truth["pace"] and ans["pace"] and outcome != "too_short":
            pace_ok = ans["pace"] == truth["pace"]
        row = {
            "t": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "truth": truth,
            "outcome": outcome,
            "pace_right": pace_ok,
            **ans,
        }
        with self._lock:
            t = self.tally
            t[outcome] += 1
            if outcome != "too_short":
                bp = t["by_person"].setdefault(truth["person"], {"right": 0, "unknown": 0, "wrong": 0})
                bp[outcome] += 1
            if pace_ok is not None:
                t["pace_n"] += 1
                t["pace_right"] += int(pace_ok)
            self.checked.append(row)
        if self.log_path is not None:
            try:
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")
            except OSError as exc:
                self.mgr.host_log(f"person check: cannot write {self.log_path}: {exc}", 2)
        self.mgr.publish({"type": "locate_check", **row})
        return 1

    # -------------------------------------------------------------------------------------------- view

    def view(self) -> dict:
        m = self.model
        with self._lock:
            return {
                "model": {
                    "loaded": m is not None,
                    "classes": list(m.classes) if m else [],
                    "unknown_threshold": m.unknown_threshold if m else None,
                    "steps": (m.info or {}).get("steps") if m else None,
                    "error": self.model_error,
                },
                "names": dict(self.names),
                "current": self.current,
                "skipped": self.skipped,
                "check": {
                    "truth": dict(self.truth),
                    "tally": json.loads(json.dumps(self.tally)),
                    "walks": list(self.checked),
                },
            }
