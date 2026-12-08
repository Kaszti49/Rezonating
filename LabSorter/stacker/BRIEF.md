# Stacker v2: design brief (Kardex-inspired automated part store)

Status: rev 2 built and checked 2026-12-08. Replaces the shelf-robot concept in ../ (do not reuse ../References shelf photos or ../config).
Sketch: ../References/Reference01.png (top view: two shelf rows, machine on a rail between them; side view: column between
top and bottom rail, carriage on the column, head rotates).

## Decided (Kaszti, 2026-12-08)
- Enclosed, floor-standing box, outer ~2000 L x 900 W x 2000 H mm.
- Two storage walls along the long sides, facing each other; the machine runs in the aisle between them.
- Containers: uniform clear-front bins with a label slot, one size. Clean look, not chunky open-front bins.
- One hatch in one short end wall, ~1000 mm above the floor: exit and entrance in one.
- Machine: column moves along X (top + bottom rail), carriage moves up/down the column (Z), head on a slewing bearing
  rotates (theta) to face either wall or the hatch, a telescopic/pull stage reaches into the bin slot (Y).
- Frame: standard slotted aluminium extrusion (T-slot / V-slot), assumed 40-series slot 8 until told otherwise.
- Motors: strong option, our pick (closed-loop NEMA 23 class), sized with a margin.
- Every component is a real, buyable product (Asian suppliers preferred), modelled to its datasheet dimensions.
- Blender: photoreal (Cycles, photo-based PBR textures, not painted), animated full cycle at real axis speeds,
  plus rigid-body physics for the bin on the head.

## Geometry budget (checked before modelling)
- Aisle = 900 - 2 x frame - 2 x (bin depth + shelf back). The head turning with a bin on it sweeps a circle of
  diameter ~ diagonal(bin + head plate): it must clear both bin fronts with >= 20 mm each side.
- Z travel ~1800 mm, X travel ~1800 mm, rotation range 270 deg (left wall, hatch, right wall), Y reach = bin depth + margin.

## Order of work
1. Research and BOM (BOM.md): every part with supplier, part number, dimensions, price, link.
2. Layout calc: bin count, aisle, sweep circle, axis loads and motor torque check (layout.py prints the numbers).
3. Blockout in Blender at real sizes; clearance check; show Kaszti.
4. Detail each product to its drawing; PBR materials from CC0 photo textures (ambientCG / Poly Haven).
5. Animation of one full cycle (fetch -> hatch -> return), then rigid-body bin; renders and video.
Every step: render front / side / three-quarter, compare with this brief, fix the worst thing, show Kaszti.

## Build state (2026-12-08)

Pipeline (from `scripts/`, Blender 5.1, always `--factory-startup`):
`python layout.py` → `build.py` → `audit.py -- --overlap` → `anim.py` → `sweep.py -- --step 2` → `physics.py` → `render.py -- stills` / `-- video`.

| Check | Result |
| --- | --- |
| layout.py | all PASS (head turn clearance 38.4 mm each side, Z torque SF 1.42, strip sag 0.26 mm, Y stroke clear of the opposite wall) |
| audit.py mount | 1958 of 1958 parts bolted to a named parent within tolerance, 0 fail |
| audit.py overlap | 0 interfering pairs (0.2 mm inset) |
| sweep.py, every 2nd frame of 1165 | 0 colliding pairs, every moving group against the static machine and each other |
| physics.py (Bullet, 60 substeps) | drawer within 1.45 mm of the keyframed path for the whole cycle, PASS (< 5 mm); the 1.3 mm is real pin play in the 8 mm clip gap |

## Design calls made during the build (Claude; Kaszti to review)
- **Three pins on the finger** (−109, 0, +109 mm), hinged about Y as 4 × 5 × 18 mm steel flaps on N20 gearmotors. A two-pin hand-over needed a 175 mm stroke that hit the opposite wall; three pins keep the stroke to −58 … +77 mm.
- **Hatch: drawer presented flush** with the outer panel, clip 14 mm proud to pull. Bottom hatch rail lowered 11 mm so the Y stage passes over it; sill screws countersunk.
- **Y pinion 15T m1** at head-x 22.5 (the first one hit the MGN12H block).
- **No cable to the rotating head is modelled.** Theta is ±90°, so a short service loop or a 6-wire slip ring is needed: open item.
- **Belts are static meshes** (pulleys spin, belt teeth don't run). Fine for stills, visible in close-up video.
- **Physics colliders** are box proxies of the ledges and the strip. The real triangle meshes made the drawer snag on internal edges. The finger isn't a collider: it runs 2 mm under the drawer.

## Known look issues (next pass)
- The clear-front drawers read as black mirror boxes: the transmission shader with dark interiors. Needs a lighter interior or a frosted PC.
- Concrete floor and grey backdrop are placeholders; no cable chains are modelled inside the electrics.
