---
type: decision
id: D-034
status: proposed
date: 2026-12-15
decided_by: []
tier: 1
supersedes: "[[D-027 Footstep-id tells the side of a step]]"
---
# D-034 Rezon is one product with one geophone

**Decision:** **Rezonating** is the brand. **Rezon** is its first product: one round device with **one SM-24 geophone** that (1) detects falls and tells them apart from dropped objects and (2) recognises Kaszti and Viktor, everyone else is `unknown` ([[D-029 Footstep-id knows Kaszti and Viktor, others are unknown]]). Rezon doesn't say where a step came from: the side, bearing and distance outputs of D-027 are dropped. It is always plugged in (no battery), has a light, an "I'm OK" button, and raises the alarm with a phone notification and a phone call over Wi-Fi.

The `appliance` pack is not part of Rezon. It may become a separate product; for now the work is on Rezon only.

**Why:** Kaszti on 2026-12-15: "we are going to use only one geophone and we will not do localization for Rezon maybe in a different project", and "We focus on Rezon now!". In chat he chose the geophone under the board on a plug, the button, the light, and the call over Wi-Fi. One geophone makes the device smaller and cheaper, and the fall and person models can use a single channel. Left/right worked only near the device and bearing not at all ([[EXP-002 Locate page first real floor run]], [[EXP-003 Eight spots round 1]]).

**What it costs:**
- With one geophone, localization can't be added later in software.
- The call needs the internet and power. With either one down, there is no alarm.
- The models have to be scored on one channel. Today's recordings have two, so they can be reused.

**Rejected alternatives:** two geophones for left/right (bigger, weak results); a SIM modem on the board (bigger, needs a SIM plan); swappable heads on Rezon (D-002 stays an idea for other products).

**Affects:** [[Charter]], [[Roadmap]], [[Master plan]], [[footstep-id]], [[appliance]], `CLAUDE.md` (product description and scope), [[D-002 One node with swappable heads and packs]], the Lab's Locate page (no longer a product feature). Flip `status` to `accepted` and fill `decided_by` in Obsidian.
