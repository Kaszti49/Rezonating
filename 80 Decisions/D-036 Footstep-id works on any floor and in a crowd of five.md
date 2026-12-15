---
type: decision
id: D-036
status: proposed
date: 2026-12-15
decided_by: []
tier: 1
supersedes:
---
# D-036 Footstep-id works on any floor and in a crowd of five

**Decision:** The official final goal of `footstep-id` on Rezon, with **one geophone**: recognise Kaszti and Viktor **on any floor**, also when **at least five people walk at the same time**, by picking their steps out of the others'.

[[D-029 Footstep-id knows Kaszti and Viktor, others are unknown]] stays as the first step: it already calls several walkers at once "a later goal". The way there, each step tested before the next one:

| Step | What has to work |
| --- | --- |
| 1 | One walker at a time, our floor, trained on one day and tested on another, strangers `unknown` (D-029, ≥ 85 % for both) |
| 2 | One walker at a time on other floors |
| 3 | Two people at once |
| 4 | Three people at once |
| 5 | Five people at once, on any floor |

**Proposed by Claude, not yet chosen by a person:** in a crowd the device answers "Kaszti is here" or "Viktor is here" over a stretch of walking, not a name for every step.

**Open, for Kaszti and Viktor:**
- May a new floor need a short training walk, or must it work with none?
- The accuracy that counts as reached in steps 2 to 5.
- Whether any of steps 2 to 5 belongs to Year 1. The Roadmap dates are unchanged until then.

**Why:** Kaszti on 2026-12-15: "we will only use one geophone and that be able to identify us anytime on any floor in a 5 person crowd at least", and, asked which crowd: "Five people walking at the same time and it filters out your step ID and yes any floor is official goal".

**What we know about the risk:**
- **Crowd:** in a simulation the score for "is the known walker among them" falls from 0.93–0.99 with one walker to 0.63–0.81 with five (0.5 is guessing), with the easiest possible crowd ([[EXP-010 Known walker in a simulated crowd]]). The closest paper reports 100, 93 and 73 % for 2, 3 and 4 people in simulation and nothing for five ([[Concurrent walkers paper]]). **Step 5 may turn out to be impossible with one geophone.**
- **Any floor:** untested by us. Published work carried a model to another floor with F1 0.9, with 4 people and 4 sensors ([[ReVibe dataset]]).

**Rejected alternatives:**
- **Five people present, one walking at a time** (Claude's suggestion): not what Kaszti wants.
- **More geophones or several devices in a room:** against [[D-034 Rezon is one product with one geophone]]. It stays the fallback if step 3 or 4 fails.

**Affects:** [[Charter]], [[Roadmap]], [[Master plan]] (risks), [[footstep-id]]; later a recording protocol for groups and the model in `ml/`. Flip `status` to `accepted` and fill `decided_by` in Obsidian.
