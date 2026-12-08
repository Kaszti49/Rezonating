# What to measure on the real shelf

Most numbers in `config/shelf_current.yaml` are estimates from `References/Shelf.jpg`.
The simulation showed that the robot needs about **±1 mm in height** (with the tray ramp, see
`results/tolerance.md`), so these measurements matter. Use calipers for anything under 50 mm.
Measure **one cabinet of each type** (A = only small drawers, B = blue bins + small drawers);
if two cabinets of the same type differ, tell us.

Write the values straight into `config/shelf_current.yaml` (or send them over) and rerun
`python -m pytest tests`.

## Wall (once)

| # | What | Config key | Estimate |
|---|---|---|---|
| W1 | Floor to the underside of the lowest cabinet row | `shelf.mount_height` | 450 |
| W2 | Is the bottom of the wall level? Height at left end vs right end (laser or water level) | - | ? |
| W3 | Is the front of the wall flat? Gaps along a straight edge or a string, every 50 cm | - | ? |
| W4 | Exact width and height of each cabinet row (are there gaps between cabinets?) | `cabinet.width/height` | 300 / 413 |
| W5 | Free floor depth in front of the wall, and anything in the way (radiator, socket, bench) | `robot.rail_offset` | 350 |
| W6 | Ceiling height and what the wall is made of above the shelf (can we drill?) | - | ? |

## One cabinet of each type

| # | What | Config key | Estimate |
|---|---|---|---|
| C1 | Outer width x height x depth | `cabinet.*` | 300 x 413 x 135 |
| C2 | Outer wall thickness (side, top, bottom, back) | `cabinet.wall` | 4 |
| C3 | Thickness of the shelf a small drawer stands on | `cabinet.plate` | 2 |
| C4 | Height from one drawer's floor to the next drawer's floor (pitch) | derived | 42 |
| C5 | Number of drawers per column, number of columns, width of each column | `cabinet_types` | 4 x 8 |
| C6 | Height of the bottom wide-drawer compartment | `cabinet.bottom_height` | 66 |
| C7 | Blue bins: how many per column, column width, how far they stick out of the cabinet | `slot_kinds.bin.protrude` | 20 |
| C8 | Do the cabinets have a back panel? Are they screwed to the wall or to each other? | - | ? |

## One drawer of each kind (small, wide, blue bin)

| # | What | Config key | Estimate |
|---|---|---|---|
| D1 | Width x height x depth of the drawer itself | derived / `slot_kinds.*.depth` | 68 x 37 x 125 |
| D2 | Free gap left/right and above it in its slot | `side_gap`, `top_gap` | 1.5 / 4 |
| D3 | Does it have a stop bump? Pull force to get past it (luggage scale) | - | ? |
| D4 | Pull force to slide it when full (luggage scale or spring scale) | - | ? |
| D5 | Weight empty and with typical contents (kitchen scale) | `slot_kinds.*.mass` | 150 / 600 / 350 g |
| D6 | Shape of the front: flat? existing handle/label holder? (photo) | `handle.*` | - |
| D7 | Blue bins: are they hung on a rail or standing on a shelf? Can they slide straight out? (photo from the side) | - | ? |

## Workbench and port

| # | What | Config key | Estimate |
|---|---|---|---|
| P1 | Is the workbench at the left or right end of the shelf? Distance from the shelf end | `port.side`, `port.gap` | right, 150 |
| P2 | Bench top height (the port shelves should sit a bit above it) | `port.floor_height` | 1000 |

## Photos that would help

0. **Most important:** a white drawer pulled out to its stop, from the side, plus a close-up of
   what makes it stop (the sim currently guesses a 1 mm ridge + 1 mm tab)

1. One cabinet of each type from the front, square on, with a ruler in the picture
2. A small drawer and a blue bin pulled half out, from the side
3. The empty slot after pulling a drawer out (shows the rails/shelf inside)
