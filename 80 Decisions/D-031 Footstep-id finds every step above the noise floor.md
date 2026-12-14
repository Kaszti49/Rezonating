---
type: decision
id: D-031
status: accepted
date: 2026-12-14
decided_by:
  - kaszti
  - viktor
tier: 1
supersedes:
---
# D-031 Footstep-id finds every step above the noise floor

**Decision:** `footstep-id` finds its steps with a **noise-floor detector** instead of the pack's STA/LTA trigger. Every step window is then **anchored** by one shared rule, whatever found the step, so training, the Lab and later the node cut the same window. Both live in `rezonating_ml.footprint` (shared code, test vectors `ml/tests/vectors/footprint_v1.json`).

On the pack-rate signal (1 kSPS, after the pack's 5–400 Hz filters), both channels:
1. **Envelope:** high-pass each channel at 30 Hz (4th-order Butterworth, two biquads, causal, float32), then e[n] = sqrt(mean of h0² + h1² over the last 10 samples). The 30 Hz high-pass removes the geophone's ~10 Hz ringing after a loud step.
2. **Floor:** the 10th percentile of the 1 s medians of e (every 0.5 s) over the last 60 s.
3. **Steps:** peaks of e above max(1.5 mV, 12 × floor), at least 0.28 s apart. A peak within 0.45 s of the previous step and below 12 % of that step's peak is the step's decay, not a new step.
4. **Anchor** (for every step, also one found by another detector, such as the Lab's): the peak of e in [found − 50 ms, found + 200 ms]. The onset is the first sample after the last one below 10 % of that peak, looking back at most 120 ms. The step window is onset − 100 … onset + 400 ms (500 samples, as in `footstep_v2`).

The fixed 1.5 mV floor holds for every walker. The pack's `trigger` changes from `sta_lta` to `noise_floor` in a later pack and schema change. The firmware twin follows with the features.

**Why:** In [[EXP-007 Day-1 footprint on our floor]] the pack's STA/LTA found only 1–3 of the 4–8 steps in a pass. After a loud step its 2 s LTA stays high, and the next steps (2–10 mV, farther away) fall below 3.5×. The noise-floor detector found the steps that can be seen by eye, and it doesn't count a loud step's ringing twice. A fixed volt floor for everyone is needed because the background changes by the hour: on 2026-12-14 P1's block had twice P2's. A threshold that follows each recording would give the quieter block more of its far, weak steps, which is a distance cue and not a person cue. The anchor is relative (10 % of the step's own peak), so it works in ADC codes as well as volts and doesn't depend on which detector fired.

**Rejected alternatives:**
- **Keep STA/LTA with a shorter LTA:** it still rises with every loud step, and the walk's far steps are exactly the ones lost.
- **A per-recording threshold only (K × floor):** gives the quieter session more weak steps (above).
- **The Lab's whitened broadband detector** (`server/locate.py`) for the pack: a good live trigger, but it is display maths (D-017), and its onset is a 32 ms frame. It stays the Lab's trigger, and the anchor makes its windows match.

**Affects:** `ml/src/rezonating_ml/footprint.py` (new, Tier 1) and `footprint_v1.json`; `packs/footstep-id/pack.json` and `schemas/` (trigger type, later, asked first); firmware `components/features` (twin, later); the Lab's Locate page (anchors its steps with this rule before the person model). Flip `status` to `accepted` and fill `decided_by` in Obsidian.
