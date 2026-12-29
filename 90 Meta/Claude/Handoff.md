---
type: handoff
updated: 2026-12-29
---
# Handoff

**Read this first every session.** It's the current state in under a page. Rewrite it at the end of each session; don't append.

## Now: repair the rig at the company, no recordings before that (F-261229-8cad)
The S3 rig (`rzn-601aac`) loses about 24 % of its samples: the ADC's answers arrive with wrong bits (`crc_err`). It was 16 % before the new firmware, 18 % after it, 24 % after Kaszti reseated the wires. The same board and SPI settings lost 0 on 2026-11-23 and 2026-12-14, so wiring is suspected, not proven.
1. **`git pull` first:** the one-geophone change is code commit `0fafff5`. Check that `firmware/bringup-esp32/main/rig.h` has `RIG_N_CH` before building anywhere else.
2. USB unplugged: check the joints and wires between the Click and the ESP32: SCK 12, SDO 13, SDI 14, CS1 11, GND, 3V3. A soldered wire was loose on 2026-11-24 ([[EXP-011 Hand taps left and right at home]]); ask which one and whether it was repaired.
3. Read the text report on the UART/COM port at 115200. Good: `ID=0x2205 PASS`, `lost=0`, `crc_err` not growing.
4. Still bad: `scratch/rig-crc-sweep/README.md` counts errors per SPI speed (never run yet; ask before flashing).
5. Tap the geophone: `ch1(screw CH2)` must jump. Not confirmed yet.
6. Move the cable to the native **USB** port and test one recording. The one-channel link has never run on the board.

## Then: Kaszti records at home, from a laptop
45 recordings alone: first floor wood, ground floor wood, ground floor tiles; barefoot, socks, slippers, normal shoes, boots; slow, normal, fast; 10 passes each. Site "Kaszti's Home". Protocol: `docs/protocols/home-walks-v1.md`. **One bare geophone, no case**, upright on the floor (not on a desk).

**Prepare the laptop, then open the app, without being asked for each step** (PowerShell, repo root):
1. `git status`, `git pull --rebase` (local changes or a conflict: stop and ask), close an open Lab window, then `.venv\Scripts\rzlab.exe build-ui`. No `.venv`: `powershell -ExecutionPolicy Bypass -File tools\lab\launcher\Setup-RezonatingLab.ps1`.
2. `%APPDATA%\rzlab\config.toml` must name an existing data root outside the repo (desktop-pesf02l: `C:\Users\Dell\Rezonating-recordings`, ep-laptop: `C:\Users\enterpartner\Rezonating-recordings`).
3. Rig in the native USB port **before** the app opens. Open the Lab as its own window, never as a browser tab:
   `Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','tools\lab\launcher\Start-RezonatingLab.ps1','-Page','walks'`
4. `Invoke-RestMethod http://127.0.0.1:8765/api/state`: `connected`, not a simulator, one channel. Then **Set x2** on the page (the board starts at x4).

**Then tell Kaszti:** 4 m line, 1 m in front of the geophone; one trial per floor first. Kaszti presses Record, not Claude. High beep = go; after each pass stand still until the short beep; it stops after pass 10.
**After the trial:** check the 10 walks on the Review page. Missed passes: tune `MIN_THRESHOLD_V` or `MIN_PASS_S` in `recorder/walks.py`. **Don't commit the sidecars** until Kaszti has decided about the public repo.

## Where we are (2026-12-29)
**Rig and Lab**
- Rig firmware `bringup-0.4.0` (flashed): one channel, screw CH2. Older recordings have two channels.
- **Walks** page: verified with the simulator only, limits in-sample on 2026-12-14. No home recording exists.
- Locate, Home's step tiles and live person ID need two geophones, so they do nothing on this rig. Person ID from one channel is still to be built.

**Rezon case** ([[Make the Rezon case]], `hardware/rezon/case/README.md`)
- Kaszti found a machinist (milling, turning). Revision A is ready to send: `hardware/rezon/case/out/rezon-burkolat-RZ-C-revA.zip` (11 Hungarian A3 sheets, STEP files). Aluminium base, POM top, three hidden screws, three steel feet ([[D-037 Rezon case is an aluminium base with a POM top]], proposed). 0 clashes with the board model; nothing made or tested.
- **Before machining:** the 25.5 mm geophone bore is confirmed by Kaszti; still confirm the SM-24's height (drawn depth 32.5 assumes 32), choose the M3 insert, one sample set first.

