---
type: decision
id: D-032
status: accepted
date: 2026-12-14
decided_by:
  - kaszti
  - viktor
tier: 1
supersedes: "[[D-030 Footstep-id tells the walking pace]]"
---
# D-032 Pace cadence ignores double hits and the stopping step

**Decision:** `footstep-id` keeps the `pace` output of [[D-030 Footstep-id tells the walking pace]]: `slow`, `normal` or `fast`, one per walk, from the cadence against the walker's own normal cadence (the pooled one for `unknown`), with margins fitted on labelled walks. Only the **cadence** changes:

    Cadence (steps per minute) of a walk with step times t[0..n-1] in seconds:
        n < 3                      -> no cadence
        sort t; d = the n - 1 intervals; drop every d < 0.35 s (double hits)
        nothing left               -> no cadence
        cadence = 60 / mean of the two shortest remaining intervals (the one, if only one is left)

D-030's median interval is replaced. Everything else in D-030 stands: at least 3 steps, the pace rule and its strict limits, `fit_pace_model`, and names only from a name list kept outside git. The vectors become `ml/tests/vectors/walk_v2.json` (`walk_v1.json` stays for the firmware work in progress until Viktor switches).

**Why:** On the 2026-12-14 passes ([[EXP-007 Day-1 footprint on our floor]]) the first interval of a pass is the real step period: about 0.70 s normal, 0.55 s fast, 0.95–1.2 s slow. Two things pull the median away from it:
- **The stopping step:** the last interval is about 1.1 s in most passes, as the walker slows at the end of the line.
- **Double hits:** 0.3–0.4 s pairs from heel and toe, or a scuff.

On leave-one-round-out, pace was right for **57 %** of 116 walks with the median and **73 %** with this rule (chance 33 %). Short walks past the device (3–5 steps) are exactly where the median has no room. The shortest intervals are the walker's own rhythm. A missed step only makes an interval longer, so it is never chosen.

**Rejected alternatives:**
- **Median of the intervals ≥ 0.35 s:** 63 %; the stopping step still pulls it.
- **The shortest interval alone:** 71 %; one early foot sets the pace.
- **The period that best explains all intervals as whole multiples:** 51 %; it locks on the stride (two steps).
- **Pace from the step spectrum:** as in D-030, the cadence measures pace directly.

**What it can't fix:** the labels themselves. P2's "normal" in R6 was as fast as P2's "fast" in R8. A target is still set by Kaszti or Viktor after day 2.

**Affects:** `ml/src/rezonating_ml/walk.py` (`cadence_spm`, vectors `walk_v2.json`), the Lab's Locate page (shows it), the firmware twin of the walk rules (later), [[footstep-id]]. Flip `status` to `accepted` and fill `decided_by` in Obsidian.
