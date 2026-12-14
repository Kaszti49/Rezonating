---
type: experiment
id: EXP-007
status: done
date: 2026-12-14
owner: claude
pack: "[[footstep-id]]"
protocol: walk-pass-v2
floor: office lab, ground floor, laminated wood
people: 2
sessions: [2026-12-14_office_lab_01, 2026-12-14_office_lab_03, 2026-12-14_office_lab_04, 2026-12-14_office_lab_06, 2026-12-14_office_lab_07, 2026-12-14_office_lab_09, 2026-12-14_office_lab_10, 2026-12-14_office_lab_11, 2026-12-14_office_lab_12, 2026-12-14_office_lab_13, 2026-12-14_office_lab_15, 2026-12-14_office_lab_16, 2026-12-14_office_lab_17, 2026-12-14_office_lab_18, 2026-12-14_office_lab_19, 2026-12-14_office_lab_22, 2026-12-14_office_lab_23, 2026-12-14_office_lab_24]
metric: per-walk person-ID accuracy, leave-one-round-out, one day (%)
metric_value: 88
result: partial
---
# EXP-007 Day-1 footprint on our floor

**Takeaway:** On our own floor, one day, the two walkers' steps carry a real fingerprint. Train on 7 rounds and test on the 8th (both walkers), and **88–91 % of walks are named right** (per step 68–72 %, chance 50 %). With the `unknown` reject: 80 % right, 12 % unknown, 8 % wrong; 91 % of the answered walks are right. Three limits matter more than the headline:
- **Socks break it** (30 % right when the socks round is held out). Much of the boots fingerprint is the boot.
- **Strangers can't be rejected yet.** With one walker enrolled and the other playing the stranger, it works one way (AUC 0.92) but not the other (0.34). Real strangers and a second day are needed before any claim.
- **Noise costs a lot.** Background raised to 1 mV rms (8× the office floor) gives 70 %; 3 mV gives 60 %. Neither noise training nor background subtraction helped.

One day only, so this is **not** the D-029 number (train on one day, test on another).

