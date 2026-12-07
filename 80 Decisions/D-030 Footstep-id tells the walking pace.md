---
type: decision
id: D-030
status: accepted
date: 2026-12-07
decided_by:
  - kaszti
  - viktor
tier: 1
supersedes:
---
# D-030 Footstep-id tells the walking pace

**Decision:** `footstep-id` gets a new output, **`pace`**: `slow`, `normal` or `fast`, one per walk, next to who walked. The Lab shows the two together, for example "Kaszti · fast walk". Names are shown only from a name list kept on each machine, outside git; the repository holds pseudonyms only.

**How:**
- **Cadence:** steps per minute from the times between the walk's consecutive steps (median interval), at least 3 steps per walk, else no pace.
- **Known walker:** compared with that person's own normal cadence from their labelled `normal` walks: more than a margin slower is `slow`, more than a margin faster is `fast`. The margin is set on the labelled slow and fast walks of `walk-pass-v2` from one day and checked on another day.
- **Unknown walker:** the same rule against everyone's normal cadence pooled.
- **Score:** pace correct per walk against the protocol's `pace` labels. Target not set; Kaszti or Viktor set it after the first two office days.

**Why:** Kaszti asked for it on 2026-12-07 ("Kaszti: slow walk, Kaszti: normal walk, Kaszti: fast walk") and confirmed it in chat: "the slow/normal/fast walks will need to be shown rendered as an output". Cadence comes from the step times, which the trigger already gives, so it needs no new sensor and no learning beyond two limits per person. In [[EXP-006 FootprintID baseline]] the metronome paces differed by about 8 steps per minute per level (95–142 for men), so neighbouring paces are close and per-person limits matter.

**Rejected alternatives:**
- **A classifier on the step spectrum for pace:** the cadence measures pace directly; the spectrum also changes with the person and the spot.
- **Fixed limits for everyone:** one person's normal is another's slow.
- **Walking speed in m/s:** needs step length, which two geophones next to each other can't measure.

**Affects:** [[Charter]] (footstep-id line), [[Roadmap]], [[footstep-id]] (outputs), `packs/footstep-id/pack.json` (`outputs`: `pace`), shared code in `ml/` (cadence and pace rule, with test vectors; Tier 1, firmware twin later), the Lab's Locate and Home pages (show pace with the person). Flip `status` to `accepted` and fill `decided_by` in Obsidian.
