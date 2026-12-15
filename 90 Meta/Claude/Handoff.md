---
type: handoff
updated: 2026-12-15
---
# Handoff

**Read this first every session.** It's the current state in under a page. Rewrite it at the end of each session; don't append.

## Where we are (2026-12-15)
**Rezon board** ([[Design the Rezon board]], `hardware/rezon/README.md`)
- Vision confirmed by Kaszti: Rezonating is the brand, **Rezon** the product: one geophone, fall + person ID, no localization, USB-C powered, light ring, "I'm OK" button, notification and call over Wi-Fi. D-034 and D-035 are proposed.
- **Schematic and layout done, revision B:** round, 34.5 mm, 4 layers, 60 parts; ERC 0, DRC 0 errors and 2 explained warnings. Viktor approved revision A; B adds D11 and R9, changes C13 and adds the layout. Nothing ordered, no hardware tested.
- Two documents, private to Kaszti until shared, are linked in the work note. Claude read Kaszti's "som module" as SIM.
- Not done: review of revision B, assembly panel, stock and prices, order files, the case.

**Person ID** ([[footstep-id]])
- Kaszti reports **over 85 % live**, P1 and P2 in turns ([[EXP-008 Enrolled on the spot, taking turns]]). **Unclear:** today's ep-laptop note says both enrolment sets were deleted, no `footprint.json` existed, and slow walks read too fast a cadence. Ask which came first.
- [[EXP-009 More walks or more variety]]: little gain after 15–20 walks of one kind; socks need their own walks. Keep the enrolled model unchanged until it is scored on another day.
- Final goal: any floor, five people at once, one geophone ([[D-036 Footstep-id works on any floor and in a crowd of five]], proposed; [[EXP-010 Known walker in a simulated crowd]]).
- Day 1 of `walk-pass-v2` is recorded: which files count is in `data/2026-12-14_office_lab_sessions.md`. Sidecars and the recording helpers are in git; WAVs are on the ep-laptop.

## Next up
| Who | What |
| --- | --- |
| Kaszti | Say which run the 85 % comes from, and copy `footprint_check.jsonl`, `footprint_enrol.jsonl`, `footprint.json` and `pace.json` from `%APPDATA%\rzlab\` on the ep-laptop. Accept or change D-034, D-035, D-036. Day 2 date, consent forms, strangers for `stranger-pass-v1`. Decide about the `RezonFallDetector` folder on pc-10 (daily note) |
| Viktor | **Review revision B and the layout** (four points in [[Design the Rezon board]]). Firmware twins of `footstep_v2` and `walk_v1` (`ml/tests/vectors/`); README pin map; review `firmware/rig-s3` |
| Claude | **Retro** (due: three corrections). Work in Viktor's review, then panel, stock and prices, order files (a person approves the order). Fill in EXP-008; check the slow cadences before a refit; on day 2 score the unchanged model first |

## Open questions
- D-036: is a short training walk on a new floor allowed, which accuracy counts, what belongs to Year 1?
- Delete `_14` too? `_02 _05 _08 _14` are set aside in `Recordings\_suppressed\` on pc-10; their spare passes are a second test set.
- Day 2 (EXP-007 Next): turns not blocks, 3+ strangers, socks round, real-noise round. Fix `_09`'s notes ("boots" on a socks round)? The labels are right.

## Open flags (22)
- Corrections for the retro: F-261214-63e8, -323b, -87d1. New: F-261215-697a (low).
- F-261207-1700 (med): two Lab timing tests failed while the live Lab streamed; re-run with the Lab closed.
- Older ones: `python .claude/scripts/ledger.py list --open`.

## Watch out
- **KiCad on pc-10** may still show the old empty board: close it without saving, then open the project again. The scripts in `hardware/rezon/scripts/` overwrite schematic and board: check for hand edits first.
- The `kicad` server needs `kicad-mcp-pro` installed on each machine; its board-drawing tools appear only while KiCad's board editor is open.
- **Recording:** start only on Kaszti's literal "go"; if a step before it fails, report and wait for a new "go". Ask the gain per round, change it only with acquisition stopped, then restart both streams.
- Gain differs per round: compare in volts. WAV int32 holds the 24-bit value unshifted; the scale is in the sidecar.
- Never flash the rig, never delete or edit `*.wav`, never write which pseudonym is Kaszti or Viktor.
- After any pull: `rzlab build-ui`; restart the Lab after Python changes in `tools/lab`. On the ep-laptop use Python 3.12 by its full path (`python` is Espressif's 3.11).
- Accepted decisions are hook-locked: propose a new one with `supersedes`.
