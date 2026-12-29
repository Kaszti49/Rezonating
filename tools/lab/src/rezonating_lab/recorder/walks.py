"""Walk recordings that count their own passes (the Lab's Walks page, WEB_API.md section 17).

One recording holds one combination (floor, footwear, pace) of one walker: ``start()`` starts the recorder, the first
``LEAD_S`` seconds are the time to get into place, then every walk past the device becomes a ``walk`` label by itself,
and the recording stops by itself after the wanted number of passes.

:class:`PassFinder` is the rule that labelled the 2026-12-14 recordings after each stop, made causal so it can run live:
5-80 Hz, the peak of every 50 ms, active above ten times the 20th percentile, and 2 s without activity ends a pass. On
that day (one floor, 11 rounds of P1) real passes held steps for 1.0 to 6.7 s and other noises for 0.1 to 0.9 s, plus one
of 1.4 s. ``MIN_PASS_S`` sits between them: chosen on those same rounds, so it is in-sample, and the margin is thin.
Nothing here is lost when the rule is wrong: the whole recording is in the WAV and the labels can be made again.
"""

from __future__ import annotations

import threading
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import Field
from rezonating_ml import io
from scipy.signal import butter, sosfilt, sosfilt_zi

from ..link import codec
from .forms import LabelOverrides, Pace, SessionForm
from .recording import RecordError, Recorder

PROTOCOL = "home-walks-v1"
STREAM = "adc_raw"
TARGET = 10
LEAD_S = 3.0  # time to get into place after Record

BLOCK_S = 0.05
BAND_HZ = (5.0, 80.0)
NOISE_PCT = 20.0
NOISE_FACTOR = 10.0
NOISE_WINDOW_S = 30.0  # the 20th percentile is taken over this much signal
MIN_THRESHOLD_V = 0.3e-3  # only for a very quiet floor; on 2026-12-14 ten times the percentile was 1.6 mV or more
GAP_S = 2.0  # this long without a step ends a pass
MIN_PASS_S = 0.95  # shorter activity is a noise, not a walk
PAD_S = 0.5  # label padding around the first and the last step
SETTLE_S = 0.3  # the filter's own start is not signal
SEED_S = 20.0  # signal from before Record that gives the first noise level

ACTIVE = ("countdown", "recording", "finishing")


@dataclass
class Pass:
    """Activity from ``first`` to ``last`` (sample indices, half-open)."""

    first: int
    last: int
    peak_v: float

    def span_s(self, fs_hz: float) -> float:
        return (self.last - self.first) / fs_hz


