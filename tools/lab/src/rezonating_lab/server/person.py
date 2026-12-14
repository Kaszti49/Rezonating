"""Who is walking, live on the Locate page (D-033), a check mode that keeps score, and enrolment on the spot.
WEB_API.md section 15.

The Locate step finder (``server/locate.py``) reports each step. Once 0.65 s after it is in the ring, the raw
``adc_raw`` samples from 1 s before to 0.65 s after go through the footstep-id pack's dsp, the step is anchored and
fingerprinted (D-031, D-033), and the person model gives its probabilities. All of that maths is
``rezonating_ml.footprint``; this module only feeds it and keeps the walk state (D-017).

Files next to ``locate.json`` (the Lab's state folder; machine state, never in git):
- ``footprint.json``: the person model (``python -m rezonating_ml.footprint enrol``, or *Refit* here), re-read when it
  changes. ``footprint_prev.json`` / ``pace_prev.json``: the models before the last refit (*Undo refit*).
- ``names.json`` (optional, written by a person): ``{"P1": "a name", ...}``. Names are only shown, never stored
  elsewhere (D-030).
- ``footprint_check.jsonl``: one line per walk scored in check mode (appended).
- ``footprint_enrol.jsonl``: one line per walk enrolled here: pseudonym, pace label, cadence and the step
  fingerprints. *Clear* renames it to ``footprint_enrol_<time>.jsonl``; nothing is deleted.

Check mode: a person says who walks now (a pseudonym, or ``stranger``) and optionally the pace. A walk ends 2 s after
its last step and is then scored against that: **right**, **unknown** or **wrong** (a stranger is right when the
answer is ``unknown``). Walks with fewer than 2 fingerprinted steps are ``too_short`` and not counted.

Enrol mode (exclusive with check mode): a person says who walks now; each walk that ends with at least 2 fingerprinted
steps is kept under that pseudonym. *Refit* fits a new person model from the kept walks (each walk held out in turn
for the unknown threshold and the accuracy), optionally together with the day-1 recordings on the data root, and a new
pace model when the kept walks carry pace labels.
"""

from __future__ import annotations

import json
import shutil
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from rezonating_ml import footprint as FP
from rezonating_ml.walk import PACES, UNKNOWN, PaceModel, cadence_spm, fit_pace_model, vote_walk

BEFORE_S = 1.0  # raw signal before the onset, so the pack filters have settled
AFTER_S = 0.65  # and after it: the anchor searches 0.2 s on, the window ends 0.4 s after the onset
WALK_GAP_S = 2.0  # rezonating_ml.walk.WALK_GAP_S: a walk ends this long after its last step
MIN_SCORED = 2  # fingerprinted steps a walk needs to be scored or enrolled
MIN_ENROL_WALKS = 3  # per person, for a refit (each walk is held out once)
STRANGER = "stranger"
CHECK_KEPT = 40


@dataclass
class _Walk:
    no: int
    onsets: list[int] = field(default_factory=list)  # every step Locate found (cadence)
    fps: list[list[float]] = field(default_factory=list)  # fingerprints of the steps that could be fingerprinted
    proba: list[list[float]] = field(default_factory=list)  # their probabilities, when there is a model
    pending: int = 0
    done: bool = False


class RefitError(Exception):
    pass


def _empty_tally() -> dict:
    return {"right": 0, "unknown": 0, "wrong": 0, "too_short": 0, "pace_right": 0, "pace_n": 0, "by_person": {}}


