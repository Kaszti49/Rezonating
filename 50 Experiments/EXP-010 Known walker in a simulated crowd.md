---
type: experiment
id: EXP-010
status: done
date: 2026-12-15
owner: claude
pack: "[[footstep-id]]"
protocol: walk-pass-v2
floor: office lab, ground floor, laminated wood
people: 2
sessions: [2026-12-14_office_lab_03, 2026-12-14_office_lab_04, 2026-12-14_office_lab_06, 2026-12-14_office_lab_07, 2026-12-14_office_lab_10, 2026-12-14_office_lab_11, 2026-12-14_office_lab_12, 2026-12-14_office_lab_13, 2026-12-14_office_lab_15, 2026-12-14_office_lab_16, 2026-12-14_office_lab_17, 2026-12-14_office_lab_19, 2026-12-14_office_lab_22, 2026-12-14_office_lab_23]
metric: AUC for "is the known walker among 5 at once", one geophone, one pass, weakest case (0.5 = guessing)
metric_value: 0.63
result: partial
---
# EXP-010 Known walker in a simulated crowd

**Takeaway:** With one geophone, today's model can partly tell whether a known walker is in a group walking at the same time. It gets worse with every extra person, but at five it is still above guessing. **This is a simulation with the easiest possible crowd**, so it says "worth trying", not "works".

## Set-up
- Floor vibration adds up, so passes from 2026-12-14 (boots rounds) were summed with random start offsets of up to 1 s. Everyone passes at 1 m, so nobody is louder by distance.
- **Present:** one pass of the known walker plus n − 1 passes of the other. **Absent:** n passes of the other walker.
- One geophone at a time. Steps and fingerprints from `rezonating_ml.footprint`. Test round never in training; 60 mixtures of each kind per round, seed 0. Script: `scratch/footprint/crowd_mix.py`.
- Score: AUC, the chance that a "present" mixture scores above an "absent" one. 0.5 is guessing, 1.0 is perfect. It is not a percentage of right answers.

## Results
Model trained on single walks (D-033), one pass:

| Walking at once | P1, ch0 | P1, ch1 | P2, ch0 | P2, ch1 |
| --- | --- | --- | --- | --- |
| 1 | 0.93 | 0.97 | 0.95 | 0.99 |
| 2 | 0.76 | 0.83 | 0.87 | 0.94 |
| 3 | 0.72 | 0.76 | 0.82 | 0.87 |
| 5 | 0.63 | 0.70 | 0.72 | 0.81 |

Model trained on mixtures, score averaged over 5 passes:

| Walking at once | P1, ch0 | P1, ch1 | P2, ch0 | P2, ch1 |
| --- | --- | --- | --- | --- |
| 2 | 0.90 | 0.98 | 1.00 | 1.00 |
| 3 | 0.81 | 0.88 | 0.94 | 1.00 |
| 5 | 0.58 | 0.79 | 0.86 | 0.98 |

- Training on mixtures did not clearly help a single pass (P1 slightly worse, P2 about the same).
- Only about 7–9 steps are found with five walkers, against 3.5–4 with one: most steps are hidden under others.

## What the numbers don't show
- **The crowd is one person repeated.** Only two people are recorded. Five different people will be harder, and people the model never met harder still.
- **No alarm threshold.** AUC does not say how often the device would be wrong in use.
- Same day, same floor, same distance, boots only. The 5-pass scores rest on 12 groups of each kind per round, so they are coarse.
- A real crowd also talks, stops, turns and shuffles.

## Next
1. Record 3 or more other people alone (`stranger-pass-v1`), then repeat this with a crowd of different people.
2. Record real groups: 2, then 3, then 5 people at once, with and without P1 and P2.
3. Read [[Concurrent walkers paper]] in full for a way to take overlapping steps apart.
