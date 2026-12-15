---
type: experiment
id: EXP-011
status: done
date: 2026-11-24
owner: claude
pack: "[[footstep-id]]"
protocol:
floor: Kaszti's home (material not written down)
people: 1
sessions: [2026-11-24_home_not-stated_01, 2026-11-24_home_not-stated_02]
metric: obvious taps answered with the right side (%)
metric_value: 96.6
result: partial
---
# EXP-011 Hand taps left and right at home

> [!info] Renumbered 2026-12-15
> Written on desktop-db0e1qv on 2026-11-24 as EXP-005 but never pushed; GitHub already had another EXP-005, so this one is EXP-011.

**Takeaway:** left and right taps separate completely by loudness (ch0/ch1 at most 0.90 for left, at least 1.18 for right), but **the channels are swapped**: the page called every tap the wrong side. Most missed taps came from single samples lost on the board. With the sides swapped and the fixes below, 113 of 117 obvious taps are answered, all on the right side. **In-sample:** the swap, the echo rule and the window were chosen on these recordings. The loudness limits (1.10, 0.93) come from [[EXP-004 Louder then first on the recorded steps]].

## Setup
- S3 rig on USB, `adc_raw` 1996.17 Hz, gain 4, bringup-0.3.0. Resistors as Kaszti states: right geophone 1 kΩ, left 940 Ω.
- Asked for: 5 equal taps per spot, 5 s still between spots, moving away. **Distances, object and floor are not known**, and there are no 5 s pauses in the data (hits about every 0.74 s). The left taps began before Claude said ready.
- The sidecars say `walk-pass-v1` with the label `other`: these are taps, not walks (see their notes).

## Results
| Set | Right | Same | Wrong |
| --- | --- | --- | --- |
| Left, after the fixes | 55 | 0 | 0 |
| Right, after the fixes | 58 | 0 | 0 |

Truth: 57 and 60 obvious taps, found by Claude in the signal (over 25 times the noise floor).

| Code | Left answered of 57 | Right answered of 60 | Other answers while tapping |
| --- | --- | --- | --- |
| Before (every side wrong) | 26 | 36 | 7 + 1 |
| After | 55 | 58 | 4 + 0 |

## What was found
- **Lost samples:** 184 of 134,608 and 152 of 141,912, single samples, counted by the board. The Locate page threw away every window that had one. Cause not known; the UART report showed 0 lost earlier the same day with no link running.
- **Echoes:** 13 weak events 0.40 to 0.48 s after a left tap. They were counted as steps.
- **Resistors:** 1.7 % on the left; it changes none of these answers.
- **Timing carries no side here:** arrival difference left −0.49 ± 2.25 ms, right 1.46 ± 3.98 ms, against at most about 1.2 ms possible across 123 mm.
- **No distance:** the tap level does not fall with time in either recording (rank correlation 0.09 and −0.02).
- The channels are now in phase (they were in anti-phase on 2026-11-23). The two geophones move alike in about half of the taps.

## Rig fault
- After the second recording Kaszti reported a soldered wire loose on the rig (which one is not written down; it cannot be soldered at home). When it came loose is not known, so it may explain the lost samples, the geophones not moving alike, or the levels. **Treat the levels and ratios as provisional, and check the swap again after the repair.**

## What it does not show
- Accuracy on new taps, footsteps, front or back, or any known distance.
- That the 0.15 s window is safe for the far steps of EXP-002 and EXP-003: those captures are on EP-LAPTOP and were not re-scored.

## Next
- [ ] A second round with marked distances and real pauses, scored with the limits left as they are
- [ ] Find why the board loses samples
- [ ] Re-score the EP-LAPTOP captures with the 0.15 s window and the echo rule
