---
type: handoff
updated: 2026-12-07
---
# Handoff

**Read this first every session.** It's the current state in under a page. Rewrite it at the end of each session; don't append.

## Where we are (2026-12-07, end of the pc-10 rig session → continuing on ep-laptop)
- **The rig is flashed and good.** `firmware/rig-s3` (fw `bringup-0.3.0`, node `rzn-601aac`) went on over the **native USB** port; it stays on the board, so **don't flash again** on the laptop. Link check on pc-10: **adc_raw 1994.95 Hz (−0.25 %)**, 0 lost, 0 bad frames in 30 s.
- **The floor is taped** in the office: case position (two corners + FRONT) and the 4 m line 1.0 m in front of the case. Gain test and pilot recording are **not done yet**.
- **D-029 and D-030 are accepted** and coded: `rezonating_ml.walk` (cadence, slow/normal/fast, pace fit, walk vote, `unknown` threshold, vectors `walk_v1.json`), pack `footstep-id` 0.0.3 (labels P1, P2, unknown; output `pace`). The Lab's Locate and Home pages show "walker · pace (steps/min)"; the walker stays empty until a person model exists (two recorded days), the pace word appears once `pace.json` exists.
- `footstep_v2` (D-028) is in `ml/` with vectors. Firmware twins of `footstep_v2` and `walk_v1` aren't written.

## The pilot on ep-laptop, step by step
1. `git pull`, then `rzlab build-ui` (or the launcher's setup). Python 3.12 for the Lab; `python` on PATH there is Espressif's 3.11.
2. **One cable only, in the board's native USB port** (Device Manager: "USB Serial Device", VID 303A). Not the UART port, never both (F-261123-dab8). The COM number will differ from pc-10's COM41.
3. Start the Lab with the **Rezonating Lab** shortcut (app window, not a browser tab); it connects the node itself. Check the Record page has a data root on this machine.
4. **Gain test:** case on its tape. Kaszti stamps firmly 5× on the line next to the case; Claude reads `GET /api/view/levels` (peak, `clipped`) at the current gain ×4 (±300 mV) and picks the highest gain with clear headroom (Device page, gain per channel; change it only with acquisition stopped, else ERR 5). Check again at that gain, write it in the session notes and keep it for every session.
5. **Record:** Record page, protocol `walk-pass-v2`, person **P1 only** → 60 passes + 2 × 60 s silence, about 20–25 min. Space (or the phone) at the start and end of every pass; stumbles marked `bad` and walked again. Notes: floor, shoes, gain, the 1.0 m distance.
6. **Score (Claude writes the script, in `scratch/` first):** per pass, steps on both channels? `footstep_v2` features finite and not dominated by one band? Cadence per pass → `fit_pace_model` → pace right per pass (**in-sample**: one day sets and scores the limits). Write the fitted model to `%APPDATA%\rzlab\pace.json` on the laptop so the Lab shows the pace word. Experiment note in `50 Experiments`.

## Next up
| Who | What |
| --- | --- |
| Kaszti + Claude | Pilot on ep-laptop (above) |
| Kaszti | Consent forms; office day 1 and day 2 dates (proposed Mon 2026-12-14, then about a week later); strangers for `stranger-pass-v1` (at least 3) |
| Viktor | Firmware twins of `footstep_v2` and `walk_v1` (vectors in `ml/tests/vectors/`); README pin map vs the hackathon guide; review `firmware/rig-s3` |
| Claude | Pilot scoring script and EXP note; then a scorer for two days (train A / test B, walk vote, unknown threshold from day A only, leak check on the silences). Old: distance series scoring, `_01`–`_04` sidecar positions |

## Open questions
- Office day 1 and day 2 dates; who the strangers are.
- Does ep-laptop have a data root set for recordings?
- Should FootprintID be converted to WAV + sidecar or stay read directly?

## Open flags
- New: F-261207-1700 (med): two Lab timing tests (`test_runner_produces_90_labelled_passes_per_person`, `test_websocket_sends_binary_frames…`) failed on pc-10 every run, also on the old code, while the live Lab streamed; re-run with the Lab closed. F-261207-5a61 (verify PASS note).
- `retro-due` says due only because of F-261207-2891, which I logged as a `note` by mistake (no person corrected me); it's resolved. No retro needed for it.
- Older: F-261207-4b34, -1c8a, -46e0; F-261126-77de, -8a18, -c36e; Lab 4c, sim people, Lab 7, F-261101-b2c0, F-261102-f78b, F-261103-e4ed, F-261123-dab8, F-261129-ac2d.

## Watch out
- **Building from Claude's Bash tool:** `powershell -Command "eim run 'idf.py …'"` inherits Git Bash's `MSYSTEM`, and idf.py then builds **nothing** with exit 0. Use a `.ps1` that runs `Remove-Item Env:MSYSTEM` first, via `powershell -File`. Check the `.bin` timestamp.
- `rzlab tail` asks for all streams by default and stops ("no stream [2]") on the rig: use `--streams adc_raw,adc_dec`.
- The UART text boot report is only on the UART port; the rate and loss counters come over the link too (Lab status, `rzlab tail`).
- After any pull: `rzlab build-ui`. Restart the Lab after Python changes in `tools/lab` (the server doesn't reload).
- Never write which pseudonym is Kaszti or Viktor in the repo; the name list stays in `data/private/`.
- Known Lab test failures: two symlink tests (pc-10 and ep-laptop), `test_soak_end_to_end_smoke` (pc-10), plus F-261207-1700.
- Accepted decisions are hook-locked: propose a new one with `supersedes`.