class PassFinder:
    """Feed contiguous samples (volts, any number of channels); get finished passes back."""

    def __init__(self, fs_hz: float, noise: Iterable[float] = ()) -> None:
        self.fs_hz = fs_hz
        self.block = max(1, int(round(BLOCK_S * fs_hz)))
        self._sos = butter(4, BAND_HZ, "bandpass", fs=fs_hz, output="sos")
        self._zi: np.ndarray | None = None
        self._rest: np.ndarray | None = None
        self._next = 0  # index of the first sample of ``_rest``
        self._skip_until = 0
        self.noise: deque[float] = deque(noise, maxlen=int(NOISE_WINDOW_S / BLOCK_S))
        self.arm_at: int | None = None  # no pass starts before this sample; None = never
        self.current: Pass | None = None
        self.level_v = 0.0
        self.ignored = 0  # activity too short to be a walk

    @property
    def threshold_v(self) -> float:
        if not self.noise:
            return float("inf")
        return max(NOISE_FACTOR * float(np.percentile(self.noise, NOISE_PCT)), MIN_THRESHOLD_V)

    def gap(self) -> None:
        """Samples are missing: start the filter again (an open pass stays open)."""
        self._zi = self._rest = None

    def feed(self, first: int, x: np.ndarray) -> list[Pass]:
        if self._zi is None or self._rest is None:
            zi = sosfilt_zi(self._sos)  # (sections, 2): the state of a signal that was always at its first value
            self._zi = zi[:, :, None] * x[0][None, None, :]
            self._rest = np.empty((0, x.shape[1]))
            self._next = first
            self._skip_until = first + int(SETTLE_S * self.fs_hz)
        y, self._zi = sosfilt(self._sos, x, axis=0, zi=self._zi)
        buf = np.concatenate((self._rest, y))
        n = len(buf) // self.block
        done: list[Pass] = []
        for k in range(n):
            at = self._next + k * self.block
            if at < self._skip_until:
                continue
            p = self._block(at, float(np.abs(buf[k * self.block : (k + 1) * self.block]).max()))
            if p is not None:
                done.append(p)
        self._rest = buf[n * self.block :]
        self._next += n * self.block
        return done

    def _block(self, at: int, peak: float) -> Pass | None:
        self.noise.append(peak)
        self.level_v = peak
        end = at + self.block
        if self.arm_at is None or at < self.arm_at:
            return None
        cur = self.current
        if peak > self.threshold_v:
            if cur is None:
                self.current = Pass(at, end, peak)
            else:
                cur.last, cur.peak_v = end, max(cur.peak_v, peak)
        elif cur is not None and end - cur.last >= GAP_S * self.fs_hz:
            self.current = None
            if cur.span_s(self.fs_hz) >= MIN_PASS_S:
                return cur
            self.ignored += 1
        return None


class WalkForm(SessionForm):
    """What the Walks page sends: the recorder's form with one walker, plus the choices of this recording.
    The protocol, the stream and the marker are fixed (:meth:`session_form`)."""

    floor: str = Field(min_length=1, max_length=40)
    surface: str = Field(min_length=1, max_length=120)
    footwear: str = Field(min_length=1, max_length=40)
    persons: list[str] = Field(min_length=1, max_length=1)
    shoes: bool
    pace: Pace
    target: int = Field(default=TARGET, ge=1, le=50)

    def session_form(self) -> SessionForm:
        own = self.model_dump(include=set(SessionForm.model_fields))
        fixed = {"protocol": PROTOCOL, "streams": [STREAM], "marker": False, "marker_host": None, "runner": False}
        return SessionForm.model_validate(own | fixed)


