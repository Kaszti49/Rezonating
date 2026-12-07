---
type: decision
id: D-029
status: accepted
date: 2026-12-07
decided_by:
  - kaszti
  - viktor
tier: 1
supersedes: "[[D-026 Year 1 order footstep-id first]]"
---
# D-029 Footstep-id knows Kaszti and Viktor, others are unknown

**Decision:** The first goal of `footstep-id` changes from "which of 3 people" to **"is this Kaszti, Viktor, or someone else"**. The device is trained on two enrolled walkers, the two team members (pseudonyms P1 and P2; which is which stays in the private name list). Every other walker must come out as `unknown`. Other people are recorded only to test that strangers are rejected; they are never trained as named people.

**Target, per walk** (one answer per pass past the device, from all its steps; per-step numbers reported next to them), on our own floor, trained on one day and tested on another:
- **≥ 85 %** of Kaszti's and Viktor's walks get the right name.
- **≥ 85 %** of strangers' walks come out `unknown`. The strangers are people the model never trained on, at least 3 different people.

**Scope of the first version:** one walker at a time. It recognises the person walking past the device (on the 1 m line) while the others stand still or are farther away (beyond about 3 m). Telling apart several people walking at the same moment is a later goal.

The Year 1 order is unchanged from D-026: `footstep-id` first, then `fall`, then `appliance`. The side, bearing and distance band of [[D-027 Footstep-id tells the side of a step]] stay as they are.

**Why:** Kaszti on 2026-12-07: the device has to tell him and Viktor apart from everyone else, for example at a competition with 5–10 people close by. He chose in chat: "Kaszti, Viktor, unknown"; "Both ≥ 85 %"; "Yes, one walker at a time". Recognising people the model has never heard is an open-set problem. The papers handle it by refusing low-confidence answers: FootprintID rose from 67 % to 90 % by refusing the unsure half, and Stanford's open-world model reached 88.4 % newcomer detection ([[Footstep person ID methods]]). A reject threshold set on known people's walks and checked on strangers' walks fits that.

**Rejected alternatives:**
- **Three named people** (the D-026 goal): not what the device is for.
- **Train an "everyone else" class from a few strangers:** the next stranger walks differently from all of them; a confidence threshold generalises better. Strangers stay test data.
- **Work in a crowd from the start:** steps of people walking at once mix in the two geophones next to each other; separating them needs sensors far apart and is research, not Year 1's first step.

**Affects:** [[Charter]] (footstep-id target, first-goal line), [[Roadmap]], [[footstep-id]] (target), `packs/footstep-id/pack.json` (`labels`: P1, P2, unknown), `docs/protocols/walk-pass-v2` (two enrolled walkers) and a new `docs/protocols/stranger-pass-v1`, [[First walk-pass recording session]], the scoring in `ml/` (reject threshold, stranger walks). Flip `status` to `accepted` and fill `decided_by` in Obsidian.
