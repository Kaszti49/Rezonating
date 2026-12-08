"""Delivery and put-back sequences. Machine-agnostic: the same code drives the
simulator and the real gantry.

The tool is a flat tray with a hook carriage underneath. A pin on the hook carriage
rises through a slot in the tray into the gap behind the drawer's clip-on handle.

  deliver:   shelf -> tray -> free slot of the hand-over port next to the workbench,
             then the robot parks out of the way and is free for the next request
  give_back: port -> tray -> back into its home in the shelf

Pull:  line up under the drawer, tray against the shelf, pin up, hook pulls the drawer
       onto the tray. White drawers stop just before they are out: the robot lifts
       the tray a few mm so the drawer's tab clears the ridge, then pulls on.
Push:  line up a little above the floor, tray against the shelf, hook pushes the
       drawer home, back off 2 mm, pin down, back off.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .layout import Slot
from .machine import Machine


@dataclass(frozen=True)
class Place:
    """Somewhere a drawer can stand: its home in the shelf or a port slot."""
    name: str
    x: float
    floor_z: float
    ridge: bool = False


@dataclass
class Report:
    slot: str
    phases: list = field(default_factory=list)   # (name, seconds)
    port: str | None = None
    seat_error: float | None = None

    @property
    def total(self):
        return sum(t for _, t in self.phases)

    def __str__(self):
        parts = ", ".join(f"{n} {t:.1f}s" for n, t in self.phases)
        where = f" -> port {self.port}" if self.port else ""
        seat = "" if self.seat_error is None else f", seated within {self.seat_error * 1000:.1f} mm"
        return f"{self.slot}{where}: {self.total:.1f}s ({parts}){seat}"


class PortFull(RuntimeError):
    pass


class Fetcher:
    def __init__(self, machine: Machine):
        self.m = machine
        self.layout = machine.layout
        self.r = machine.robot
        self.handle = self.layout.handle
        self.stop = self.layout.stop
        self.port_contents: dict[str, str | None] = {p.id: None for p in self.layout.port}
        self.status = ""            # what the robot is doing, for UIs and videos

    # ---- geometry helpers (all in metres, see machine.py for axis meanings) -----------
    def home(self, s: Slot) -> Place:
        return Place(s.id, s.x, s.floor_z, ridge=s.stop)

    def port_place(self, port_id: str) -> Place:
        p = self.layout.port_slot(port_id)
        return Place(p.id, p.x, p.floor_z)

    def tray_y(self, s: Slot) -> float:
        return s.front_y - self.r.face_gap

    def h_engage(self, s: Slot) -> float:
        """Pin centred in the gap between drawer front and handle bar."""
        return self.tray_y(s) - (s.front_y - self.handle.standoff / 2)

    def h_pulled(self, s: Slot) -> float:
        """Hook position at which the whole drawer sits on the tray (3 mm margin)."""
        return self.handle.standoff + s.depth - self.r.pin_size / 2 + 0.003

    def h_stop(self, s: Slot) -> float:
        """Hook position at which the drawer's tab reaches the ridge."""
        return (self.tray_y(s) - self.r.pin_size / 2 + self.handle.standoff + s.depth
                - self.stop.tab_d - self.stop.ridge_back_y)

    def h_home(self, s: Slot) -> float:
        """Hook position at which the pin has pushed the drawer front back to its home."""
        return self.tray_y(s) - (s.front_y - self.r.pin_size / 2)

    def where_is(self, slot_id: str) -> str | None:
        for pid, sid in self.port_contents.items():
            if sid == slot_id.upper():
                return pid
        return None

    # ---- building blocks ----------------------------------------------------------------
    def _say(self, text):
        self.status = text
        if hasattr(self.m, "status"):
            self.m.status = text

    def _phase(self, report, name, fn):
        t0 = self.m.time()
        fn()
        report.phases.append((name, self.m.time() - t0))

    def _pull(self, s: Slot, place: Place):
        m, r = self.m, self.r
        z0 = place.floor_z - r.drop_on_pick
        self._say(f"Going to {place.name}")
        m.pin(False)
        m.move({"y": r.travel_y, "h": self.h_engage(s)})
        m.move({"x": place.x, "z": z0})
        self._say(f"Hooking {s.id}")
        m.move({"y": self.tray_y(s)}, "fine")
        m.pin(True)
        self._say(f"Pulling {s.id} out of {place.name}")
        if place.ridge and s.stop and self.stop is not None:
            m.move({"h": self.h_stop(s) - 0.002}, "fine")
            self._say(f"Lifting {s.id} over its stop")
            m.move({"z": z0 + self.stop.lift}, "fine")
        m.move({"h": self.h_pulled(s)}, "fine")
        m.move({"y": r.travel_y}, "carry")

    def _push(self, s: Slot, place: Place):
        m, r = self.m, self.r
        self._say(f"Carrying {s.id} to {place.name}")
        m.move({"x": place.x, "z": place.floor_z + r.lift_on_return}, "carry")
        self._say(f"Pushing {s.id} into {place.name}")
        m.move({"y": self.tray_y(s)}, "carry")
        m.move({"h": self.h_home(s)}, "fine")
        # back off before lowering: the pin is flush with the cabinet face here and
        # would scrape the shelf / the drawer below on its way down (found in sim)
        m.move({"h": self.h_home(s) + 0.002}, "fine")
        m.pin(False)
        # drop the tray clear of the drawer's bottom edge before backing off: level with it,
        # the ramp's friction dragged a blue bin 11 mm back out of the port (found in sim)
        m.move({"z": place.floor_z - r.drop_on_pick}, "fine")
        m.move({"y": r.travel_y, "h": self.h_engage(s)})

    def _park(self, port_id: str):
        """Wait away from the port so people can reach it."""
        p = self.layout.port_slot(port_id)
        side = 1 if p.x > self.layout.width / 2 else -1
        self._say("Waiting (drawer is at the workbench)")
        self.m.move({"x": p.x - side * self.r.park_distance, "z": p.floor_z})

    # ---- public sequences ----------------------------------------------------------------
    def deliver(self, slot_id: str, port_id: str | None = None) -> Report:
        s = self.layout.slot(slot_id)
        if self.where_is(s.id):
            raise RuntimeError(f"{s.id} is already at port {self.where_is(s.id)}")
        if port_id is None:
            port_id = next((p for p, v in self.port_contents.items() if v is None), None)
            if port_id is None:
                raise PortFull("all port slots are full - put a drawer back first")
        elif self.port_contents[port_id] is not None:
            raise PortFull(f"port {port_id} holds {self.port_contents[port_id]}")
        rep = Report(s.id, port=port_id)
        self.m.prepare_slot(s)
        self._phase(rep, "pull", lambda: self._pull(s, self.home(s)))
        self._phase(rep, "deliver", lambda: self._push(s, self.port_place(port_id)))
        self.port_contents[port_id] = s.id
        self._phase(rep, "park", lambda: self._park(port_id))
        self._say(f"{s.id} is ready at port {port_id}")
        return rep

    def give_back(self, slot_id: str, report: Report | None = None) -> Report:
        s = self.layout.slot(slot_id)
        port_id = self.where_is(s.id)
        if port_id is None:
            raise RuntimeError(f"{s.id} is not at the port")
        rep = report or Report(s.id, port=port_id)
        self._phase(rep, "collect", lambda: self._pull(s, self.port_place(port_id)))
        self.port_contents[port_id] = None
        self._phase(rep, "return", lambda: self._push(s, self.home(s)))
        rep.seat_error = self.m.release_slot(s)
        self._say(f"{s.id} is back home")
        if rep.seat_error is not None and rep.seat_error > self.r.seat_tolerance:
            raise RuntimeError(f"{s.id} not seated: {rep.seat_error * 1000:.1f} mm from home")
        return rep

    def round_trip(self, slot_id: str, hold: float = 1.0) -> Report:
        """Deliver, wait `hold` seconds (a person takes a part), put back."""
        rep = self.deliver(slot_id)
        self._phase(rep, "at bench", lambda: self.m.dwell(hold))
        return self.give_back(slot_id, rep)
