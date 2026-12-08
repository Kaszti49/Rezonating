import pytest

from labsorter.fetch import Fetcher
from labsorter.gcode import DryRun, GcodeMachine
from labsorter.layout import build_layout
from labsorter.motion import plan

LIMITS = {"x": (0.4, 0.8), "z": (0.3, 0.8)}


def test_trapezoid_respects_limits_and_ends_on_target():
    mv = plan({"x": 0.0, "z": 0.0}, {"x": 2.0}, LIMITS)
    assert mv.sample(mv.duration)["x"] == pytest.approx(2.0)
    assert mv.sample(mv.duration)["z"] == 0.0
    dt = 1e-3
    prev, prev_v = 0.0, 0.0
    t = dt
    while t < mv.duration:
        x = mv.sample(t)["x"]
        v = (x - prev) / dt
        assert v <= 0.4 + 1e-6
        assert abs(v - prev_v) / dt <= 0.8 * 1.05 + 1e-3
        prev, prev_v, t = x, v, t + dt
    assert mv.duration == pytest.approx(2.0 / 0.4 + 0.4 / 0.8, rel=1e-6)


def test_short_move_is_triangular_and_synchronised():
    mv = plan({"x": 0.0, "z": 0.0}, {"x": 0.01, "z": 0.02}, LIMITS)
    half = mv.sample(mv.duration / 2)
    assert half["x"] == pytest.approx(0.005)
    assert half["z"] == pytest.approx(0.01)


def test_gcode_fetch_sequence():
    lay = build_layout()
    t = DryRun()
    f = Fetcher(GcodeMachine(lay, t))
    rep = f.round_trip("C06R1-A2", hold=3)
    text = "\n".join(t.lines)
    assert "B23.000" in text and "B0.000" in text        # pin up and down
    assert "G4 P3.00" in text                            # hold for the person
    assert t.lines.index("G1 B23.000 F6000") < next(i for i, l in enumerate(t.lines) if "A137" in l)
    assert 10 < rep.total < 60
