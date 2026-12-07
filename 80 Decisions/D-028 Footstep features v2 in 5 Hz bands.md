---
type: decision
id: D-028
status: accepted
date: 2026-12-07
decided_by:
  - kaszti
  - viktor
tier: 1
supersedes:
---
# D-028 Footstep features v2 in 5 Hz bands

**Decision:** The `footstep-id` pack switches its feature set from `footstep_v1` to a new shared set **`footstep_v2`**: the Stanford footstep features, one number per 5 Hz band from 0 to 200 Hz.

For each step window (the same events and the same −100…+400 ms windows as now, 500 samples at 1 kSPS):
1. Zero-pad the window to N_FFT = 1024 (radix-2, so the firmware can use its standard FFT), rectangular window, as in `footstep_v1`.
2. Amplitude spectrum |X[k]|, k = 0…512.
3. **40 bands**, b = 0…39, covering 5b to 5b + 5 Hz: bins `ceil(5b · N_FFT / fs) ≤ k < ceil(5(b + 1) · N_FFT / fs)` (the same bin rule as `footstep_v1`). Each band's value is the mean amplitude of its bins.
4. Features 0–39: each band's mean divided by the sum of the 40 means (0 when the sum is 0). Feature 40: the natural log of that sum (+ 1e-12). **41 float32 values.**

`footstep_v1` stays in the code for comparison; the pack's `features` becomes `footstep_v2`. The test vectors `ml/tests/vectors/footstep_v2.json` are written with the code. The firmware twin follows when `firmware/components/features` is built, as for `footstep_v1`.

**Why:** Kaszti asked on 2026-12-07 to add the 5 Hz band features "how Stanford have done it". In [[EXP-006 FootprintID baseline]] the same steps, split and RBF SVM gave **71–73 % per step with these bands against 49–54 % with `footstep_v1`** (10 people, sensors 1 and 5). The same held with logistic regression (48–60 % against 32–41 %). Stanford uses the mean amplitude per 5 Hz band, 0–200 Hz, and found 90 % of the footstep signal below 200 Hz ([[Open-world person ID paper]]). Dividing by the sum takes out the overall loudness, which depends mostly on how far the step was (FootprintID also normalises), and the log of the sum keeps it as one separate feature. The absolute EXP-006 numbers are inflated by a session leak in that dataset; the comparison between the feature sets is fair because both sets saw the same leak.

**Rejected alternatives:**
- **Keep `footstep_v1`:** worse on every model and sensor in EXP-006.
- **N_FFT = 1000** (exact 1 Hz bins): no radix-2 FFT on the ESP32-S3; the ceil bin rule gives bands within one bin of 5 Hz.
- **Raw band amplitudes without dividing by the sum** (as Stanford feeds them to its transform): loudness then dominates, and loudness mostly says how far the step was.
- **Stanford's full method** (Fisher transform + Dirichlet-process model): a later step for the model, not for the features; it needs our own data first.
- **10 Hz bands** (ReVibe): coarser; Stanford's person-ID papers use 5 Hz.

**Affects:** `ml/src/rezonating_ml/features.py` (new `footstep_v2`, Tier 1), its test vectors, `ml/src/rezonating_ml/pipeline.py` (accept `footstep_v2`), `ml/src/rezonating_ml/baseline.py` (feature width), `packs/footstep-id/pack.json` (`features`), [[footstep-id]] (method line), firmware `components/features` (later, same definition). Flip `status` to `accepted` and fill `decided_by` in Obsidian.
