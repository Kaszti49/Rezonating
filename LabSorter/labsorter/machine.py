"""The interface the fetch logic talks to. The simulator and the real machine implement it,
so the same fetch code drives both.

Axes (metres, world frame, see layout.py):
  x  tool centre along the wall
  z  top surface of the tray
  y  front edge of the tray (0 = cabinet face, negative = towards the room)
  h  hook pin distance behind the tray front edge
  p  hook pin height (0 = down, pin_travel = up)
"""
from __future__ import annotations

from abc import ABC, abstractmethod

AXES = ("x", "z", "y", "h", "p")


class MotionError(RuntimeError):
    """An axis could not reach its target (stall, collision, blocked pin...)."""


class Machine(ABC):
    def __init__(self, layout):
        self.layout = layout
        self.robot = layout.robot

    @abstractmethod
    def move(self, target: dict, profile: str = "travel") -> None:
        """Coordinated move of the given axes; blocks until finished."""

    @abstractmethod
    def position(self) -> dict:
        ...

    @abstractmethod
    def time(self) -> float:
        """Machine clock in seconds (simulated time in the simulator)."""

    def pin(self, up: bool) -> None:
        self.move({"p": self.robot.pin_travel if up else 0.0}, "travel")

    def dwell(self, seconds: float) -> None:
        ...

    def wait_for_user(self, timeout: float) -> None:
        """Hold the presented drawer until the person confirms (button) or timeout."""
        self.dwell(timeout)

    # Hooks the simulator needs; no-ops on real hardware.
    def prepare_slot(self, slot) -> None:
        pass

    def release_slot(self, slot):
        """Called after a drawer was pushed back. The simulator returns the seating error (m)."""
        return None

    def home_position(self) -> dict:
        r = self.robot
        return {"x": r.x_min + 0.05, "z": self.layout.mount_z, "y": r.travel_y,
                "h": self.robot.pin_size, "p": 0.0}
