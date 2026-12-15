---
type: experiment
id: EXP-008
status: done
date: 2026-12-15
owner: kaszti
pack: "[[footstep-id]]"
protocol:
floor:
people: 2
sessions: []
metric: walks named right live, enrolled and tested in one session (%, reported, at least)
metric_value: 85
result: partial
---
# EXP-008 Enrolled on the spot, taking turns

**Takeaway:** With about 10 minutes of walking per person as training, the device told P1 and P2 apart live, walking in turns, **more than 85 % of the time** (reported by Kaszti on 2026-12-15). The day-1 model got 4 of 10 walks right on 2026-12-14, with 4 `unknown` and 2 too short. The likely reason is training where the device stands (inferred; the set-up details are not logged yet).

**Source of the number:** Kaszti's report in chat. The score log is on the ep-laptop and has not been checked against it.

## Set-up
- ep-laptop with the two-geophone rig, two enrolled walkers, one walking at a time, in turns.
- Training: about 10 minutes of recorded walking per person.
- Not stated yet: number of test walks, right / unknown / wrong, floor, shoes, pace, and whether the Lab's *Enrol here* and *Check the claim* were used.

## What the number doesn't show
- **Another day.** Training and test were in one session. The D-029 target is train on one day, test on another.
- **Strangers.** Nobody outside the two was tested, so `unknown` is open.
- **One geophone.** The rig averages two. See [[EXP-009 More walks or more variety]].
- **Another floor, other shoes, or two people walking at once.**

## Next
1. Copy from the ep-laptop, `%APPDATA%\rzlab\`: `footprint_check.jsonl`, `footprint_enrol.jsonl`, `footprint.json`, `pace.json`, plus any new folders in `Rezonating-recordings\`. Then fill in the counts here.
2. Keep that model unchanged and score it on another day before any refit.
