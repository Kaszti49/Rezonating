"""Loader for the public FootprintID dataset (Zenodo 4691144, CC BY 4.0).

Pan et al. 2017 / Dong et al. 2021: 10 people walking a concrete hallway past 5 SM-24 geophones at 8 walking speeds.
The data is one MATLAB file ``People.mat`` holding ``people{i}.Sen{j}.S{k}{t, n}``: person ``i`` (1..10), sensor
``j`` (1..5), speed ``k`` (1..8), trace ``t`` (one walk past the sensors, 10 to 13 per set) and amplifier level
``n`` (1..3). Each cell is one trace: a 1-D series of ADC values (10-bit, roughly -512..511; the file calls them
volts). Some cells are empty ("sensory issues", ``read_data.m``), and whole sensors are missing (an empty
``uint8`` array instead of a struct): sensors 2, 3 and 4 for people 7-10 and sensor 4 for person 6. Only
sensors 1 and 5 have all 10 people.

Facts checked on 2026-12-07 (``60 Research/FootprintID dataset.md``):

- **Sample rate 1000 Hz.** The Zenodo page says 1000 Hz; ``read_data.m`` plots with ``fs = 25600`` (the later
  Stanford DAQ rate). The step cadence decides it: the metronome rates in ``Experiment Introduction.pdf`` against
  the step spacing in samples give a median of 993 Hz over 315 traces, so :data:`FS_HZ` is 1000.
- **Amplifier order** ``n = 1, 2, 3`` is 6000x, 4000x, 2000x (``read_data.m``; the peak amplitudes fall in that
  order). The Zenodo page lists the opposite order. The 6000x copy runs close to the 10-bit limit, so the
  default here is the 2000x copy.
- **Speeds** ``k = 1..7`` are metronome step rates mu, mu+sigma, mu+2sigma, mu+3sigma, mu-sigma, mu-2sigma,
  mu-3sigma (male 119, 127, 134, 142, 111, 103, 95 steps/min; female 125, 134, 143, 152, 116, 107, 98); ``k = 8`` is
  each person's own speed. Which people are female is not in the file.

The file stays on the data root (``<data_root>/public/footprintid/People.mat``), never in git.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

__all__ = [
    "FS_HZ",
    "GAIN_X_BY_INDEX",
    "N_PEOPLE",
    "N_SENSORS",
    "N_SPEEDS",
    "SPEED_NAMES",
    "Trace",
    "iter_traces",
    "load_traces",
]

FS_HZ = 1000.0
N_PEOPLE = 10
N_SENSORS = 5
N_SPEEDS = 8
GAIN_X_BY_INDEX: tuple[int, ...] = (6000, 4000, 2000)  # amplifier level n = 1, 2, 3
SPEED_NAMES: tuple[str, ...] = ("mu", "mu+1s", "mu+2s", "mu+3s", "mu-1s", "mu-2s", "mu-3s", "self")


@dataclass(frozen=True)
class Trace:
    """One walk past one sensor at one amplifier level.

    person, sensor, speed, trace are 1-based as in the MATLAB file; ``x``: (n_samples,), float32, ADC values at
    :data:`FS_HZ` (offset not removed).
    """

    person: int
    sensor: int
    speed: int
    trace: int
    gain_x: int
    x: np.ndarray

    @property
    def walk_id(self) -> str:
        """One id per walk, the same for every sensor that heard it: ``P<person>_s<speed>_t<trace>``."""
        return f"P{self.person}_s{self.speed}_t{self.trace}"


def _cell(obj: np.ndarray, field: str) -> np.ndarray:
    """``obj.field`` of a 1x1 MATLAB struct loaded by :func:`scipy.io.loadmat` (``squeeze_me=False``)."""
    return obj[field][0, 0]


def iter_traces(path: str | os.PathLike[str], gain_x: int = 2000) -> Iterator[Trace]:
    """Every non-empty trace at amplifier ``gain_x`` (6000, 4000 or 2000), in person, sensor, speed, trace order.

    Empty cells and cells without a finite sample are skipped. NaN or inf samples inside a trace raise, since a
    silent repair would hide a lost sample.
    """
    from scipy.io import loadmat  # imported here so the package imports without reading MATLAB files

    if gain_x not in GAIN_X_BY_INDEX:
        raise ValueError(f"gain_x must be one of {GAIN_X_BY_INDEX}, got {gain_x}")
    n_idx = GAIN_X_BY_INDEX.index(gain_x)
    people = loadmat(os.fspath(path), squeeze_me=False)["people"]
    if people.size != N_PEOPLE:
        raise ValueError(f"expected {N_PEOPLE} people, found {people.size}")
    for pi in range(people.size):
        sensors = _cell(people.flat[pi], "Sen")
        for si in range(sensors.size):
            sensor = sensors.flat[si]
            if sensor.size == 0 or sensor.dtype.names is None:
                continue  # sensor not recorded for this person (sensors 2-4 for people 7-10, sensor 4 for 6)
            speeds = _cell(sensor, "S")
            for ki in range(speeds.size):
                cells = speeds.flat[ki]
                if cells.size == 0:
                    continue
                if cells.ndim != 2 or cells.shape[1] <= n_idx:
                    raise ValueError(f"person {pi + 1} sensor {si + 1} speed {ki + 1}: cell shape {cells.shape}")
                for ti in range(cells.shape[0]):
                    x = np.asarray(cells[ti, n_idx], dtype=np.float64).ravel()
                    if x.size == 0:
                        continue
                    if not np.all(np.isfinite(x)):
                        if not np.any(np.isfinite(x)):
                            continue
                        raise ValueError(
                            f"person {pi + 1} sensor {si + 1} speed {ki + 1} trace {ti + 1}: non-finite samples"
                        )
                    yield Trace(pi + 1, si + 1, ki + 1, ti + 1, gain_x, x.astype(np.float32))


def load_traces(path: str | os.PathLike[str], gain_x: int = 2000) -> list[Trace]:
    """:func:`iter_traces` as a list."""
    return list(iter_traces(path, gain_x=gain_x))