## Set-up
- Data: the 16 walk recordings and 2 silences that count (`data/2026-12-14_office_lab_sessions.md`), `walk` and `silence` labels only. The spare `walk` passes of `_05`, `_08`, `_14` are a second test set. `bad` labels are never read. 120 passes (60 per walker); 488 steps (P1 230, P2 258), plus 63 spare steps.
- WAVs on the pc-10 data root (`Recordings\`; the four "do not count" recordings in `Recordings\_suppressed\`). Figures, the per-step table (`steps_fingerprint.csv`) and the model are in `Recordings\_analysis\`, outside git.
- Chain: pack filter (5–400 Hz, 2:1 decimation) per channel. Then a **noise-floor step detector** in place of the pack's STA/LTA: 30 Hz+ envelope of both channels, peaks above max(1.5 mV, 12× the quiet floor), at least 0.28 s apart, and a loud step's decay ignored. STA/LTA found only 1–3 of the 4–8 steps per pass, because its 2 s LTA stays high after a loud step. The threshold is **the same 1.5 mV for both walkers**: P1's block had twice the background, and a per-recording threshold would have given P2 more far, weak steps.
- Per-step fingerprint: `footstep_v2` bands (D-028) of each channel, averaged (40). Also tried: 11 landing-shape features (rise and decay time, heel-to-toe double impact, low/high energy ratio, centroid, crest, kurtosis). Loudness and left/right balance are position cues and were left out of identity.
- Split: **leave-one-round-out**. Round Rk of both walkers is the test set, the other 7 rounds train; 8 folds. A test recording never has a step in training. Walk = one pass; walk vote = `walk.vote_walk` on the step probabilities. The unknown threshold (`walk.fit_unknown_threshold`, keep 0.9) for each fold comes from the other folds' held-out walks only.
- Scripts: `scratch/footprint/` (`steps.py`, `analyze.py`, `evaluate.py`, `openset_pace.py`, `noise_test.py`, `denoise_test.py`, `footprint_id.py`). About 5 min on pc-10. Seed 0.

## What a step's print looks like
- **Boots:** P1's step is bass-heavy (most of its energy at 10–20 Hz). P2's has more 25–60 Hz and 140–200 Hz: a sharper impact. The same sign holds at slow, normal and fast pace (Cohen's d 0.6–1.0 in the 140–200 Hz bands and the low/high ratio).
- **Socks:** the difference mostly goes (|d| < 0.4). Only 160–170 Hz keeps the same sign in all four conditions.
- **Landing shape** (rise, decay, double impact) separates the walkers far less than the spectrum. It adds nothing on top of it.
- A single step is weak evidence (about 70 %). A walk of 3–5 steps is strong.

## Results
**Leave-one-round-out, per step / per walk %** (majority 53 % / 50 %):

| Features + model | Step | Walk | Walk: normal / slow / fast / socks |
| --- | --- | --- | --- |
| bands, nearest centroid | 58 | 73 | 83 / 65 / 75 / 50 |
| bands, logistic regression | 72 | 91 | 92 / 100 / 100 / 70 |
| bands, Fisher-LDA (shrinkage) | 68 | 88 | 92 / 100 / 90 / 65 |
| bands, RBF SVM | 72 | 86 | 93 / 85 / 90 / 60 |
| landing shape only, LDA | 59 | 69 | 78 / 65 / 75 / 40 |
| bands + shape, LDA | 70 | 90 | 93 / 100 / 95 / 65 |

- **With the unknown reject** (bands, LDA): 80 % right, 12 % unknown, 8 % wrong (120 walks). Normal 88 / 7 / 5, slow 100 / 0 / 0, fast 85 / 15 / 0, socks 30 / 40 / 30.
- **Spare passes** (`_05`, `_08`, `_14`, model on all 16 recordings): 79 % of 14 walks.
- **Held-out round R8 through the whole prototype** (`footprint_id.py identify`, R8 never enrolled): P2 4/5 named right, P1 4/5 (1 unknown).

**Background leak.** P1's block and the end silence carry a machine tone near 38 Hz that P2's block lacks. Quiet 500 ms windows with no step name the walker 79 % of the time. Steps don't rely on it:
- With the other block's real background added to every step, so both walkers carry both, the walk accuracy stays at 87–91 %.
- Strong steps only (> 10 mV, where the background is under 2 %) give 84–85 %.

**Stranger proxy** (enrol one walker, the other is the stranger; per walk; threshold from the enrolled walker's held-out rounds):

| Enrolled | Own walks accepted | Stranger walks rejected | AUC | Single coin taps rejected |
| --- | --- | --- | --- | --- |
| P1 | 83 % | 83 % | 0.92 | 98 % |
| P2 | 88 % | 3 % | 0.34 | 89 % |

P2's steps spread more widely, and P1's fall inside that spread. A k-NN distance and the shape features didn't change this (AUC 0.29–0.35). The coin taps are from 2026-11-26 (`_03`, `_04`).

**Pace** (D-030), leave-one-round-out, 116 walks with ≥ 3 steps (chance 33 %):
- `walk.cadence_spm` (median interval): **57 %**.
- Missed-step-aware cadence (60 / mean of the two shortest intervals ≥ 0.35 s): **73 %**.

The median is pulled by a long last interval (≈ 1.1 s, the walker slowing at the end of the line) and by 0.3–0.4 s double hits. The rest is labelling: P2's "normal" in R6 (0.53–0.60 s per step) is as fast as P2's "fast" in R8.

**Noise** (real background from both silences, scaled; added to the held-out passes and detected again; bands + LDA):

| Added noise rms | Clean steps still found | Walk accuracy (clean-trained) | Noise-trained |
| --- | --- | --- | --- |
| 0 (floor ≈ 0.12 mV) | 99 % | 88 % | 87 % |
| 0.3 mV | 70 % | 82 % | 81 % |
| 1 mV | 32 % | 72 % | 71 % |
| 2 mV | 19 % | 65 % | 65 % |
| 3 mV | 12 % | 59 % | 58 % |

Two other fixes didn't help:
- Background spectrum subtraction before the bands: 75 % clean, the same as plain bands in noise.
- A gate that names a walk only from steps above 30–100× the noise: lower accuracy. The far steps carry real information.

## What the numbers don't show
- **One day, walkers in blocks.** Gain, background and time all change with the block, so a second day with turn-taking is the real test (D-029).
- **Footwear:** each walker wore their own boots all day. Part of the fingerprint may be the boots. Socks (one round each) stay near chance when held out.
- **No real stranger.** The proxy has only two people, and only one direction worked.
- **Noise is stationary background**, made louder. No speech, machines switching on and off, doors, or a second walker were tested.
- Model settings (LDA shrinkage, the 1.5 mV floor, K = 12, the 0.35 s rule) were set by looking at day-1 data. Only the fold structure keeps the test rounds out.

## Next
1. **Day 2** (same floor, about a week later), with **turns, not blocks**: P1 and P2 alternate pass by pass. Add 3+ strangers (`stranger-pass-v1`), a socks or slippers round per walker, and a round with real noise: someone talking, a chair dragged, a door, a second person walking 3 m away, a fan or washing machine. Also passes at 2 m and 3 m from the case, and one long uninterrupted walk per walker (more steps per walk).
2. Score day 1 → day 2 with `footprint_id.py` unchanged. That is the D-029 number.
3. Proposals for decisions (not written yet; they touch Tier 1 code):
   - The noise-floor step detector in place of STA/LTA for `footstep-id`.
   - The missed-step-aware cadence in `walk.py` (D-030's rule).
   - A linear model (LDA over `footstep_v2` bands: 40 multiply-adds per step) as the first on-device model.
