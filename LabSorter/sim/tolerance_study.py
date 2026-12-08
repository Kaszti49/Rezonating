"""How precisely must the real robot be lined up with the shelf?

Runs fetch + put-back with a deliberate calibration error on one axis at a time and
reports what still works. Output: results/tolerance.md

    .venv\\Scripts\\python sim\\tolerance_study.py [--config config/shelf_current.yaml]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from labsorter.fetch import Fetcher          # noqa: E402
from labsorter.layout import build_layout    # noqa: E402
from labsorter.sim import SimMachine         # noqa: E402

ERRORS_MM = {
    "x": [-16, -12, -8, 8, 12, 16],
    "z": [-3, -2, -1.5, -1, 1, 1.5, 2, 3],
    "y": [-4, -2, 0.5, 1.5],
}
TARGETS = ["C03R2-B4", "C06R1-A2"]   # a small drawer and a blue bin


def run(layout, axis, err_mm):
    sim = SimMachine(layout, calibration_error={axis: err_mm / 1000.0})
    f = Fetcher(sim)
    results = []
    for sid in TARGETS:
        try:
            rep = f.round_trip(sid, hold=0.2)
            hits = {c.other_geom for c in sim.collisions}
            sim.collisions.clear()
            sim._seen_pairs.clear()
            if hits:
                results.append(f"touches {', '.join(sorted(hits))[:60]}")
            else:
                results.append(f"ok ({rep.seat_error * 1000:.1f} mm)")
        except Exception as e:  # noqa: BLE001 - we want to report every failure mode
            results.append(f"FAIL: {str(e)[:70]}")
            break
    while len(results) < len(TARGETS):
        results.append("not run")
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    args = ap.parse_args()
    layout = build_layout(args.config)
    lines = ["# Calibration tolerance study", "",
             f"Config: `{layout.cfg['_source']}`. Robot believes it is perfectly aligned; it is actually "
             "off by the given amount on one axis.", "",
             "| axis | error (mm) | " + " | ".join(TARGETS) + " |",
             "|---|---|" + "---|" * len(TARGETS)]
    for axis, errs in ERRORS_MM.items():
        for e in errs:
            res = run(layout, axis, e)
            line = f"| {axis} | {e:+} | " + " | ".join(res) + " |"
            print(line, flush=True)
            lines.append(line)
    out = ROOT / "results" / "tolerance.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
