# Protocol: stranger-pass-v1

Short recording protocol for the `footstep-id` pack: **strangers**, people the device is never trained on, walk past
it so we can test that they come out `unknown` (D-029). The sidecar's `protocol` field must say `stranger-pass-v1`.

Machine-readable version: `stranger-pass-v1.yaml` (the Lab's protocol runner reads it). Change both files together.

## Before

- Same set-up as `walk-pass-v2.md` on the same day: the case in its taped place, the same 4 m line 1.0 m in front
  of it, the same gain. Record it on a day the enrolled walkers also record.
- Written consent from everyone recorded. Strangers get pseudonyms P3, P4, …; the name list stays off the repo.
  A stranger who comes back on another day keeps their pseudonym.
- **Everyone takes turns, the enrolled walkers too** (P1 and P2 walk in this session as well). Their passes here
  are extra test walks, and the background is shared by everyone, so it can't tell strangers apart.
- **As many different strangers as possible.** At least 3 across the dataset before any stranger score; 5–10 is
  better. Different builds, shoes and walking styles.

## The session

| Round | Each person in turn | Passes each |
| --- | --- | --- |
| Start | Silence, nobody moves | 30 s |
| 1 | Normal pace, shoes on | 5 |
| 2 | Slow, shoes on | 3 |
| 3 | Fast, shoes on | 3 |
| 4 | Normal pace, shoes on | 5 |
| End | Silence, nobody moves | 30 s |

16 passes per person: about 4–5 minutes each, so 5 people take about 25 minutes. A pass is the same as in
`walk-pass-v2.md` (4 m once, stop, wait 3 s, the next pass walks back; marks live). The paces are the same.
Everyone else stands still at least 3 m away while one walks.

## Scoring

Strangers' walks are **test data only**: never in training, never used to set the `unknown` threshold. Report the
share of their walks that come out `unknown` (target ≥ 85 %, D-029), per stranger and over all, with the enrolled
walkers' passes from this session scored as known walks.
