"""Scripted situations for testing the safety system in simulation."""
from __future__ import annotations


def walking_person(x: float, t_start: float, stay: float, y_stand: float = -0.42,
                   walk: float = 2.5, y_far: float = -2.0):
    """A person walks up to the shelf at `x`, stands there `stay` s (filling a drawer), leaves."""
    def path(t):
        u = t - t_start
        if u < 0 or u > 2 * walk + stay:
            return None
        if u < walk:
            k = u / walk
        elif u < walk + stay:
            k = 1.0
        else:
            k = 1.0 - (u - walk - stay) / walk
        k = k * k * (3 - 2 * k)          # ease in/out
        return (x, y_far + (y_stand - y_far) * k)
    return path
