---
type: experiment
id: EXP-009
status: done
date: 2026-12-15
owner: claude
pack: "[[footstep-id]]"
protocol: walk-pass-v2
floor: office lab, ground floor, laminated wood
people: 2
sessions: [2026-12-14_office_lab_03, 2026-12-14_office_lab_04, 2026-12-14_office_lab_06, 2026-12-14_office_lab_07, 2026-12-14_office_lab_09, 2026-12-14_office_lab_10, 2026-12-14_office_lab_11, 2026-12-14_office_lab_12, 2026-12-14_office_lab_13, 2026-12-14_office_lab_15, 2026-12-14_office_lab_16, 2026-12-14_office_lab_17, 2026-12-14_office_lab_18, 2026-12-14_office_lab_19, 2026-12-14_office_lab_22, 2026-12-14_office_lab_23]
metric: per-walk accuracy with one geophone, the weaker of the two, leave-one-round-out, one day (%)
metric_value: 80
result: partial
---
# EXP-009 More walks or more variety

**Takeaway:** **Variety beats volume.** More walks of the same kind help little after about 15–20 per person (about 4 points from 15 to 40). A condition the model never saw (socks) stays at chance however many boots walks it gets, and five socks walks per person lift it a lot. **One geophone is enough on this data**: 80 % with one of them, 89 % with the other, 86 % with both.

## Set-up
- Data: the 16 walk recordings of 2026-12-14, 120 walks, one day, walkers in blocks. No new recording.
- Shared code `rezonating_ml.footprint` (D-031 steps, D-033 fingerprint and LDA). For one geophone, that channel alone feeds step finding, anchor and fingerprint.
- Forced choice between P1 and P2, no `unknown`. **Chance is 50 %.** Test rounds are never in training, except for socks (below).
- Random training walks: 20 draws per point, seed 0. Script: `scratch/footprint/more_data.py`, under a minute on pc-10.

## Results
**One geophone or two** (leave-one-round-out, walks named right, %):

| Geophone | All | Normal | Slow | Fast | Socks |
| --- | --- | --- | --- | --- | --- |
| both | 86 | 92 | 100 | 90 | 50 |
| ch0 (right) only | 80 | 87 | 90 | 85 | 45 |
| ch1 (left) only | 89 | 93 | 100 | 100 | 55 |

**More walks of the same kind** (boots, % right on a held-out round):

| Training walks per person | 3 | 5 | 10 | 15 | 20 | 30 | 40 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| both | 75 | 76 | 83 | 84 | 86 | 87 | 88 |
| ch0 only | 70 | 73 | 79 | 78 | 83 | 84 | 82 |
| ch1 only | 80 | 81 | 88 | 89 | 90 | 91 | 92 |

**Same number of walks, different mix** (15 per person, both geophones, %):

| Trained on | Normal | Slow | Fast | Socks |
| --- | --- | --- | --- | --- |
| normal pace only | 87 | 82 | 65 | 46 |
| all three paces | 88 | 87 | 78 | 48 |

**Socks** (%, tested on the other half of the socks walks):

| Trained on | both | ch0 | ch1 |
| --- | --- | --- | --- |
| boots only | 51 | 45 | 55 |
| boots + 5 socks walks each | 74 | 62 | 72 |

## What the numbers don't show
- **One day, one floor, one spot.** Nothing here says how the model holds on another day or floor.
- **Socks with training are optimistic:** training and test walks come from the same recording, 5 test walks per person per draw.
- **Why the two geophones differ** (80 against 89 %) is unknown: position on the line, contact with the floor or the part itself. The gap (9 points) is larger than the gain from 10 to 40 walks (3–5 points), so it is worth finding out.
- The walkers walked in blocks, so the background may still help a little ([[EXP-007 Day-1 footprint on our floor]]).

## Next: how we keep training
Each new condition is **tested first with the old model, then added**. The first number says how well it generalises; the second says whether training fixes it.

1. **Another day, same floor and spot.** Score the 2026-12-15 model unchanged, in turns.
2. **Shoes:** 3 or more pairs each, plus socks, about 15 walks per person each, paces mixed.
3. **Position:** pass at 1, 2 and 3 m, and the device moved to another spot.
4. **Strangers:** 3 or more people with `stranger-pass-v1`. Test only, never trained.
5. **Another floor:** carpet, tile or concrete. First without training, then with 5, 10 and 15 walks each, to find the shortest set-up that works.
6. **Public data** for many people and floors on one geophone: [[Structural vibration gait dataset 2025]], [[ReVibe dataset]].

**Record the WAV every time.** *Enrol here* keeps only the fingerprint averaged over both geophones, so those walks can't train a one-geophone model later.
