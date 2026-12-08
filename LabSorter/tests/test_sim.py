"""Full physics runs. A few minutes in total."""
import dataclasses

import pytest

from labsorter.config import PROJECT_ROOT
from labsorter.fetch import Fetcher
from labsorter.layout import build_layout
from labsorter.machine import MotionError
from labsorter.scenarios import walking_person
from labsorter.sim import SafetyStop, SimMachine

CFG = PROJECT_ROOT / "config"


@pytest.fixture(scope="module")
def current():
    return build_layout(CFG / "shelf_current.yaml")


@pytest.mark.parametrize("slot_id", [
    "C03R2-B4",   # white drawer with stop
    "C06R1-A2",   # blue bin (sticks out 20 mm, no stop)
    "C10R3-W",    # wide bottom drawer with stop, top row, next to the port
    "C07R3-B1",   # white drawer between two bin columns, top of the wall
])
def test_deliver_to_port_and_put_back(current, slot_id):
    sim = SimMachine(current)
    f = Fetcher(sim)
    s = current.slot(slot_id)
    rep = f.deliver(slot_id)
    # the drawer stands level in the port slot, fully pushed in
    port = current.port_slot(rep.port)
    pos = sim.data.xpos[sim.drawer_body(s)]
    assert pos[0] == pytest.approx(port.x, abs=0.004)
    assert pos[1] == pytest.approx(s.front_y, abs=0.004)
    assert pos[2] == pytest.approx(port.floor_z + (current.stop.tab_h if s.stop else 0), abs=0.003)
    assert sim.drawer_tilt_deg(s) < 1.5
    assert abs(sim.position()["x"] - port.x) > 0.5          # robot parked away from the port
    rep = f.give_back(slot_id, rep)
    assert rep.seat_error < current.robot.seat_tolerance
    assert sim.collisions == [], sim.collisions


def test_white_drawer_really_needs_the_lift(current):
    """Without the lift the stop holds the drawer: proves the stop is modelled."""
    no_lift = dataclasses.replace(current, stop=dataclasses.replace(current.stop, lift=0.0))
    sim = SimMachine(no_lift)
    with pytest.raises(MotionError):
        Fetcher(sim).deliver("C03R2-B4")


def test_port_holds_several_drawers(current):
    sim = SimMachine(current)
    f = Fetcher(sim)
    a = f.deliver("C02R1-B8")
    b = f.deliver("C02R1-B7")                 # same shape, second port slot
    assert {a.port, b.port} == {"P1", "P2"}
    f.give_back("C02R1-B8")
    f.give_back("C02R1-B7")
    assert sim.collisions == []


@pytest.mark.parametrize("variant,slot_id", [("shelf_wide.yaml", "C14R3-A1"),
                                             ("shelf_tall.yaml", "C10R4-C1")])
def test_expanded_shelves_reach_new_corners(variant, slot_id):
    lay = build_layout(CFG / variant)
    sim = SimMachine(lay)
    rep = Fetcher(sim).round_trip(slot_id, hold=0.2)
    assert rep.seat_error < lay.robot.seat_tolerance
    assert sim.collisions == []


def test_robot_waits_for_person_in_its_path(current):
    sim = SimMachine(current)
    sim.person_path = walking_person(x=2.0, t_start=4.0, stay=6.0)
    Fetcher(sim).deliver("C02R2-B4")
    assert sim.safety_events, "person was not detected"
    ev = sim.safety_events[0]
    assert ev.sensor.startswith("tof_col") and ev.resumed is not None
    assert sim.collisions == []


def test_drawer_left_open_stops_the_robot():
    lay = build_layout(CFG / "shelf_current.yaml")
    lay.safety = dataclasses.replace(lay.safety, timeout=3.0)
    sim = SimMachine(lay)
    target = lay.slot("C04R2-B4")
    sim.move({"z": target.floor_z - lay.robot.drop_on_pick})
    sim.pull_drawer_by_hand(lay.slot("C02R2-A4"), 0.06)
    with pytest.raises(SafetyStop):
        Fetcher(sim).deliver(target.id)
    assert sim.collisions == []


def test_misaligned_robot_is_detected(current):
    """18 mm too far right: the pin lands on the handle post and cannot rise."""
    sim = SimMachine(current, calibration_error={"x": 0.018})
    with pytest.raises(MotionError):
        Fetcher(sim).deliver("C03R2-B4")