**Rezon board** ([[Design the Rezon board]], `hardware/rezon/README.md`)
- Vision confirmed by Kaszti: Rezonating is the brand, **Rezon** the product: one geophone, fall + person ID, no localization, USB-C powered, light ring, "I'm OK" button, notification and call over Wi-Fi. D-034 and D-035 are proposed.
- **Revision B approved by Viktor, layout included** (reported by Kaszti). Round, 34.5 mm, 4 layers, 60 parts; ERC 0, DRC 0 errors and 2 explained warnings. Nothing ordered, no hardware tested.
- **For technicians:** `hardware/rezon/rezon-revB-muszaki-leiras-hu.pdf` (Hungarian, 21 pages, read and OK'd by Kaszti). Its cover still says B is not reviewed: regenerate it (source HTML was in the desktop scratchpad, not in git).
- **Concept product model:** `hardware/rezon/blender/` (Blender 5.1): graphite case with copper-tone ring, the real board, geophone, wires, USB-C cable and charger; frame 10 assembled, 60 exploded; scene property `cutaway`; six renders. The case is a concept, not a checked design.
- Not done: assembly panel, stock and prices, order files.

**Person ID** ([[footstep-id]])
- Kaszti reports **over 85 % live**, P1 and P2 in turns ([[EXP-008 Enrolled on the spot, taking turns]]). **Unclear:** the ep-laptop note says both enrolment sets were deleted, no `footprint.json` existed, and slow walks read too fast a cadence. Ask which came first.
- [[EXP-009 More walks or more variety]]: little gain after 15–20 walks of one kind; socks need their own walks.
- Final goal: any floor, five people at once, one geophone ([[D-036 Footstep-id works on any floor and in a crowd of five]], proposed; [[EXP-010 Known walker in a simulated crowd]]).

## Next up
| Who | What |
| --- | --- |
| Kaszti | **Repair the rig's wiring (with Viktor).** Say if `CLAUDE.md` may call the bench rig one geophone on CH2. Confirm the SM-24's height and send the case ZIP for a quote. Say which run the 85 % comes from; copy `footprint_check.jsonl`, `footprint_enrol.jsonl`, `footprint.json`, `pace.json` from `%APPDATA%\rzlab\` on the ep-laptop. Accept or change D-034 to D-037. Day 2 date, consent forms, strangers. Decide about `RezonFallDetector` on pc-10 |
| Viktor | Firmware twins of `footstep_v2` and `walk_v1` (`ml/tests/vectors/`); README pin map; review `firmware/rig-s3` (one-channel change). Check which SM-24 terminal is + (the Blender model doesn't claim it) |
| Claude | **Retro is due** (high flag). If the SM-24 isn't 32 mm high, change the case depth. Next: assembly panel, stock and prices, order files (a person approves the order); regenerate the PDF cover. Fill in EXP-008; on day 2 score the unchanged model first |

## Open questions
- The GitHub repo is public, against D-009 and D-012; and sidecars of a one-person home set show whose pseudonym it is. Kaszti decides before they are committed.
- Offline alert instead of a built-in UPS: parked by Viktor ([[Offline alert instead of a built-in UPS]]); tell Kaszti.
- D-036: is a short training walk on a new floor allowed, which accuracy counts, what belongs to Year 1?
- Delete `_14` too? `_02 _05 _08 _14` are set aside in `Recordings\_suppressed\` on pc-10.
- Day 2 (EXP-007 Next): turns not blocks, 3+ strangers, socks round, real-noise round.

## Open flags (24)
- **F-261229-8cad (high): the rig loses samples, see Now.**
- F-261207-1700 (med): two Lab timing tests failed while the live Lab streamed; re-run with the Lab closed.
- Older ones: `python .claude/scripts/ledger.py list --open`.

## Watch out
- **desktop-pesf02l:** an old change (OTIO table calibration, 2026-11-30) is in a named `git stash`; it conflicts with main.
- **desktop-o8pjtu7** (used 2026-12-25) has no row in [[Workstations]]. The firmware build check is skipped there (F-261101-b2c0), and its Lab UI build is stale.
- **Blender model:** in the cutaway render the "Board ledges" leader ends on the USB plug (the ledge is behind it); the exploded view is right. Rebuilding (`blender --background --factory-startup --python build_rezon_concept.py -- rezon_parts.json <dir>`) overwrites the `.blend` and renders.
- **desktop-db0e1qv:** old local commits are on branch `backup/desktop-2026-11-30` (not pushed). KiCad 10.0.8 is installed here; `kicad-mcp-pro` is not.
- The scripts in `hardware/rezon/scripts/` overwrite schematic and board: check for hand edits first.
- **Recording:** follow "Guiding a live recording" in the `ml-training` playbook. Ask the gain per round, change it only with acquisition stopped.
- Gain differs per round: compare in volts. WAV int32 holds the 24-bit value unshifted; the scale is in the sidecar.
- Never flash the rig, never delete or edit `*.wav`, never write which pseudonym is Kaszti or Viktor.
- After any pull: `rzlab build-ui`; restart the Lab after Python changes in `tools/lab`.
- Accepted decisions are hook-locked: propose a new one with `supersedes`.
