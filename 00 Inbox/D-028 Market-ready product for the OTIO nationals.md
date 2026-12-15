---
type: inbox
created: 2026-11-30
---
> [!info] Superseded 2026-12-15
> Proposed on desktop-db0e1qv on 2026-11-30 but never pushed. Its number clashed with the accepted [[D-028 Footstep features v2 in 5 Hz bands]], and the goal it set is now in [[D-034 Rezon is one product with one geophone]] and [[D-036 Footstep-id works on any floor and in a crowd of five]]. Kaszti: the GitHub version is the correct one. Kept here only as a record.
# D-028 Market-ready product for the OTIO nationals

**Decision:** The goal for the OTIO nationals (around May 2027, exact date not known yet) is a finished product that could in theory be launched on the market:
1. **Functions:** person ID and fall detection, combined in one integrated system on one node.
2. **Hardware:** our own finished PCB and a finished case.
3. **Software:** the Lab, and a proper website (its purpose and content are not set yet).
4. **Appliance** is a stretch goal, as a second product, only if things go well.

The Year 1 pack targets and the order of [[D-026 Year 1 order footstep-id first]] don't change. Side, bearing and distance stay as in [[D-027 Footstep-id tells the side of a step]]. The [[Roadmap]] stays as it is for now (Kaszti, 2026-11-30).

**Why:** The team came 2nd at the OTIO regional in Veszprém on 2026-11-30 and goes on to the nationals. Kaszti expects very strong projects there, set this goal the same day and confirmed it in chat ("Yes, update the notes"; "PersonID, Fall detection with a combined integrated system. if things go well the appliance as a 2nd product!").

**What limits it:**
- **Time:** 43 Monday/Tuesday work days from 2026-12-01 to 2027-04-27, holidays not taken out.
- **Measured results:** person ID has no accuracy result yet. The fall detector has one stage test ([[EXP-001 Hackathon fall detector on stage]]) and its port to the node waits.
- **PCB:** the Roadmap has only a head-port PCB (2027-01-05 to 2027-02-15). Claude's estimate, needs checking: two board rounds of 3–5 weeks each, so the first order goes out by early February and the function list and ADC are fixed in January.
- **Budget:** the Charter's €500 for Year 1 hardware is not checked against two board rounds and final cases.

**Rejected alternatives:** Steps, side and fall only, with person ID as a bonus (Claude's recommendation; Kaszti wants person ID in). All three packs required (appliance is still an idea and needs a second head type).

**Affects:** [[Charter]], [[Master plan]], [[appliance]]. Still open: PCB work and dates, website scope, budget, the Roadmap. Flip `status` to `accepted` and fill `decided_by` in Obsidian.
