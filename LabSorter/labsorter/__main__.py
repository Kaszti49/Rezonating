"""LabSorter command line.

  python -m labsorter info                      shelf summary
  python -m labsorter sim C03R2-B4 C06R1-A2     3D simulation of fetching these drawers
  python -m labsorter find 10k 0603             search the parts list
  python -m labsorter get "10k 0603" --sim      search, then fetch the drawer in the simulator
  python -m labsorter locations                 add all location IDs to data/inventory.csv
  python -m labsorter gcode C03R2-B4            G-code the real machine would get
  python -m labsorter export                    write build/ files (MuJoCo XML, layout JSON)

Add --config config/shelf_wide.yaml (or shelf_tall.yaml) to any command.
"""
from __future__ import annotations

import argparse
import json
import random
import sys

from . import inventory
from .config import PROJECT_ROOT
from .layout import build_layout, export_json


def _run_sim(layout, ids, speed, headless, hold):
    from .fetch import Fetcher
    from .sim import SimMachine, SimulationClosed
    sim = SimMachine(layout, viewer=not headless, speed=speed)
    f = Fetcher(sim)
    try:
        if not headless:
            sim.dwell(1.0)
        for sid in ids:
            print(f"fetching {sid} ...", flush=True)
            print("  ", f.round_trip(sid, hold=hold), flush=True)
        for c in sim.collisions:
            print(f"  COLLISION at {c.time:.2f}s: {c.robot_geom} touched {c.other_geom}")
        if not sim.collisions:
            print("no collisions")
        if not headless:
            print("done - close the viewer window to exit")
            while sim.viewer is not None and sim.viewer.is_running():
                sim.dwell(0.1)
    except SimulationClosed:
        pass
    finally:
        sim.close()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="labsorter", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None, help="shelf config YAML")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("info")
    p = sub.add_parser("sim")
    p.add_argument("ids", nargs="*", help="location IDs (default: 4 random)")
    p.add_argument("--speed", type=float, default=1.0, help="1 = real time")
    p.add_argument("--headless", action="store_true")
    p.add_argument("--hold", type=float, default=2.0, help="seconds the drawer is presented")
    p = sub.add_parser("find")
    p.add_argument("query", nargs="+")
    p = sub.add_parser("get")
    p.add_argument("query", nargs="+")
    p.add_argument("--sim", action="store_true", help="fetch it in the simulator")
    sub.add_parser("locations")
    p = sub.add_parser("gcode")
    p.add_argument("id")
    sub.add_parser("export")
    a = ap.parse_args(argv)

    layout = build_layout(a.config)

    if a.cmd == "info":
        print(json.dumps(layout.summary(), indent=2))
    elif a.cmd == "sim":
        ids = a.ids or random.sample(list(layout.slots), 4)
        _run_sim(layout, ids, a.speed, a.headless, a.hold)
    elif a.cmd in ("find", "get"):
        hits = inventory.find(" ".join(a.query))
        for r in hits:
            print(f"{r['location']:10} {r.get('part', '')} {r.get('value', '')} {r.get('package', '')} "
                  f"qty={r.get('qty', '')}  {r.get('notes', '')}")
        if not hits:
            print("nothing found")
            return 1
        if a.cmd == "get":
            if len(hits) > 1:
                print("more than one match - be more specific")
                return 1
            if not a.sim:
                print("no real machine yet - add --sim")
                return 1
            _run_sim(layout, [hits[0]["location"]], 1.0, False, 4.0)
    elif a.cmd == "locations":
        added, unknown = inventory.sync_locations(layout)
        print(f"{inventory.DEFAULT_INVENTORY}: added {added} locations"
              + (f", {unknown} rows have a location not in this shelf config" if unknown else ""))
    elif a.cmd == "gcode":
        from .fetch import Fetcher
        from .gcode import DryRun, GcodeMachine
        t = DryRun()
        f = Fetcher(GcodeMachine(layout, t))
        rep = f.round_trip(a.id, hold=5.0)
        print("\n".join(t.lines))
        print(f"; estimated {rep.total:.1f} s", file=sys.stderr)
    elif a.cmd == "export":
        from .mjcf import build_mjcf
        name = (a.config and __import__("pathlib").Path(a.config).stem) or "shelf_current"
        out = PROJECT_ROOT / "build"
        out.mkdir(exist_ok=True)
        (out / f"{name}.xml").write_text(build_mjcf(layout), encoding="utf-8")
        export_json(layout, out / f"{name}.json")
        print(f"wrote {out / (name + '.xml')} and {out / (name + '.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
