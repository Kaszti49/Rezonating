"""Real-machine backend: drives a FluidNC (ESP32) controller with G-code.

Axis mapping (FluidNC config must match):
  x -> X   gantry along the wall          (closed-loop NEMA23, rack or fixed belt)
  z -> Z   vertical carriage              (NEMA23 + belt, brake or counterweight)
  y -> Y   tray approach, ~80 mm          (small stepper, belt or leadscrew)
  h -> A   hook slide along the tray      (NEMA17 + GT2 belt)
  p -> B   hook pin                       (FluidNC "RC servo" axis, 0..23 mm)

World coordinates (layout.py) are converted to machine coordinates with `origin`:
machine = (world - origin) in mm. Set origin after homing the real machine.
Until there is hardware, use DryRun to see exactly what would be sent.
"""
from __future__ import annotations

import math
import socket

from .machine import AXES, Machine
from .motion import plan

AXIS_LETTER = {"x": "X", "z": "Z", "y": "Y", "h": "A", "p": "B"}


class DryRun:
    """Records the G-code instead of sending it."""

    def __init__(self):
        self.lines: list[str] = []

    def send(self, line: str) -> str:
        self.lines.append(line)
        return "ok"


class Telnet:
    """FluidNC over WiFi (telnet, port 23)."""

    def __init__(self, host: str, port: int = 23, timeout: float = 60.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.buf = b""

    def send(self, line: str) -> str:
        self.sock.sendall((line + "\n").encode())
        while True:
            while b"\n" not in self.buf:
                self.buf += self.sock.recv(1024)
            raw, self.buf = self.buf.split(b"\n", 1)
            reply = raw.decode(errors="replace").strip()
            if reply == "ok" or reply.startswith("error") or reply.startswith("ALARM"):
                if reply != "ok":
                    raise RuntimeError(f"FluidNC: {reply} (after {line!r})")
                return reply


class Serial:
    """FluidNC over USB. Needs `pip install pyserial`."""

    def __init__(self, port: str, baud: int = 115200):
        import serial  # lazy: only needed with real hardware
        self.ser = serial.Serial(port, baud, timeout=60)

    def send(self, line: str) -> str:
        self.ser.write((line + "\n").encode())
        while True:
            reply = self.ser.readline().decode(errors="replace").strip()
            if reply == "ok":
                return reply
            if reply.startswith("error") or reply.startswith("ALARM"):
                raise RuntimeError(f"FluidNC: {reply} (after {line!r})")


class GcodeMachine(Machine):
    def __init__(self, layout, transport=None, origin: dict | None = None):
        super().__init__(layout)
        self.t = transport or DryRun()
        self.origin = {a: 0.0 for a in AXES}
        self.origin.update(origin or {})
        self._pos = self.home_position()
        self._clock = 0.0
        for line in ("G21", "G90", "G94"):     # mm, absolute, feed per minute
            self.t.send(line)

    def time(self) -> float:
        """Estimated machine time (from the same planner the simulator uses)."""
        return self._clock

    def position(self) -> dict:
        return dict(self._pos)

    def move(self, target: dict, profile: str = "travel") -> None:
        scale = self.robot.profiles[profile]
        mv = plan(self._pos, target, self.robot.axes, scale)
        deltas = {a: abs(target[a] - self._pos[a]) for a in target}
        length = math.sqrt(sum(d * d for d in deltas.values()))
        if length < 1e-9:
            return
        # feed = vector speed at which the slowest moving axis is at its own limit
        feed = min(self.robot.axes[a][0] * scale[0] * length / d for a, d in deltas.items() if d > 1e-9)
        words = " ".join(f"{AXIS_LETTER[a]}{(v - self.origin[a]) * 1000:.3f}" for a, v in target.items())
        self.t.send(f"G1 {words} F{feed * 60000:.0f}")
        self._pos.update(target)
        self._clock += mv.duration

    def dwell(self, seconds: float) -> None:
        self.t.send(f"G4 P{seconds:.2f}")
        self._clock += seconds

    def home(self) -> None:
        self.t.send("$H")
        self._pos = self.home_position()
