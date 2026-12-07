---
type: handoff
updated: 2026-12-07
---
# Handoff

**Read this first every session.** It's the current state in under a page. Rewrite it at the end of each session; don't append.

## Where we are (2026-12-07, pc-10, work day)
- **Footstep person ID has started.** Goal (Kaszti, D-029 proposed): the device knows **Kaszti and Viktor**, everyone else is `unknown`; ≥ 85 % per walk for both (known named right, strangers `unknown`), one walker at a time, trained on one day and tested on another. It also shows the **pace**, slow, normal or fast, from the time between steps (D-030 proposed). D-026, D-027, D-028 are accepted.
- **No new hardware needed.** Research in [[Footstep person ID methods]]: all main papers use SM-24 geophones; the method is step → 5 Hz band spectrum → classifier → vote over the walk → reject when unsure.
- **Features:** `footstep_v2` (D-028, forty 5 Hz bands 0–200 Hz) is in `rezonating_ml` with test vectors; `packs/footstep-id/pack.json` 0.0.2 uses it. The firmware twin isn't written (no `firmware/components/features` yet).
- **EXP-006** (public FootprintID data): 5 Hz bands beat `footstep_v1` clearly; the absolute numbers are inflated by a session leak (quiet windows name the person 41–53 %). Our own number comes from our floor.
- **Protocols:** `walk-pass-v2` for P1 and P2 (taking turns, 60 passes each per day, about 40 min) and `stranger-pass-v1` for strangers (16 passes each, everyone takes turns). Taped case position and a 4 m line 1.0 m in front of the case.
- **Retro 2026-W50 done:** P-004 (session start warns about a stale Lab UI) and P-005 (say what failed before retrying) applied.

## Next up
| Who | What |
| --- | --- |
| Kaszti or Viktor | Accept D-029 and D-030 in Obsidian (or say what to change) |
| Kaszti | Plug the rig into pc-10; with Claude: flash `firmware/rig-s3`, `rzlab build-ui`, pilot recording (`walk-pass-v2`, Kaszti alone, about 20 min). Consent forms for strangers |
| Kaszti + Viktor | Office day 1 and day 2 with `walk-pass-v2`, a few days apart; strangers with `stranger-pass-v1` the same days (at least 3) |
| Viktor | Firmware README pin map vs the hackathon guide; review `firmware/rig-s3`; later the firmware twin of `footstep_v2` |
| Claude | After D-029/D-030: pack labels P1, P2, unknown; pace from cadence; walk vote and reject threshold in `ml/`; score the pilot. Old items: distance series scoring, `_01`–`_04` sidecar positions |

## Open questions
- The pilot and office dates (proposed: pilot Tue 2026-12-08, day 1 Mon 2026-12-14, day 2 about a week later).
- Who are the strangers, and are they available on the office days?
- Should FootprintID be converted to WAV + sidecar (needs invented node fields) or stay read directly?

## Open flags
- New: F-261207-4b34, F-261207-1c8a (verify PASS notes), F-261207-46e0 (Kaszti's goal change, logged as a note).
- From 2026-11-26: F-261126-77de (med, soak start-up host losses), F-261126-8a18 (soak measures the venv stub), F-261126-c36e (re-save the good state).
- Older: Lab 4c, sim people, Lab 7, F-261101-b2c0, F-261102-f78b, F-261103-e4ed, F-261123-dab8, F-261129-ac2d.

## Watch out
- **Board cables:** the rig flashes over the **UART/COM** USB-C port (CH343) and streams to the Lab over the **native USB** port (`303A:1001`). Check the board's power paths before advising two host cables at once (F-261123-dab8).
- Build and flash from PowerShell with `eim run "idf.py ..."`; idf.py refuses Git Bash. `!` commands run in Git Bash.
- After any pull: `rzlab build-ui`; session start now says when the build is stale (P-004). pc-10's build is older than the 2026-11-29 web commit.
- Never write which pseudonym is Kaszti or Viktor in the repo; the name list stays in `data/private/`.
- Known Lab test failures on pc-10: two symlink tests, `test_soak_end_to_end_smoke`.
- FootprintID data lives on the data root under `public/footprintid/` (pc-10 only).
- Accepted decisions are hook-locked: propose a new one with `supersedes`.
