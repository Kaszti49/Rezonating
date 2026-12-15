---
type: work
status: backlog
owner: kaszti
priority: p1
area: data
due: 2026-12-01
pack: "[[footstep-id]]"
created: 2026-10-01
done:
---
# First walk-pass recording session

**Goal:** First real dataset on our own floor, following `docs/protocols/walk-pass-v2.md`.

## Done when
- [ ] Consent forms signed
- [ ] Kaszti and Viktor (P1, P2) × `walk-pass-v2` on two different days on the office floor
- [ ] At least 3 strangers × `stranger-pass-v1` on those days
- [ ] Sidecars committed

## Notes

## Log
- 2026-10-01 created
- 2026-10-05 Claude: due 2026-11-22 → 2026-12-01 (work days are Mon/Tue, schedule recounted at Kaszti's request)
- 2026-12-07 Claude: protocol is now `walk-pass-v2` (people take turns in rounds, all three paces, silence at start and end, 60 passes per person and day; see `docs/protocols/walk-pass-v2.md`), after [[EXP-006 FootprintID baseline]] found a session leak. Kaszti: office (pc-10) first. Needs two days on the office floor before any score. Due date left as it is; Kaszti to set the days
- 2026-12-07 Claude: "Done when" changed at Kaszti's request (D-029, proposed): the device knows Kaszti and Viktor, strangers are test only; was "3 people × full protocol recorded". Strangers walk the new `stranger-pass-v1`
- 2026-12-14 Claude: day 1 in the office lab (ep-laptop, ground floor, laminated wood): start silence and P2 R1–R8 (60 passes) recorded and labelled, 0 lost samples; P1 still to do. Recordings in blocks, not turns (the team's choice). Which recording is which: `data/2026-12-14_office_lab_sessions.md`
- 2026-12-14 Claude: P1 R1–R8 (60 passes) and the end silence recorded the same day, 0 lost samples, 0 clipped. **Day 1 of 2 complete** (120 passes, both silences). Two failed P1 takes (`_20`, `_21`) deleted by Kaszti; see `data/2026-12-14_office_lab_sessions.md`. Status left as it is for Kaszti
- 2026-12-15 Claude: Kaszti reports over 85 % live after about 10 minutes of training each ([[EXP-008 Enrolled on the spot, taking turns]]). Day 2 is now the most useful recording: score the unchanged model first, in turns, then record new shoes and strangers ([[EXP-009 More walks or more variety]], *Next*). Record WAVs, not only *Enrol here*. Day 2 date still open for Kaszti
