# Protocol: home-walks-v1

One walker, many floors and footwear, for the `footstep-id` pack: how much the floor, the footwear and the pace change
one person's steps. Recorded on the Lab's **Walks** page. The sidecar's `protocol` field says `home-walks-v1`.

Machine-readable version: `home-walks-v1.yaml`. Change both files together.

## What is recorded

One recording holds **one combination**, 10 passes. The first set (2026-12-29) is 45 recordings:

| | Choices |
| --- | --- |
| Floor | first floor laminated wood, ground floor laminated wood, ground floor tiles |
| Footwear | barefoot, socks, slippers, normal shoes, boots |
| Pace | slow, normal, fast |

In the sidecar: the covering is `channels[].surface`, the level and the footwear are `floor` and `footwear` on the
`rzlab:` line of `notes`, and each label has `person`, `pace` and `shoes` (false for barefoot and socks).

## Setup, on every floor

- **One bare SM-24, no case** (since 2026-12-29), on the Click's CH2 terminal. It stands **upright on the floor itself**, not
  on a desk, held the same way every time. The board and the cable lie loose beside it, not touching it. The sidecar
  says `mount: bare` and position `[0, 0]`.
- A straight 4 m line taped **1.0 m in front of the geophone**, centred on it, as in `walk-pass-v2`.
- The same gain for the whole set (x2 did not clip fast boots on 2026-12-14).
- Nobody else walks on that floor while it records.

## One recording

1. Choose floor, footwear and pace, and press **Record**.
2. **3 seconds** to get to the start of the line. Stand still there until the high beep.
3. Walk the line once, stop past the end mark and **stand still until the beep** (2 s without steps ends a pass).
   Walk back for the next pass.
4. After the 10th pass the recording stops by itself.

A pass that should not count: **Remove last pass** at the laptop; the 3 seconds start again, then walk it again. If you
stood still at the laptop for 2 s first, that walk was counted as well: remove both. If a pass was not counted (no
beep), walk again. **Stop** keeps the counted passes and leaves out the steps to the laptop.

## What it does not show

- One walker: nothing about telling people apart.
- Each combination is one block of time, so the background of those minutes comes with it. A score that compares
  floors or footwear needs a second day.
- The passes are counted by a rule tuned on one floor (office, 2026-12-14). Look at a few recordings of every new floor
  on the Review page before using the labels.
