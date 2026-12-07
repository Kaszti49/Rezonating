---
type: experiment
id: EXP-006
status: done
date: 2026-12-07
owner: claude
pack: "[[footstep-id]]"
protocol:
floor: concrete hallway (public FootprintID data, not ours)
people: 10
sessions: []
metric: per-walk person-ID accuracy on public data (%)
metric_value:
result: partial
---
# EXP-006 FootprintID baseline

**Takeaway:** Our footstep-id chain works end to end on real geophone footsteps. On the public FootprintID data, the person behind a walk is named correctly far above chance. Two results matter:
- **Our features lose to Stanford's.** `footstep_v1` scores clearly below the Stanford-style features (mean FFT amplitude in 5 Hz bands, 0–200 Hz) on the same steps and split. For 10 people with an RBF SVM: **per step 54 % against 73 %** (sensor 1) and **49 % against 71 %** (sensor 5).
- **The absolute numbers are too high and must not be quoted as our accuracy.** The quietest half-second of each walk, with no step in it, still names the person 41–53 % of the time (chance is 10 %). Each person was recorded in their own stretch of time, so the background identifies them too. FootprintID has no second day, so no split here can remove that.

The honest number must come from our own floor: people **interleaved** within a session, and test walks from **another day**.

## Set-up
- Data: [[FootprintID dataset]] (Zenodo 4691144, CC BY 4.0) on the data root under `public/footprintid/`; 2000× amplifier copy (the 6000× copy runs near the 10-bit limit). Loader `rezonating_ml.footprintid`. Checked: **1000 Hz** from the metronome cadence (median 993 Hz over 315 traces; `read_data.m` wrongly says 25600). Amplifier n = 1, 2, 3 is 6000×, 4000×, 2000×. Sensors 2–4 have no data for people 7–10, so **10-person results use sensors 1 and 5 only**.
- Chain: `packs/footstep-id/pack.json` unchanged (5–400 Hz, STA/LTA 50/2000 ms ratio 3.5, windows −100…+400 ms) at 1000 Hz, decimator bypassed. 3037 traces (one walk heard by one sensor) gave 27 263 steps; median 10 steps per trace; 13 traces gave none.
- Features on the same windows: **v1** = `footstep_v1` (13); **sv5** = mean FFT amplitude in forty 5 Hz bands 0–200 Hz divided by their sum, plus the log of the sum (41). sv5 lives only in the script: it is not shared code.
- Models: logistic regression, and an RBF SVM (C = 10), both standardised. Per walk = mean log-probability over the walk's steps. Baseline = majority class.
- Split: 5-fold GroupKFold **by walk** (one sensor's steps of a walk never in train and test). All speeds are mixed into train and test, except in the speed test. One session only. Seed 0.
- Script: `scratch/exp006_footprintid_baseline.py` (results in `scratch/exp006_results.json`), about 12 min on pc-10.

## Results
**10 people, one sensor each** (per step / per walk %; majority 10–11 %):

| Features + model | Sensor 1 step | Sensor 1 walk | Sensor 5 step | Sensor 5 walk |
| --- | --- | --- | --- | --- |
| v1 + logistic regression (today's baseline model) | 41 | 64 | 32 | 55 |
| v1 + SVM | 54 | 88 | 49 | 91 |
| sv5 + logistic regression | 60 | 88 | 48 | 85 |
| sv5 + SVM | 73 | 98 | 71 | 99 |

Medians are 7 steps per walk on sensor 1 and 11 on sensor 5. Keeping only the most confident half of the walks: v1 + logistic regression 77 % / 64 %; the others 96–100 %.

**3 people (the Charter goal)**: 30 seeded random groups of 3 from the 10, on sensors 1 and 5; mean (worst) per-walk %:

| Features + model | Sensor 1 | Sensor 5 |
| --- | --- | --- |
| v1 + logistic regression | 85 (68) | 85 (75) |
| sv5 + logistic regression | 97 (91) | 96 (90) |
| sv5 + SVM | 99 (98) | 100 (98) |
| sv5 + SVM, per step | 88 (78) | 88 (80) |

**Walking speed:** trained on the μ and self-selected speeds only, sv5 + SVM, 10 people, per-walk %:

| Speed | Sensor 1 | Sensor 5 |
| --- | --- | --- |
| μ − σ (slower) | 99 | 99 |
| μ − 2σ | 90 | 87 |
| μ − 3σ | 79 | 71 |
| μ + σ (faster) | 89 | 85 |
| μ + 2σ | 81 | 70 |
| μ + 3σ | 59 | 35 |

**Confound check:** sv5 + SVM on the quietest 500 ms of each walk (no step): 41 % (sensor 1) and 53 % (sensor 5) against a 10 % majority.

## What the numbers don't show
- **Not a real accuracy.** One recording campaign; every person in their own block, so background cues leak (quiet windows 41–53 %). The ranking v1 < sv5 and logistic regression < SVM is fair, since all four see the same leak. The size of the gap is not settled.
- Speeds were metronome-paced, and each speed was in training except in the speed test. A speed never trained on costs a lot (35–59 % at the fastest).
- Not our floor, sensor mounting, ADC or distance. Concrete hallway, 10-bit ADC.
- No unknown person was tested (all 10 known).
- Parameters (SVM C, 5 Hz bands) were not tuned; that also means no limit was fitted on the test walks.

## Next
1. Propose the feature change as a decision: `footstep_v2` = the sv5 bands (Tier 1, needs the firmware twin and test vectors). Add walk voting to the pack outputs.
2. Own-floor recordings that break the leak: P1, P2, P3 **interleaved** in each session, and **two days**: train on one, test on the other.
3. The model on the node: an RBF SVM with thousands of support vectors is heavy for the ESP32-S3; compare a small MLP or a linear model on the transformed features (Stanford's Fisher transform) before choosing.
