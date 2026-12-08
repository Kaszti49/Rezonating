# LabSorter

A DIY robot for the lab's component wall: you ask for a part, the robot pulls the right
drawer out of the shelf and holds it in front of you, and puts it back when you're done.
Simulation first (MuJoCo), hardware later (ESP32 + FluidNC). The FreeCAD model is generated
from the same config.

## How it works

```
   top rail ───────────────────────────────────────────  (rails bolt on in segments:
       │                                                  a wider shelf = more rail)
   ┌───┴───┐  column moves along the wall (X)
   │       │  carriage moves up/down the column (Z)
   │  [Z]──┼──tray──▶ shelf   tray moves in/out (Y, ~80 mm)
   │       │          hook slides along under the tray (H) with a pin (P) that
   └───┬───┘          rises into the gap behind each drawer's clip-on handle
   bottom rail ────────────────────────────────────────
```

1. Someone asks for a part on a PC. The robot lines up with the drawer and pushes the tray
   against the shelf just under the drawer's floor.
2. The pin rises behind the 3D-printed clip-on handle; the hook pulls the drawer onto the tray.
   White drawers stop just before they are out: the robot lifts the tray 3.5 mm so the
   drawer gets over its stop, then pulls on. Blue bins come straight out.
3. The robot pushes the drawer into a free slot of the **port**, a small 3-slot rack next to
   the workbench. Then it parks out of the way and is free for the next request.
4. When the person clicks "Done", the robot takes the drawer from the port and pushes it home.

The whole drawer is delivered: picking single parts isn't needed. Small drawers, the wide
bottom drawers and the blue bins all use the same tool. Every drawer only needs the same
clip-on handle.

**Safety.** Distance sensors (VL53L1X-type ToF) on the column look both ways along the wall
at three heights, and sensors on the tray watch for drawers left sticking out. If something
is in the path, the robot stops 30 cm before it. It carries on 1.5 s after the path is clear,
or gives up the job after 60 s. On the real machine the sensors drive FluidNC's feed-hold
input directly, so this works even if the PC software hangs. A wired emergency stop cuts the
motor drivers. The hook can only push or pull with 30 N, so it can't hurt a hand.

## Quick start

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

.venv\Scripts\python -m labsorter info                           # shelf summary
.venv\Scripts\python -m labsorter sim C03R2-B4 C06R1-A2          # 3D viewer, real time
.venv\Scripts\python -m labsorter sim --speed 3                  # 4 random drawers, 3x speed
.venv\Scripts\python -m labsorter --config config\shelf_wide.yaml sim C14R3-A1
.venv\Scripts\python -m labsorter gcode C06R1-A2                 # G-code the real robot would get
.venv\Scripts\python -m pytest tests                             # ~2 min, all physics checks
.venv\Scripts\python sim\tolerance_study.py                      # how precise must the build be
.venv\Scripts\python sim\render_video.py                         # results\labsorter_demo.mp4
```

Viewer: drag to orbit, right-drag to pan, scroll to zoom, double-click a body to select it,
`Tab` / `Shift+Tab` toggles the side panels.

## Location IDs

`C03R2-B4` = cabinet column 3 from the left, row 2 from the bottom, drawer column B, drawer 4
from the top. `-W` is the wide bottom drawer. Rows count from the bottom and columns from the
left, so adding cabinets to the right or on top never renames anything.

## Parts list

`data/inventory.csv` has one row per location (generated with `python -m labsorter locations`;
rerun it after extending the shelf, it only adds rows). Fill in part/value/package/qty in Excel,
then `python -m labsorter find 10k 0603` or `python -m labsorter get "10k 0603" --sim`.

## Files

| Path | What |
|---|---|
| `config/shelf_current.yaml` | **The single source of truth**: shelf, drawers, handle, robot, sim settings |
| `config/shelf_wide.yaml`, `shelf_tall.yaml` | Expansion variants (14 columns / 4 rows) |
| `labsorter/layout.py` | Config to geometry (cabinets, slots, robot) |
| `labsorter/mjcf.py` | Geometry to MuJoCo model |
| `labsorter/fetch.py` | Fetch / put-back sequences (same code for sim and real) |
| `labsorter/sim.py` | MuJoCo machine (physics, collision checks, calibration-error injection) |
| `labsorter/gcode.py` | Real machine: FluidNC G-code over WiFi (telnet) or USB, plus dry run |
| `freecad/build_model.py` | Builds the shelf + robot in FreeCAD from `build/<config>.json` |
| `MEASURE.md` | What to measure on the real shelf |
| `results/tolerance.md` | Output of the tolerance study |

FreeCAD: run `python -m labsorter export` first, then execute `freecad/build_model.py` in
FreeCAD. It saves `cad/LabSorter_<config>.FCStd`. Set `LABSORTER_POSE_SLOT = "C05R2-B4"`
before running it to show the robot grabbing that drawer.