class PersonTracker:
    def __init__(self, mgr: Any, state_dir: Path | None) -> None:
        self.mgr = mgr
        self.state_dir = state_dir
        sd = state_dir
        self.model_path = sd / "footprint.json" if sd is not None else None
        self.pace_path = sd / "pace.json" if sd is not None else None
        self.names_path = sd / "names.json" if sd is not None else None
        self.log_path = sd / "footprint_check.jsonl" if sd is not None else None
        self.enrol_path = sd / "footprint_enrol.jsonl" if sd is not None else None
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
        self.enrol: dict[str, str | None] = {"person": None, "pace": None}
        self.enrolled: list[dict] = self._read_enrolled()
        self.enrol_last: dict | None = None
        self.refit_state: dict = {"state": "idle"}
        self._refit_lock = threading.Lock()
        self._day1_cache: tuple[str, dict] | None = None
        self._session = time.strftime("%Y%m%d-%H%M%S")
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

    def _read_enrolled(self) -> list[dict]:
        if self.enrol_path is None or not self.enrol_path.exists():
            return []
        rows = []
        try:
            for line in self.enrol_path.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get("person") and isinstance(r.get("fps"), list) and r["fps"]:
                    rows.append(r)
        except OSError as exc:
            self.mgr.host_log(f"person enrol: cannot read {self.enrol_path}: {exc}", 2)
        return rows

    def _write_enrolled(self) -> None:
        if self.enrol_path is None:
            return
        tmp = self.enrol_path.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(r) + "\n" for r in self.enrolled), encoding="utf-8")
        tmp.replace(self.enrol_path)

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
            if self.model is not None or self.enrol["person"] is not None:
                w.pending += 1
                self._queue.append((onset, walk_no))

    def walker_of(self, walk_no: int) -> str | None:
        with self._lock:
            w = self._walks.get(walk_no)
            if w is None or not w.proba or self.model is None:
                return None
            return vote_walk(np.asarray(w.proba), list(self.model.classes), self.model.unknown_threshold)[0]

    def tick(self, ring: Any, fs: float, pace_model: PaceModel | None) -> int:
        """Fingerprint the steps whose window is complete, end the walks that are over. Returns the walks checked or
        enrolled (the caller then publishes the Locate state)."""
        before, after = int(BEFORE_S * fs), int(AFTER_S * fs)
        keep: list[tuple[int, int]] = []
        for onset, wn in list(self._queue):
            if onset + after > ring.head:
                keep.append((onset, wn))
                continue
            fp = self._fingerprint_step(ring, onset, before, after)
            model = self.model
            p = model.proba(fp)[0] if fp is not None and model is not None else None
            with self._lock:
                w = self._walks.get(wn)
                if w is None:
                    continue
                w.pending -= 1
                if fp is None:
                    self.skipped += 1
                    continue
                w.fps.append([float(v) for v in fp])
                if p is not None:
                    w.proba.append(p.tolist())
            if p is not None:
                self._publish_walk(w, fs, pace_model, onset)
        with self._lock:
            self._queue = keep
        return self._finish_walks(ring.head, fs, pace_model)

    def _fingerprint_step(self, ring: Any, onset: int, before: int, after: int) -> np.ndarray | None:
        lo, data, ok = ring.read(onset - before, onset + after)
        if lo != onset - before or len(ok) != before + after or not ok.all():
            return None
        x = FP.filter_raw(data[:, :2].astype(np.float64), self._pack)
        approx = int(round(before * len(x) / (before + after)))
        e = FP.envelope(x)
        win = FP.step_window(x, FP.anchor(e, approx))
        if win is None:
            return None
        return FP.fingerprint(win)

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
        n = 0
        for w in done:
            with self._lock:
                enrolling = dict(self.enrol)
            n += self._keep(w, fs, enrolling) if enrolling["person"] else self._check(w, fs, pace_model)
        return n

    # ------------------------------------------------------------------------------------------- check

    def set_truth(self, person: str | None, pace: str | None) -> None:
        if pace is not None and pace not in PACES:
            raise ValueError(f"pace must be one of {PACES}")
        with self._lock:
            self.truth = {"person": person or None, "pace": pace}
            if person:
                self.enrol = {"person": None, "pace": None}  # a walk is either checked or enrolled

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

    # ------------------------------------------------------------------------------------------- enrol

    def set_enrol(self, person: str | None, pace: str | None) -> None:
        if pace is not None and pace not in PACES:
            raise ValueError(f"pace must be one of {PACES}")
        with self._lock:
            self.enrol = {"person": person or None, "pace": pace if person else None}
            if person:
                self.truth = {"person": None, "pace": None}

    def _keep(self, w: _Walk, fs: float, enrolling: dict) -> int:
        cad = cadence_spm(np.asarray(w.onsets, dtype=np.float64) / fs)
        row = {
            "t": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "walk": f"{self._session}-{w.no}",
            "person": enrolling["person"],
            "pace": enrolling["pace"],
            "steps": len(w.onsets),
            "cadence_spm": cad,
            "fps": [[round(v, 7) for v in fp] for fp in w.fps],
        }
        kept = len(w.fps) >= MIN_SCORED
        summary = {k: row[k] for k in ("t", "walk", "person", "pace", "steps", "cadence_spm")}
        summary.update(fingerprinted=len(w.fps), kept=kept)
        with self._lock:
            self.enrol_last = summary
            if kept:
                self.enrolled.append(row)
        if kept and self.enrol_path is not None:
            try:
                with open(self.enrol_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")
            except OSError as exc:
                self.mgr.host_log(f"person enrol: cannot write {self.enrol_path}: {exc}", 2)
        self.mgr.publish({"type": "locate_enrol", **summary})
        return 1

    def undo_enrol_walk(self) -> dict | None:
        """Drop the newest enrolled walk (a mistaken label). Returns it, or None when there is none."""
        with self._lock:
            if not self.enrolled:
                return None
            row = self.enrolled.pop()
            self._write_enrolled()
            self.enrol_last = None
        return {k: row.get(k) for k in ("t", "walk", "person", "pace")}

    def clear_enrol(self) -> str | None:
        """Start the enrolment over: the file is renamed (kept), the list emptied. Returns the new file name."""
        with self._lock:
            self.enrolled = []
            self.enrol_last = None
            if self.enrol_path is None or not self.enrol_path.exists():
                return None
            dest = self.enrol_path.with_name(f"footprint_enrol_{time.strftime('%Y%m%d-%H%M%S')}.jsonl")
            self.enrol_path.replace(dest)
            return dest.name

    def _enrol_counts(self, rows: list[dict] | None = None) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for r in self.enrolled if rows is None else rows:
            c = out.setdefault(r["person"], {"walks": 0, "steps": 0, "slow": 0, "normal": 0, "fast": 0})
            c["walks"] += 1
            c["steps"] += len(r["fps"])
            if r.get("pace") in PACES:
                c[r["pace"]] += 1
        return out

    def _day1(self, data_root: Path) -> dict:
        key = str(Path(data_root).resolve())
        if self._day1_cache is None or self._day1_cache[0] != key:
            self._day1_cache = (key, FP.collect_steps(Path(data_root), self._pack))
        return self._day1_cache[1]

    def refit(self, with_day1: bool, data_root: Path | None) -> dict:
        """Fit footprint.json (and pace.json when the enrolled walks carry paces) from the walks enrolled here, plus
        the day-1 recordings when asked. The old files go to *_prev.json. Raises RefitError with a reason."""
        if self.model_path is None or self.pace_path is None:
            raise RefitError("the Lab has no state folder")
        if not self._refit_lock.acquire(blocking=False):
            raise RefitError("a refit is already running")
        try:
            with self._lock:
                rows = list(self.enrolled)
                self.refit_state = {"state": "running", "with_day1": with_day1}
            counts = self._enrol_counts(rows)
            few = [p for p, c in counts.items() if c["walks"] < MIN_ENROL_WALKS]
            if few or not counts or (len(counts) < 2 and not with_day1):
                need = "of each person" if with_day1 else "of at least two people"
                raise RefitError(
                    f"needs at least {MIN_ENROL_WALKS} walks enrolled here {need}"
                    + (f" (too few: {', '.join(sorted(few))})" if few else "")
                )
            X = [fp for r in rows for fp in r["fps"]]
            y = [r["person"] for r in rows for _ in r["fps"]]
            walks = [f"here:{r['walk']}" for r in rows for _ in r["fps"]]
            groups = list(walks)  # each walk enrolled here is held out on its own
            cad = [(r["cadence_spm"], r["person"], r["pace"]) for r in rows if r.get("pace") and r.get("cadence_spm")]
            source = "here"
            if with_day1:
                if data_root is None or not Path(data_root).is_dir():
                    raise RefitError("no data root with the day-1 recordings on this machine")
                try:
                    d1 = self._day1(Path(data_root))
                except (OSError, ValueError) as exc:
                    raise RefitError(f"day-1 recordings: {exc}") from exc
                X += [list(v) for v in d1["X"]]
                y += list(d1["y"])
                walks += [f"day1:{w}" for w in d1["walks"]]
                groups += [f"day1:{g}" for g in d1["groups"]]
                cad += list(zip(d1["cadence"], d1["cadence_person"], d1["cadence_pace"], strict=True))
                source = "here+day1"
            info = {
                "source": source,
                "fitted": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "walks_here": {p: c["walks"] for p, c in counts.items()},
            }
            try:
                model, report = FP.fit_footprint_model(np.asarray(X, np.float64), y, walks, groups, info=info)
            except ValueError as exc:
                raise RefitError(str(exc)) from exc
            here = [r for r in report["heldout"] if r["walk"].startswith("here:")]
            thr = report["unknown_threshold"]
            res_here = {"walks": len(here), "right": 0, "unknown": 0, "wrong": 0}
            for r in here:
                k = "unknown" if r["confidence"] < thr else ("right" if r["said"] == r["person"] else "wrong")
                res_here[k] += 1
            pace_note = "kept: no pace labels on the enrolled walks"
            pace_model = None
            if cad:
                try:
                    c, p, q = zip(*cad, strict=True)
                    pace_model = fit_pace_model(list(c), list(p), list(q), info={"source": source})
                    pace_note = "refit"
                except ValueError as exc:
                    pace_note = f"kept: {exc}"
            for cur in (self.model_path, self.pace_path):
                if cur.exists() and not (cur is self.pace_path and pace_model is None):
                    shutil.copy2(cur, cur.with_name(cur.stem + "_prev.json"))
            self.model_path.write_text(json.dumps(model.to_dict(), indent=1), encoding="utf-8")
            if pace_model is not None:
                self.pace_path.write_text(json.dumps(pace_model.to_dict(), indent=1), encoding="utf-8")
            self._model_mtime = None
            self.reload()
            result = {
                "state": "done",
                "t": info["fitted"],
                "source": source,
                "steps": int(len(y)),
                "walks_here": info["walks_here"],
                "unknown_threshold": thr,
                "heldout_all": {"walks": report["heldout_walks"], "accuracy": report["heldout_walk_accuracy"]},
                "heldout_here": res_here,
                "pace": pace_note,
            }
            with self._lock:
                self.refit_state = result
            return result
        except RefitError as exc:
            with self._lock:
                self.refit_state = {"state": "error", "error": str(exc), "with_day1": with_day1}
            raise
        finally:
            self._refit_lock.release()

    def restore_previous(self) -> list[str]:
        """Undo the last refit: footprint_prev.json (and pace_prev.json) back in place. Returns the files restored."""
        if self.model_path is None or self.pace_path is None:
            return []
        done = []
        for cur in (self.model_path, self.pace_path):
            prev = cur.with_name(cur.stem + "_prev.json")
            if prev.exists():
                prev.replace(cur)
                done.append(cur.name)
        self._model_mtime = None
        self.reload()
        with self._lock:
            self.refit_state = {"state": "restored", "files": done} if done else self.refit_state
        return done

    # -------------------------------------------------------------------------------------------- view

    def view(self) -> dict:
        m = self.model
        prev = self.model_path.with_name("footprint_prev.json") if self.model_path is not None else None
        with self._lock:
            return {
                "model": {
                    "loaded": m is not None,
                    "classes": list(m.classes) if m else [],
                    "unknown_threshold": m.unknown_threshold if m else None,
                    "steps": (m.info or {}).get("steps") if m else None,
                    "source": (m.info or {}).get("source", "day1") if m else None,
                    "fitted": (m.info or {}).get("fitted") if m else None,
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
                "enrol": {
                    "person": self.enrol["person"],
                    "pace": self.enrol["pace"],
                    "counts": self._enrol_counts(),
                    "last": self.enrol_last,
                    "min_walks": MIN_ENROL_WALKS,
                    "refit": dict(self.refit_state),
                    "can_undo_refit": bool(prev is not None and prev.exists()),
                },
            }
