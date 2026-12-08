# Stacker v2: STATE

- **Status:** rev 2 model built, mounted, collision-swept, rigid-body drawer passes, final stills and a cycle video rendered (`renders/final/`). Committed on branch `labsorter` (video frames not committed: 1.5 GB, gitignored).
- **Next action:** Kaszti reviews `docs/Dokumentacio.md` (Hungarian: how it works, 8 blueprint drawings in `docs/img/`, full parts list with links) and its section 7 open items: controller choice, Y motor vs CL42T, hatch lead screw too slow, Z counterweight 3.5 kg vs 5-7 kg.
- **Blocker:** none. Open design item: a cable or slip ring to the rotating head.
- **Last touched:** 2026-12-08 (docs added: `scripts/blueprint.py` renders, about 26 min; `scripts/annotate.py` labels them with Pillow)

## Later
- Blueprint touch-ups: H is missing the counterweight and column (wrong object names in blueprint.py H focus: `Counterweight_Steel_15x190_3.5kg`, `Column_40160`), so the ropes hang free; G shows floating corner brackets (their profiles are hidden); F label leaders are crowded; in B the "X hajtótengely" label is clipped by the dimension text; D shows one small part floating because its hidden parent is not drawn.
- Drawer material pass (clear PC reads black), running belt teeth, cable chains in the electrics.
- A second cycle for an L-wall drawer (anim.py `--bin L_...`); the code supports it but it hasn't been run.
