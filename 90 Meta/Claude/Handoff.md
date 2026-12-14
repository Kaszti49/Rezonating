---
type: handoff
updated: 2026-12-14
---
# Handoff

**Read this first every session.** It's the current state in under a page. Rewrite it at the end of each session; don't append.

## Where we are (2026-12-14, end of office day 1 on ep-laptop)
- **Day 1 of `walk-pass-v2` is recorded**: office lab, ground floor, laminated wood, 4 m line 1.0 m in front of the case. P1 and P2 have 60 passes each (30 normal boots, 10 slow, 10 fast, 10 socks) plus a 60 s silence at the start (`_01`) and at the end (`_24`). 0 lost samples everywhere. Which recording is which, peaks per pass and what doesn't count: `data/2026-12-14_office_lab_sessions.md`.
- Recordings that count: P2 `_03, 04, 06, 07, 09, 10, 11, 12`; P1 `_13, 15, 16, 17, 18, 19, 22, 23`. WAVs in `C:\Users\enterpartner\Rezonating-recordings\`, sidecar copies in `data/` (not committed yet).
- **Gain differs per round** (×2 to ×8, written in each sidecar's `scale` and `notes`); compare in volts, never in counts.
- Walkers were recorded **in blocks, not turns** (the team's call): expect the background to name the person more easily; check it on the silences and between passes.
- Passes were marked by `scratch/autopass.py` (live step detector → the Lab's mark API), so `src: key` means the detector. Weak passes (≈10 mV) are real: the peak depends on whether a step lands next to the case.
- The rig (`firmware/rig-s3`, `rzn-601aac`) stays flashed; **don't flash**.

## Next up
| Who | What |
| --- | --- |
| Kaszti | Say whether `_14` gets deleted too (`_20`, `_21` are deleted). Day 2 date on the same floor (about a week later); consent forms; strangers for `stranger-pass-v1` |
| Viktor | Firmware twins of `footstep_v2` and `walk_v1` (vectors in `ml/tests/vectors/`); README pin map; review `firmware/rig-s3` |
| Claude | **Retro first** (three corrections today). Footprint ID is live in the Lab (Locate page: *Who is walking*, *Check the claim*, *Enrol here* → Refit), code in `rezonating_ml.footprint` and `server/person.py`. The day-1 model was near 50/50 live on pc-10 (4 right, 4 unknown, 0 wrong of 10). Next on the ep-laptop: steady the case, enrol about 15 walks each on the spot (mixed paces), Refit, then score new walks with *Check the claim*; if confidence stays near 0.5, say so plainly and keep the claim to presence and pace. The ep-laptop has no day-1 model or WAVs unless they are copied (`%APPDATA%\rzlab\footprint.json`, `pace.json`; the Recordings folder) |

## Open questions
- Day 2 date; who the strangers are.
- `_02 _05 _08 _14` are set aside in `Recordings\_suppressed\` on pc-10 (Kaszti: "put them aside or use the good samples"); their spare `walk` passes are a second test set. Still on ep-laptop as they were.
- Day 2 plan (EXP-007 Next): turns not blocks, 3+ strangers, socks/slippers round, real-noise round, 2–3 m passes, one long walk each.
- Fix `_09`'s notes ("both in boots" on a socks round)? The labels are right.

## Open flags
- Today: F-261214-63e8, -323b, -87d1 (corrections: lead with what is happening; start only on the literal "go"; when a step before the "go" fails, report and wait for a new "go"). F-261214-893b resolved (Kaszti deleted `_20`, `_21`).
- F-261207-1700 (med): two Lab timing tests failed on pc-10 while the live Lab streamed; re-run with the Lab closed.
- Older: F-261207-5a61, -4b34, -1c8a, -46e0; F-261126-77de, -8a18, -c36e; F-261013 (sim people, Lab 4c, Exp cache), F-261101-b2c0, F-261102-f78b, F-261103-e4ed, F-261123-dab8, F-261129-ac2d.

## Watch out
- **Recording rules from today:** start only on Kaszti's literal "go"; ask the gain per round; change gain only with acquisition stopped (POST `/api/acquisition` stop, `/api/set adc.gain.0/1`, start `["adc_raw","adc_dec"]`: both streams ran before, restart both).
- WAV format: int32 holding the 24-bit value unshifted; scale is per channel in the sidecar.
- `mkbody.py` notes are capped at 500 characters; `silence.py` needs a still floor and the runner index of the timed step.
- Claude may not delete or edit `*.wav` (deny rule): don't work around it, give Kaszti the command.
- After any pull: `rzlab build-ui`; restart the Lab after Python changes in `tools/lab`.
- `python` on PATH is Espressif's 3.11; the Lab and scratch scripts use `C:\Users\enterpartner\AppData\Local\Programs\Python\Python312\python.exe`. `validate.py` skips there without `jsonschema`.
- Never write which pseudonym is Kaszti or Viktor in the repo; the name list stays in `data/private/`.
- Accepted decisions are hook-locked: propose a new one with `supersedes`.
