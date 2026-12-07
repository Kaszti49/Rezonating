---
type: project
budget_eur: 500
year: 1
start: 2026-10-01
end: 2027-06-30
cssclasses: [rz-wide]
---
# Charter

**Rezonating turns floors, walls and machines into sensors.** One vibration-sensing node with swappable heads; software packs decide what it detects. No cameras, no microphones.

## Year 1 goal
One indoor node that detects **falls** from floor vibration, recognises **who is walking** with the same hardware, and proves a **second head type** with the appliance pack.

## Success at the end of Year 1
| Pack | Target |
| --- | --- |
| [[fall]] | ≥ 95% of dummy falls caught, < 1 false alarm per week |
| [[footstep-id]] | ≥ 85% correct with 3 people on our own floor, scored per walk (one answer per pass from all its steps; the per-step accuracy is reported too, set 2026-12-07); also tells where a step came from (side, a front/back-mirrored bearing, a distance band); target not set yet ([[D-027 Footstep-id tells the side of a step]], proposed) |
| [[appliance]] | Flags an induced imbalance in 9 of 10 runs |

Order: footstep-id first, then fall, then appliance ([[D-026 Year 1 order footstep-id first]], proposed; it replaces [[D-023 Year 1 order fall first]]). First goal: recognise 1 of 3 people with ≥ 85 % accuracy per walk.

## Not in Year 1
Field node, LoRa, battery and solar, hive, barn, rodents, tap surface, own app. They stay in the idea list until Year 1 results are in ([[D-010 Plan Year 1 only]]).

## Budget
€500 for Year 1 hardware, paid by the company. The dashboard tracks it from the part and order notes. Change `budget_eur` above if it changes.

## Links
- [[Master plan]] · [[Roadmap]] · [[Team]] · [[Vault rules]]
