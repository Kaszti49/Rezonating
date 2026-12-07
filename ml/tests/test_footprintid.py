"""FootprintID loader on a small synthetic People.mat with the real nesting."""

from __future__ import annotations

import numpy as np
import pytest
from scipy.io import savemat

from rezonating_ml.footprintid import N_PEOPLE, iter_traces, load_traces


def _value(person: int, sensor: int, speed: int, trace: int, level: int) -> float:
    return float(person * 10000 + sensor * 1000 + speed * 100 + trace * 10 + level)


def _write_mat(path, *, empty_cell=None, empty_speed=None, nan_trace=None, empty_sensor=None) -> None:
    people = np.empty((1, N_PEOPLE), dtype=object)
    for p in range(1, N_PEOPLE + 1):
        sen = np.empty((1, 2), dtype=object)
        for s in range(1, 3):
            if empty_sensor == (p, s):
                sen[0, s - 1] = np.empty((0, 0), dtype=np.uint8)  # as in the real file
                continue
            spd = np.empty((1, 2), dtype=object)
            for k in range(1, 3):
                if empty_speed == (p, s, k):
                    spd[0, k - 1] = np.empty((0, 0), dtype=object)
                    continue
                cells = np.empty((2, 3), dtype=object)
                for t in range(1, 3):
                    for n in range(1, 4):
                        cells[t - 1, n - 1] = np.full(5 + t, _value(p, s, k, t, n))
                if empty_cell is not None and empty_cell[:3] == (p, s, k):
                    cells[empty_cell[3] - 1, empty_cell[4] - 1] = np.empty((0,))
                if nan_trace is not None and nan_trace[:3] == (p, s, k):
                    bad = np.full(6, _value(p, s, k, 1, 3))
                    bad[2] = np.nan
                    cells[nan_trace[3] - 1, 2] = bad
                spd[0, k - 1] = cells
            sen[0, s - 1] = {"S": spd}
        people[0, p - 1] = {"Sen": sen}
    savemat(path, {"people": people})


def test_indices_and_gain_levels(tmp_path):
    f = tmp_path / "People.mat"
    _write_mat(f)
    for gain_x, level in ((6000, 1), (4000, 2), (2000, 3)):
        traces = load_traces(f, gain_x=gain_x)
        assert len(traces) == N_PEOPLE * 2 * 2 * 2
        for tr in traces:
            assert tr.gain_x == gain_x
            assert tr.x.dtype == np.float32
            assert tr.x.size == 5 + tr.trace
            assert np.all(tr.x == _value(tr.person, tr.sensor, tr.speed, tr.trace, level))
    first = load_traces(f)[0]
    assert (first.person, first.sensor, first.speed, first.trace) == (1, 1, 1, 1)
    assert first.walk_id == "P1_s1_t1"


def test_empty_cells_are_skipped(tmp_path):
    f = tmp_path / "People.mat"
    _write_mat(f, empty_cell=(3, 2, 1, 2, 3), empty_speed=(4, 1, 2))
    traces = load_traces(f, gain_x=2000)
    keys = {(t.person, t.sensor, t.speed, t.trace) for t in traces}
    assert (3, 2, 1, 2) not in keys
    assert not any((p, s, k) == (4, 1, 2) for p, s, k, _ in keys)
    assert len(traces) == N_PEOPLE * 8 - 1 - 2
    # the empty cell is only at level 3: the 4000x copy still has it
    assert (3, 2, 1, 2) in {(t.person, t.sensor, t.speed, t.trace) for t in load_traces(f, gain_x=4000)}


def test_missing_sensor_is_skipped(tmp_path):
    f = tmp_path / "People.mat"
    _write_mat(f, empty_sensor=(7, 2))
    traces = load_traces(f)
    assert not any(t.person == 7 and t.sensor == 2 for t in traces)
    assert len(traces) == N_PEOPLE * 8 - 4


def test_nan_inside_a_trace_raises(tmp_path):
    f = tmp_path / "People.mat"
    _write_mat(f, nan_trace=(2, 1, 1, 1))
    with pytest.raises(ValueError, match="non-finite"):
        load_traces(f, gain_x=2000)
    assert len(load_traces(f, gain_x=6000)) == N_PEOPLE * 8


def test_bad_gain_is_refused(tmp_path):
    with pytest.raises(ValueError, match="gain_x"):
        next(iter_traces(tmp_path / "missing.mat", gain_x=1000))
