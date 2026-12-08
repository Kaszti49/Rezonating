"""Coordinated straight-line moves with a trapezoidal velocity profile.

All axes start and stop together (like a G1 move). The same planner feeds the
simulator; on the real machine FluidNC does its own planning from the G-code.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Move:
    start: dict
    end: dict
    duration: float
    t_acc: float      # time spent accelerating (= decelerating)
    v: float          # peak speed of the path parameter s in [0, 1]
    a: float

    def s(self, t: float) -> float:
        if self.duration <= 0 or t >= self.duration:
            return 1.0
        if t <= 0:
            return 0.0
        if t < self.t_acc:
            return 0.5 * self.a * t * t
        t_dec = self.duration - self.t_acc
        if t <= t_dec:
            return 0.5 * self.a * self.t_acc ** 2 + self.v * (t - self.t_acc)
        r = self.duration - t
        return 1.0 - 0.5 * self.a * r * r

    def sample(self, t: float) -> dict:
        s = self.s(t)
        return {k: self.start[k] + (self.end[k] - self.start[k]) * s for k in self.end}


def plan(start: dict, end: dict, limits: dict, scale=1.0) -> Move:
    """limits: axis -> (max speed, max accel). Only axes in `end` move.
    scale: one factor for speed and acceleration, or a (speed, acceleration) pair."""
    vscale, ascale = scale if isinstance(scale, (tuple, list)) else (scale, scale)
    full_end = {k: end.get(k, start[k]) for k in start}
    vmax, amax = math.inf, math.inf
    for k, target in end.items():
        d = abs(target - start[k])
        if d < 1e-12:
            continue
        v, a = limits[k]
        vmax = min(vmax, v * vscale / d)
        amax = min(amax, a * ascale / d)
    if vmax == math.inf:
        return Move(dict(start), full_end, 0.0, 0.0, 0.0, 0.0)
    t_acc = vmax / amax
    if amax * t_acc * t_acc >= 1.0:          # never reaches full speed: triangle profile
        t_acc = math.sqrt(1.0 / amax)
        vmax = amax * t_acc
        duration = 2 * t_acc
    else:
        duration = 2 * t_acc + (1.0 - amax * t_acc * t_acc) / vmax
    return Move(dict(start), full_end, duration, t_acc, vmax, amax)
