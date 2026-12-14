# Recordings 2026-12-14, office lab (walk-pass-v2, day 1)

Which recording is which. People are pseudonyms only (P1, P2); the name list stays off the repo.
WAVs and sidecars: `C:\Users\enterpartner\Rezonating-recordings\<session>\` on ep-laptop; validated sidecar
copies: `data/<session>/`.

## Setup (same for every recording)

| What | Value |
| --- | --- |
| Protocol | `walk-pass-v2`, Lab runner on (one person per recording) |
| Site / room / floor | office / lab / **ground floor** |
| Surface | laminated wood |
| Footwear | boots (R5: socks, `shoes: false`) |
| Walking line | 4 m, taped, **1.0 m in front of the case**, centred on it |
| Sensors | 2 geophones along the line, 123 mm apart: ch0 right = top end `[0.0615, 0]` m, ch1 left = bottom end `[-0.0615, 0]` m (x along the line, case centre origin) |
| Node | rzn-601aac, fw bringup-0.3.0, native USB COM17, ep-laptop, Lab (rzlab) on Python 3.12 |
| Stream | `adc_raw`, 2 ch, measured 1996.32–1996.41 Hz, **0 lost samples in every recording** |
| Marker | phone marker on 192.168.0.57 (not used) |

**Order (the team's choice, deviates from walk-pass-v2's turn-taking):** 18 separate recordings: silence 60 s →
P2 R1–R8 → P1 R1–R8 → silence 60 s. Walkers are recorded in blocks, not turns; every sidecar says so in
`notes`. Leak check later: the background may name the person more than with turns.

**How the passes were labelled:** nobody pressed Space. Claude's step detector watched the live level and
sent the marks through the Lab's mark API (so the sidecars say `src: key`, but the source is the detector),
the runner gave person, pace and shoes. After each stop the label edges were set from the WAV (5–80 Hz,
a pass ends after 2 s without steps, 0.5 s padding). Labels therefore cover the steps that stand out from the
background, mostly the part of the line near the case.

**Gain:** gain test at ×4: 5 firm stamps next to the case peaked at 19.2 mV (ch0) and 31.5 mV (ch1), so
×16 was chosen. Walking clipped at ×16, so ×8 from the R1 retake on; then the team chose per round (×4 for
the fast and later boots rounds, ×2 for R8). P1: ×4 (±300 mV) for every round and the end silence, ×2
(±600 mV) for the fast rounds R3 and R8 (the team's call). Values are input-referred volts, so recordings at
different gains compare in volts. The gain is in each sidecar's `notes` and `scale`.

## Recordings that count

| # | Session | Who | Round | Pace | Shoes | Passes | Gain (full scale) | Length | Clipped samples |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `2026-12-14_office_lab_01` | P1 + P2 (both still) | start silence | – | – | 1 `silence` label, 0–60.0 s | ×16 (±75 mV) | 191.1 s | 0 |
| 2 | `2026-12-14_office_lab_03` | P2 | R1 | normal | boots | 10 | ×8 (±150 mV) | 111.2 s | 0 |
| 3 | `2026-12-14_office_lab_04` | P2 | R2 | slow | boots | 5 | ×8 (±150 mV) | 81.8 s | 0 |
| 4 | `2026-12-14_office_lab_06` | P2 | R3 | fast | boots | 5 | ×4 (±300 mV) | 40.0 s | 18 (pass 2) |
| 5 | `2026-12-14_office_lab_07` | P2 | R4 | normal | boots | 10 | ×8 (±150 mV) | 98.7 s | 16 (pass 4), 4 (pass 5) |
| 6 | `2026-12-14_office_lab_09` | P2 | R5 | normal | socks | 10 | ×8 (±150 mV) | 124.6 s | 46 (pass 5) |
| 7 | `2026-12-14_office_lab_10` | P2 | R6 | normal | boots | 10 | ×4 (±300 mV) | 116.5 s | 15 (pass 4) |
| 8 | `2026-12-14_office_lab_11` | P2 | R7 | slow | boots | 5 | ×4 (±300 mV) | 92.9 s | 0 |
| 9 | `2026-12-14_office_lab_12` | P2 | R8 | fast | boots | 5 | ×2 (±600 mV) | 42.8 s | 0 |
| 10 | `2026-12-14_office_lab_13` | P1 | R1 | normal | boots | 10 | ×4 (±300 mV) | 110.5 s | 0 |
| 11 | `2026-12-14_office_lab_15` | P1 | R2 | slow | boots | 5 | ×4 (±300 mV) | 92.0 s | 0 |
| 12 | `2026-12-14_office_lab_16` | P1 | R3 | fast | boots | 5 | ×2 (±600 mV) | 45.2 s | 0 |
| 13 | `2026-12-14_office_lab_17` | P1 | R4 | normal | boots | 10 | ×4 (±300 mV) | 127.8 s | 0 |
| 14 | `2026-12-14_office_lab_18` | P1 | R5 | normal | socks | 10 | ×4 (±300 mV) | 131.8 s | 0 |
| 15 | `2026-12-14_office_lab_19` | P1 | R6 | normal | boots | 10 | ×4 (±300 mV) | 116.6 s | 0 |
| 16 | `2026-12-14_office_lab_22` | P1 | R7 | slow | boots | 5 | ×4 (±300 mV) | 84.8 s | 0 |
| 17 | `2026-12-14_office_lab_23` | P1 | R8 | fast | boots | 5 | ×2 (±600 mV) | 48.8 s | 0 |
| 18 | `2026-12-14_office_lab_24` | P1 + P2 (both still) | end silence | – | – | 1 `silence` label, 12.2–72.2 s | ×4 (±300 mV) | 73.7 s | 0 |

P2 total: **60 passes** (30 normal boots, 10 slow, 10 fast, 10 socks), as walk-pass-v2 asks.
P1 total: **60 passes** (30 normal boots, 10 slow, 10 fast, 10 socks), as walk-pass-v2 asks.

Peaks per pass (larger of the two channels, mV), P1:
- R1 `_13`: 156, 231, 68, 82, 98, 76, 287, 71, 104, 71 (pass 7 at 95 % of ±300 mV, not clipped)
- R2 `_15`: 54, 72, 95, 41, 68
- R3 `_16`: 123, 260, 269, 101, 130
- R4 `_17`: 115, 121, 274, 140, 78, 117, 89, 125, 263, 136
- R5 `_18`: 151, 87, 217, 163, 63, 114, 43, 108, 70, 73
- R6 `_19`: 59, 73, 22, 61, 151, 91, 130, 124, 72, 34
- R7 `_22`: 50, 16, 67, 10, 13
- R8 `_23`: 266, 99, 180, 158, 43
- End silence `_24`: 5–80 Hz peak 1.0 mV, rms 0.12 mV over the 60 s label (both channels)

Notes per P1 recording:
- A pass's peak mostly comes from the one step that lands next to the case. When the stride puts no foot
  there, a whole pass stays near 10 mV (R6 passes 3 and 10, R7 passes 2, 4 and 5). Those passes still have
  3–5 steps and the regular pass spacing, so they count.
- #14 (`_18`, socks): the live detector opened pass 1 on P1 stepping onto the start mark (2.5–4.9 s), and the
  label ran to 19.5 s. Claude moved it onto the real pass (8.0–15.8 s) through the Review API with the same
  edge rule as every other label. Socks labels run 4–7 s, longer than boots.
- #16 (`_22`): taken with a 4 mV live threshold and a 6 s start hold (only for this take); #17 also with the
  6 s hold.
- #18 (`_24`): the start mark was sent at 12.2 s once the floor was still; the Lab closed the label after
  60 s. Its sidecar `notes` repeat the walking text of `mkbody` (detector marks); only the label counts.
- `mkbody` writes "both in boots" in every sidecar's `notes`. The socks rounds are told by the labels
  (`shoes: false`); #14's notes also say socks, #6's (`_09`, P2) don't.
Notes per recording:
- #1: the runner's countdown never started (no Space reached the Lab), so the `silence` label (0–60.0 s,
  `src: review`) was added afterwards in Review. Its peaks were 0.4–1.1 mV; after 60 s people moved
  (2–5 mV), that part is unlabelled. The WAV is whole (191 s); only the label limits it.
- #4: P2 stepped about twice as hard as in the ×8 take; one pass reached 293 mV. Kept as it is (the team's
  call: the round is about pace, not strength).
- #5, #6, #7: the clipped samples are single very hard steps; kept (the team's call).

## Recordings that do not count

| Session | What it was | What went wrong | State |
| --- | --- | --- | --- |
| `2026-12-14_office_lab_02` | P2 R1, first try, ×16 | No marks: Space was never pressed (misunderstanding: the Lab does not detect passes by itself). P2 walked about 22 passes in 246 s; the last 10 were much louder and clipped at ×16 (45 samples) | Abandoned, on disk; one `bad` label over the whole file (0–246.0 s) |
| `2026-12-14_office_lab_03` (first) | P2 R1 retake | Claude started it before the team said "go" | Deleted (WAV and sidecars) |
| `2026-12-14_office_lab_05` | P2 R3 fast, ×8 | Clipped: 10 and 51 samples in passes 3 and 4 (peaks up to 148 mV); pass 1 probably cut short | Abandoned, on disk; passes 1, 3, 4 relabelled `bad`, passes 2 and 5 stay `walk`; replaced by `_06` at ×4 |
| `2026-12-14_office_lab_07` (first) | P2 R4 | Someone walked by | Deleted (WAV and sidecars); the name was reused by the retake |
| `2026-12-14_office_lab_08` | P2 R5 socks | Someone walked by from 80 s on (the 51 clipped samples are theirs) | Abandoned, on disk; 8 good socks passes in 0–80 s labelled, 80 s to the end labelled `bad`; replaced by `_09` |
| `2026-12-14_office_lab_14` | P1 R2 slow, ×4 | Pass 3 weak (10 mV, 2 impacts); the team chose a retake. Later passes like it were judged real (see the notes above), so it was probably a good pass | Not used, on disk; pass 3 relabelled `bad`, passes 1, 2, 4, 5 stay `walk`; replaced by `_15` |
| `2026-12-14_office_lab_20` | P1 R7 slow, ×4 | A 2 mV blip counted as pass 4, so it stopped after 4 real passes; pass 3 weak (6 mV) | Deleted by Kaszti (WAV and sidecars), the team's call |
| `2026-12-14_office_lab_21` | P1 R7 retake | Stopped at 74 s at the team's word; pass 1 was P1 stepping onto the start mark | Deleted by Kaszti (WAV and sidecars) |

## Labels: what is right and what is wrong

Every recording on disk now says in its labels which parts to use. Labels were changed only through the Lab's
Review API (the WAVs are untouched); the repo copies in `data/` match the recordings root.

- `walk`: a good pass (person, pace, shoes set). `silence`: a good 60 s silence.
- `bad`: do not use. Set on 2026-12-14 after the day:
  - `_01` 60.0–191.1 s: people moving after the start silence.
  - `_24` 0–12.2 s (settling before the mark) and 72.2–73.7 s (after the countdown).
  - `_02` whole file; `_05` passes 1, 3, 4; `_08` 80 s to the end; `_14` pass 3.
- Unlabelled: turns and walking back between passes, and P1 stepping onto the mark in `_18` (2.5–4.9 s). Not used.
- Kept as `walk` by the team's call although clipped: `_06` pass 2, `_07` passes 4 and 5, `_09` pass 5,
  `_10` pass 4 (P2). The clipped samples are in the table above.
- `walk` labels in the "do not count" recordings (`_05`, `_08`, `_14`) are good passes but outside the 60 per
  person: a dataset manifest for walk-pass-v2 should take only the 18 recordings that count.

## Still to record

Nothing for day 1: 2 × 60 passes and both silences are in. Day 2 on the same floor about a week later.