class WalkSession:
    """Drives the recorder for one :class:`WalkForm`. ``tick()`` is called about ten times a second."""

    def __init__(self, mgr: Any, rec: Recorder) -> None:
        self.mgr = mgr
        self.rec = rec
        self._lock = threading.RLock()
        self._stopper: threading.Thread | None = None
        self._reset("off", None)

    def _reset(self, state: str, form: WalkForm | None) -> None:
        self.state = state  # off | countdown | recording | finishing | done | failed
        self.form = form
        self.session: str | None = None
        self.passes: list[dict] = []
        self._finder: PassFinder | None = None
        self._ring: Any = None
        self._epoch = -1
        self._cursor = 0
        self._scale = np.ones(1)
        self._full_scale = 2**23
        self._clipped = 0
        self._clipped_seen = 0
        self._fs = 0.0

    # ------------------------------------------------------------------------------------ view

    def view(self) -> dict:
        with self._lock:
            f, form = self._finder, self.form
            go_in = None
            if self.state == "countdown" and f is not None and f.arm_at is not None:
                go_in = round(max(0.0, (f.arm_at - self._cursor) / self._fs), 2)
            thr = f.threshold_v if f is not None else float("inf")
            return {
                "type": "walks",
                "state": self.state,
                "session": self.session,
                "target": form.target if form else TARGET,
                "done": len(self.passes),
                "go_in_s": go_in,
                "in_pass": f is not None and f.current is not None,
                "level_mv": round(f.level_v * 1e3, 3) if f else None,
                "threshold_mv": round(thr * 1e3, 3) if np.isfinite(thr) else None,
                "clipped": self._clipped,
                "ignored": f.ignored if f else 0,
                "passes": [dict(p) for p in self.passes],
                "form": form.model_dump(include={"room", "floor", "surface", "persons", "footwear", "pace"})
                if form
                else None,
            }

    def _publish(self) -> None:
        with self._lock:  # built and sent under the lock, so views go out in the order the state changed
            self.mgr.publish(self.view())

    # ---------------------------------------------------------------------------------- commands

    def start(self, form: WalkForm) -> dict:
        """Start the recorder and the countdown. Every reason not to start is the recorder's own error."""
        session_form = form.session_form()
        with self._lock:
            if self.state in ACTIVE:
                raise RecordError("recording_active", "A walk recording is already running; stop it first.")
            noise = self._seed_noise()
            self.rec.start(session_form)
            self._reset("countdown", form)
            self.session = self.rec.session
            got = self._stream()
            if got is None:  # pragma: no cover - the recorder just started this stream
                self.state = "failed"
                raise RecordError("no_stream", "The node has no adc_raw stream.")
            ring, info = got
            self._ring, self._epoch, self._fs = ring, ring.epoch, float(info["fs_hz"])
            self._scale = np.asarray(info["scale"], dtype=np.float64)
            self._full_scale = int(info["full_scale"])
            self._finder = PassFinder(self._fs, noise)
            self._cursor = -1  # the first tick starts at the oldest sample of this recording
        self._publish()
        return self.view()

    def stop(self) -> dict:
        """Stop by hand. Steps that are not counted yet are left out: they are the way to the laptop."""
        with self._lock:
            if self.state not in ACTIVE:
                raise RecordError("not_recording", "No walk recording is running.")
            self.state = "finishing"
        try:
            return self.rec.stop()
        finally:
            with self._lock:
                self.state = "done"
            self._publish()

    def undo(self) -> dict:
        """Remove the last counted pass (someone else walked by, a stumble) and give the time to get into place again:
        the walker had to come to the laptop, and those steps are no pass."""
        with self._lock:
            if self.state != "recording" or not self.passes:
                raise RecordError("nothing_to_undo", "There is no counted pass to remove.")
            self.rec.delete_label(self.passes[-1]["id"])
            self.passes.pop()
            if self._finder is not None:
                self._finder.current = None
                self._finder.arm_at = self._cursor + int(LEAD_S * self._fs)
            self.state = "countdown"
        self._publish()
        return self.view()

    # -------------------------------------------------------------------------------------- work

    def _stream(self) -> tuple[Any, dict] | None:
        name = codec.STREAM_NAMES[codec.STREAM_ADC_RAW]
        sid = next((s for s, n in self.mgr.stream_names().items() if n == name), None)
        ring = self.mgr.rings.get(sid) if sid is not None else None
        info = self.mgr.stream_info(sid) if sid is not None else None
        return (ring, info) if ring is not None and info is not None and info.get("fs_hz") else None

    def _seed_noise(self) -> list[float]:
        """Block peaks of the signal before Record: the floor's noise is known before the first step."""
        got = self._stream()
        if got is None:
            return []
        ring, info = got
        first, data, valid = ring.read_last(int(SEED_S * info["fs_hz"]))
        f = PassFinder(float(info["fs_hz"]))
        for s, e in _runs(valid):
            f.gap()
            f.feed(first + s, data[s:e].astype(np.float64) * np.asarray(info["scale"]))
        return list(f.noise)

    def tick(self) -> None:
        with self._lock:
            if self.state not in ("countdown", "recording"):
                return
            if self.rec.state != "recording" or self.rec.session != self.session:
                self.state = "done"  # stopped on the Record page, or the link was lost: the recorder says which
            else:
                self._follow()
            finish = self.state == "recording" and len(self.passes) >= (self.form.target if self.form else TARGET)
            if finish:
                self.state = "finishing"
                self._stopper = threading.Thread(target=self._auto_stop, name="rzlab-walks-stop", daemon=True)
        self._publish()
        if finish and self._stopper is not None:
            self._stopper.start()

    def _auto_stop(self) -> None:
        try:
            self.rec.stop(ended_by="all_passes")
        except Exception as exc:  # noqa: BLE001 - the recorder reports its own failure; the page must not hang
            self.mgr.host_log(f"walks: the automatic stop failed: {exc}", 2)
        with self._lock:
            self.state = "done"
        self._publish()

    def _follow(self) -> None:
        ring, f = self._ring, self._finder
        if f is None or ring.epoch != self._epoch:
            return
        if self._cursor < 0:
            oldest = ring.oldest()
            if oldest is None:
                return  # no sample yet
            self._cursor = int(oldest)
            f.arm_at = self._cursor + int(LEAD_S * self._fs)
        first, data, valid = ring.read(self._cursor, ring.head)
        for s, e in _runs(valid):
            if first + s != self._cursor:
                f.gap()
            codes = data[s:e]
            self._clipped += int((np.abs(codes.astype(np.int64)) >= self._full_scale - 1).any(axis=1).sum())
            self._cursor = first + e  # before the labels: if one fails, these samples are not read twice
            for p in f.feed(first + s, codes.astype(np.float64) * self._scale):
                if len(self.passes) < (self.form.target if self.form else TARGET):
                    self._label(p)
        if self.state == "countdown" and f.arm_at is not None and self._cursor >= f.arm_at:
            self.state = "recording"

    def _label(self, p: Pass) -> None:
        f, form = self._finder, self.form
        assert f is not None and form is not None
        pad = int(PAD_S * self._fs)
        i0, i1 = max(p.first - pad, f.arm_at or 0), min(p.last + pad, self._cursor)
        tags = LabelOverrides(label="walk", person=form.persons[0], pace=form.pace, shoes=form.shoes)
        mark = self.rec.mark_span(STREAM, i0, max(i1, p.last), tags)
        self.passes.append(
            {
                "id": mark["id"],
                "n": len(self.passes) + 1,
                "start_s": mark["start_s"],
                "walk_s": round(p.span_s(self._fs), 1),
                "peak_mv": round(p.peak_v * 1e3, 1),
                "clipped": self._clipped - self._clipped_seen,
            }
        )
        self._clipped_seen = self._clipped


