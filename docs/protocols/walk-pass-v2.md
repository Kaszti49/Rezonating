# Protocol: walk-pass-v2

Recording protocol for the `footstep-id` pack: the **enrolled walkers** (the two team members, P1 and P2) walking
past the device, for training and testing. The device names them and calls everyone else `unknown`; strangers are
recorded with `stranger-pass-v1`, test only. Scored **per walk** (one answer per pass, from all its steps) and per
step. The sidecar's `protocol` field must say `walk-pass-v2`.

Machine-readable version: `walk-pass-v2.yaml` (the Lab's protocol runner reads it). Change both files together.

**What changed from v1, and why** (experiment EXP-006, person ID on the public FootprintID data, 2026-12-07):
- **People take turns** in short rounds (P1, P2, P1, P2, …) instead of one person doing all their passes in a row.
  In the public FootprintID data each person walked in their own stretch of time, and the background noise alone
  named the person 41–53 % of the time (chance 10 %). Turns spread the background over everyone.
- **Every session is one day, and a score always trains on one day and tests on another.** Nothing else breaks the
  same leak between days.
- **All three paces in every session**, labelled. A pace the model never saw cost 40–65 points per walk in EXP-006.
- **Silence at the start and the end.** The end silence shows whether the background drifted during the session.
- Fewer passes per person and day (60 instead of 90): one session of the two enrolled walkers takes 35–45 minutes.
- **Strangers** walk their own short protocol, `stranger-pass-v1`, on the same days, so the device can be tested on
  walkers it never trained on.

## Before (every session)

- Written consent from everyone recorded. The two enrolled walkers are P1 and P2; strangers get P3, P4, … in
  `stranger-pass-v1`. The name list stays off the repo (`data/private/`). **The same person keeps the same
  pseudonym on every day.**
- **The device:** the OTIO case on the floor, in the same place and the same way round every day (mark the floor
  with tape at two corners, and the FRONT side). Measure the geophone positions in metres and write them into the
  form (sidecar `channels[].position`).
- **The walking line:** tape a straight 4 m line on the floor, **1.0 m in front of the case**, centred on it, so a
  walker passes the device halfway along. Mark both ends. Use the same line every day. Write the distance from the
  case and the floor (material, ground floor or upper floor) in the session notes.
- **The ADC gain:** record with the gain the Lab shows as not clipping for a firm step on the line next to the
  case; write it down and keep it for all sessions.
- Check on the Lab's live view that a step on the line shows on both channels.
- Note what people wear on their feet (shoe type in the notes, no brand needed).
- Phones out of pockets, no music; doors and windows as on a normal day. Note anything unusual (washing machine,
  lift, building works) in the notes.

## The session

| Round | Each person in turn (P1, P2) | Passes each |
| --- | --- | --- |
| Start | Silence, nobody moves | 60 s |
| 1 | Normal pace, shoes on | 10 |
| 2 | Slow, shoes on | 5 |
| 3 | Fast, shoes on | 5 |
| 4 | Normal pace, shoes on | 10 |
| 5 | Normal pace, shoes off (socks) | 10 |
| 6 | Normal pace, shoes on | 10 |
| 7 | Slow, shoes on | 5 |
| 8 | Fast, shoes on | 5 |
| End | Silence, nobody moves | 60 s |

Per person and day: 30 normal with shoes, 10 slow, 10 fast, 10 without shoes = **60 passes**. Two people:
120 passes, about 35–45 minutes.

- **One pass** = walk the 4 m line once from one end to the other, stop beyond the end mark, wait 3 s. The next pass
  walks back the other way. Mark the start and end of every pass live (Space or the phone), never afterwards.
- **Paces:** normal = how you walk at home; slow = as if carrying a full cup; fast = late for the bus, no running.
- Everyone else stands still off the floor area (or sits), at least 3 m from the device, while one walks. A pass with anyone else moving is
  marked `bad`.
- A stumble, a stop, a phone call: mark the pass `bad` and walk it again.

## Days and scoring

- **At least two days per floor**, at least a few days apart (different clothes, shoes, room temperature).
  Two floor types across the dataset (the office, then a home).
- **Scoring:** train on day A, test on day B, and the other way round; report both directions, per walk and per
  step, with the majority baseline next to them. Never train and test on the same day. The `unknown` threshold is
  set on day A's walks only; strangers' walks (`stranger-pass-v1`) are test data only.
- **Target (D-029):** ≥ 85 % of P1's and P2's walks named right and ≥ 85 % of strangers' walks `unknown`.
- **Leak check:** score the person from the start and end silences and from quiet stretches between passes. It
  should be near chance (50 % for two people). If it is clearly above, the background still names people: say so
  next to the result.
- People are pseudonyms in every file, note and result.
