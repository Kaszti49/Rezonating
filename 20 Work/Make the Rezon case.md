---
type: work
status: doing
owner: claude
priority: p1
area: hardware
due:
pack:
created: 2026-12-16
done:
---
# Make the Rezon case

**Goal:** a machined case for the Rezon board that can be the finished product's case.

## Done when
- [x] Parametric model fits the board's 3D model without clashes (`hardware/rezon/case/out/fit_report.txt`)
- [x] Hungarian drawing set and STEP files ready to send (`hardware/rezon/case/out/rezon-burkolat-RZ-C-revA.zip`)
- [x] Bore for the SM-24 confirmed: 25.5 mm
- [ ] Height of the SM-24 confirmed (drawn depth 32.5 mm assumes 32 mm)
- [ ] M3 insert chosen, its hole size updated
- [ ] Quote from the machinist, a person approved the order
- [ ] One sample set test-assembled with the real board
- [ ] Wi-Fi range and geophone signal checked in the closed case

## Notes
- Design choices: [[D-037 Rezon case is an aluminium base with a POM top]] (proposed). How to change a size: `hardware/rezon/case/README.md`.
- Four small metal parts are slightly inside Espressif's 15 mm antenna clearance: two M2.5 screws at 14.4 mm, two inserts at 14.6 mm. The aluminium base is at 15.6 mm.

## Log
- 2026-12-16 created. Kaszti found a machinist (milling and turning, plastic or aluminium). Seven made parts designed, fit checks OK, 11-sheet drawing set written. Nothing made or tested
- 2026-12-16 Kaszti checked the geophone bore: 25.5 mm stays. Drawing notes and ZIP updated