def _runs(valid: np.ndarray) -> list[tuple[int, int]]:
    """Half-open runs of received samples."""
    if not len(valid):
        return []
    edges = np.flatnonzero(np.diff(np.concatenate(([0], valid.view(np.int8), [0]))))
    return list(zip(edges[0::2].tolist(), edges[1::2].tolist(), strict=True))


def recorded_walks(data_root: Path | None) -> list[dict]:
    """Every walk recording in the data root: what was walked and how many passes it holds, oldest first."""
    if data_root is None or not data_root.is_dir():
        return []
    out: list[dict] = []
    for path in sorted(data_root.glob("*/*.adc.json")):
        try:
            doc = io.load_sidecar(path)
            notes = io.parse_rzlab_notes(doc.get("notes") or "")
        except (OSError, ValueError):
            continue  # not readable: `rzlab validate` reports it
        if doc.get("protocol") != PROTOCOL:
            continue
        walks = [x for x in doc.get("labels", []) if x.get("label") == "walk"]
        out.append(
            {
                "session": doc["session"],
                "floor": notes.get("floor"),
                "surface": next((c["surface"] for c in doc.get("channels", []) if c.get("surface")), None),
                "footwear": notes.get("footwear"),
                "pace": walks[0].get("pace") if walks else None,
                "person": walks[0].get("person") if walks else None,
                "passes": len(walks),
                "simulated": notes.get("source") == "sim",
            }
        )
    return out
