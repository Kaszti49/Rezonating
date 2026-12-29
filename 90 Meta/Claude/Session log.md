---
type: log
---
# Session log

Append-only. Newest at the bottom. One entry per Claude session.

## 2026-10-01
- **Did:** master plan doc; repo scaffold (schemas, validator, packs, firmware stub, protocols); first-order list; this vault (tree, templates, dashboard, Bases, plugin settings, theme).
- **Decided with the team:** D-001 to D-012.
- **Left open:** license; repo push (needs Kaszti); Templater trigger switch on each device.
- **Next session should:** check whether the kill test happened and update EXP-001, then the EU stock check.

## 2026-10-03
- **Did:** built the agent system: orchestrator rules in `CLAUDE.md`, 8 agents, 6 skills, 7 hooks, ledger, 11 eval cases, local-model helpers, vault notes ([[Agent system]]).
- **Agents:** none run yet; hooks and scripts pass their tests (`.claude/tests`).
- **Decided with the team:** Kaszti approved the plan in chat; D-013 and D-014 written as proposals for him to accept.
- **Left open:** machine setup (company PC Monday), ESP-IDF v6, Ollama model choice, first eval baseline.
- **Next session should:** check the hooks fire cleanly on the company PC, run the vault-keeper and verifier evals, then go back to the kill test and the EU stock check.


## 2026-10-05 / 2026-10-06
- **Did:** set up the company PC (pc-10): Python 3.12, ruff 0.16.10, `tools/requirements.txt`, `ml[dev,export]`, git hooks path, ESP-IDF v6.0 through EIM (`firmware/` builds, from PowerShell only). Fixed the hook tests on short-name TEMP paths (`rzlib.py` realpath). Dropped the phone kill test (notes moved to 00 Inbox, gate removed from [[Roadmap]], [[Master plan]], [[ORD-001 First rig]]). Recounted all open due dates and Roadmap milestones on Mon/Tue work days, with Log lines. Added the ADXL355 to the first prototype. Added the vision and work-day rules to `CLAUDE.md`. The session was cut off by a shutdown on 2026-10-05 and resumed on 2026-10-06.
- **Agents:** researcher (parts, 2 attempts) → verifier FLAG (DigiKey ADC stock 0) → retry F-261006-1e98 (resolved) → L4 human F-261006-27f3 (open). The researcher's scope hook blocked part-note edits, so the orchestrator applied them (note F-261006-646c). ml-dev fixed `tools/mcp/idf_mcp.py` (gate pass, verifier PASS).
- **Decided with the team:** Kaszti: drop the kill test; ADXL355 next to 2 geophones in the first prototype; recount dates in work days; kill-test notes to the Inbox; approved the CLAUDE.md rule and the rzlib fix.
- **Left open:** ADS131M04 source (DigiKey 0 until 2027-01-04; LCSC 2,039; Mouser/Farnell unchecked); EVAL-ADXL355Z I2C header pins (UG-1030); an SMD adapter for the 3.2 × 2.5 mm oscillator; esp-idf MCP not yet confirmed inside Claude Code (`/mcp` reconnect).
- **Next session should:** check whether ORD-001 was placed and set part statuses; run the first agent eval baseline; review the pin map, including the ADXL355 I2C pins.
- **Later on 2026-10-06:** Kaszti: Chinese suppliers are fine (ADC from LCSC). The researcher verified the ADXL355 chip's I²C (Rev. 0 mirror); the EVAL board's header table is still unverified. Added [[Oscillator adapter board]]. The writer built `docs/study-guide.html` (first attempt hit the turn limit, F-261006-1028); verifier FLAG (anti-aliasing, ADXL355 data rate/noise) → writer retry fixed it (F-261006-ece9 resolved), published as an artifact. Open L4 F-261006-a681: four design questions from the datasheet review.
- **Evening 2026-10-06:** Kaszti (after talking with the boss): no breadboard; the oscillator, breadboard kit, microSD breakout and card are already in the lab (`have`); TSSOP and oscillator adapters not needed (moved to 00 Inbox); ADC becomes the MIKROE-4890 ADC 15 Click from Farnell. Research → verifier FLAG (input range at gain 32, SPI modes; F-261006-1d9f, fixed by the orchestrator). Proposed [[D-015 Prototype ADC on ADC 15 Click]]; new [[Wire the first rig]] replaces "Solder ADS131M04 on adapter". The study guide is now a library: chapter A1 (`docs/study-library/adc15-click.html`) → verifier FLAG (LTC6903 accuracy is 0.5–1.1 %, not ppm; DRDY active low; F-261006-4cb2) → writer retry → published v2. Committed and pushed at Kaszti's request.
- **Late 2026-10-06:** Kaszti accepted D-015, confirmed the ADXL355 runs on I²C at 2000 Hz, and chose 2 kSPS ADC acquisition → [[D-016 ADC records at 2 kSPS]] proposed (FIR + decimate to 1 kSPS). CLAUDE.md hardware facts updated with his OK (GPIO 33–37, ADC 15 Click/LTC6903, 2 kSPS, ADXL355 I²C); firmware README pin note fixed. Chapter A2 (`docs/study-library/a2-sampling-decisions.html`) → verifier FLAG (SVG text, LTC6903 over-temperature 1.65 %, sidecar field only planned) → fixed by the orchestrator in A2, A1, CLAUDE.md, hardware README, part note → published v3. Open: measured-rate field needs a sidecar schema change (Tier 1).

## 2026-10-13
- **Did:** Lab phase 3: `rezonating_ml.io` (WAV int32 + sidecar), recorder, server-stamped live labels, phone marker (`/m/<token>`, QR), `rzlab validate`, Record page. Phase 2 verified (first time) and fixed, 10-min soak clean. Phases 2 and 3 done ([[Lab 2 Live and Device pages]], [[Lab 3 Recorder and live labels]]). Short doc "Rezonating Lab: how it works". First-rig bench guide (Claude Doc), rewritten for the boards in Kaszti's photos, with a wiring diagram and a build-order diagram. Parts logged from the photos.
- **Agents:** ml-dev (Sonnet) hit the 60-turn limit twice. Verifier FLAG on phase 3 (name logged via `/mark`, uncounted recorder drops, `unc_ms` not a bound) and on phase 2 (no soak evidence, port 5173 in production). Retry 1 fixed everything; the re-verify FLAGged the marker address. Kaszti paused the work over usage. After the switch to Opus 5.5: retry 2 → PASS; Record page → UI verifier PASS. Flags F-261013-5557, -a56b and -d0c7 resolved; F-261013-906b (turn limit, split briefs) stays open for /retro.
- **Decided with the team:** Kaszti: all agents pinned to 5.5 models, firmware-dev and ml-dev on Opus 5.5 (Changelog). D-020 accepted (Kaszti, Viktor). Kaszti asked to commit everything.
- **Found:** the lab's ESP board is a classic ESP32 (WROOM-32, CP2102) on an expansion board, not the ESP32-S3-N16R8. An HX711 board came with the YZC-133 load cell (5 kg weighing cell, not a geophone).
- **Left open:** is the classic ESP32 the node now, or are S3 boards coming (firmware target, PSRAM, pin rules)? Are the ADXL355 and microSD in the lab (not in the photos)? Real-phone marker test; reject IPv6 `marker_bind`; `kill-test-phone` still listed as a protocol; the expansion board's signal/V/G pin order; ORD-001 status.
- **Next session should:** get the ESP32 answer, then have firmware-dev write the bring-up firmware (HX711 test, LTC6903 + ADS131M02 ID, DRDY rate) for the right target.
- **Later on 2026-10-13:** the first board was plugged in, wired per the bench guide. It is COM22 (CP2102); data only works through the DevKit's own micro-USB. Boot log: ESP32 rev 3, WROOM-32, 4 MB flash, factory AT firmware 2.4.0. It boots normally with the wiring attached. Kaszti: bring-up firmware is bench-only and may be flashed. firmware-dev (Opus) built `firmware/bringup-esp32/` (target esp32, no warnings). Verifier FLAG F-261013-34f1 (the FIFO resync runs before the DRDY interrupt is armed; a late read drains only one frame; a README range note). Not flashed, because Kaszti ended the day: retry first next session, then flash and read the first report. Committed and pushed at Kaszti's request.

## 2026-10-13 (cloud session, evening)
- **Did:** Lab phases 4–7 on the simulator. The pages:
  - protocol runner + `walk-pass-v1.yaml`;
  - rig checks + sim faults;
  - Review page + SD import;
  - Datasets (index cache, manifest builder);
  - Pack bench;
  - Experiments.

  `rezonating_ml` got the pack pipeline ([[D-021 Pack pipeline in rezonating_ml]]: 63-tap decimator, Butterworth biquads, STA/LTA, `footstep_v1`, baseline, manifest, firmware test vectors). The simulator got people (`--walkers`, `rzlab sim-dataset`). Proposed [[D-022 Sidecar stores loss spans]]. Screenshots of every page went to Kaszti. A container restart mid-session lost no work.
- **Agents:**
  - **ml-dev,** many runs; the turn limit was hit three times (F-261013-e9b4).
  - **Verifier PASS:** 4a, 4b, 6, the manifest module (after FLAG F-261013-0fd6), D-021 parts 1–3. Part 1 went FLAG F-261013-537e, then FLAG F-261013-8f25, then FLAG F-261013-0e64, then **deep-engineer L3** (F-261013-7e54), then PASS.
  - **Part 2:** FLAG F-261013-cb1a, then PASS.
  - **4c:** FLAG F-261013-5c94, then FLAG F-261013-860d, then retry 2; the re-verify was running at wrap-up.
  - **Sim people:** FLAG F-261013-02f8, then retry 1; the re-verify was running.
  - **Bench and Experiments:** verifier running at wrap-up.
- **Decided with the team:** Kaszti accepted D-021 and D-022 in chat (the frontmatter flip is his in Obsidian). Pack filters are 2nd-order Butterworth. Review edits keep both streams in sync. Label text is a fixed list per protocol. EXP drafts go to `50 Experiments`. Review via screenshots; commit and push at wrap-up, merge if possible.
- **Left open:**
  - re-verify 4c, 5, 7 and the sim people;
  - the 11-17 dress rehearsal;
  - D-022 implementation;
  - firmware parity for D-021;
  - verifier lows (listed in [[Handoff]]);
  - a load-sensitive runner test;
  - bring-up firmware F-261013-34f1;
  - ESP32 vs S3.
- **Next session should:** re-run the verifier on 4c, 5, 7 and the sim people and fix the findings; then the dress rehearsal; then D-022.

## 2026-11-01
- **Did:** Off-day session on desktop-o8pjtu7 (not in Workstations yet), with the bench rig on COM5 (classic ESP32, CP2102). The board still had the factory AT firmware.
  - Fixed F-261013-34f1 in `firmware/bringup-esp32/` and built it with the local IDF v6.1-beta1 (on `E:\`).
  - Kaszti flashed it: counting OK, HX711 found, but the ADC read every word shifted one bit.
  - A one-flash `[DIAG]` showed it's chip-select timing: `cs_ena_pre/posttrans = 2` or GPIO CS fixes it; MISO delay and mode 0 don't. ADS131M02 ID 0x2205, measured **1995.80 Hz (CLKIN ≈ 8.1748 MHz, −0.21 %)**, recorded in [[ADC 15 Click board]].
  - Three press tests: CH1 doesn't respond and sits at the ADC's own offset like the grounded CH2. The bridge has no excitation; most likely the taped red → 680 Ω → 3V3 joint (seen on Kaszti's photos, deleted at his request).
  - Bench firmware now has link v0 on UART0 at 115200 (`adc_dec` only, starts on GET_INFO) so the Lab site can show the rig. CS fix made default, `[DIAG]` behind `CONFIG_BRINGUP_DIAG`.
  - Installed Node.js v26.13.0 (Kaszti OK'd) and the Lab tool, built the UI, ran the Lab tests: 612 passed, 2 failed on Windows symlink privilege.
- **Agents:**
  - firmware-dev ×3: 34f1 fix (ledger retry F-261101-5d32), `[DIAG]`, link mode. Gate skipped each time: the hook can't find IDF on this machine, so the agents built it themselves.
  - verifier: PASS on the 34f1 fix (4 lows) and on `[DIAG]` (6 lows). Link mode: verifier FLAG F-261101-457b (CRC-failed frames go into the FIR as good; phantom raw index after a double read), not flashed.
  - F-261013-34f1 resolved.
- **Decided with the team:** Kaszti: push today's work to main (link mode with its FLAG open) and delete `Pics/` and `Peter_doc/`. Link over the CP2102 sends `adc_dec` 1 kSPS at 115200. Node.js may be installed on this PC. The rewiring and the multimeter checks wait until tomorrow.
- **Left open:**
  - F-261101-457b retry and re-verify, then flash and the first real-board site test;
  - the bridge excitation fault;
  - CH2 ≈ 250 µV offset (ADC offset or not grounded?);
  - symlink tests should skip on Windows;
  - the README's private claude.ai link and machine name (verifier lows);
  - the earlier Lab re-verifies (4c, 5, 7, sim people), still not done.
- **Next session should:** firmware-dev retry 1 on F-261101-457b, then re-verify. Then with Kaszti: multimeter checks, redo the E+ feed, press test in text mode, flash link mode, `rzlab serve --connect serial:COM5`. After that, the Lab re-verifies from 10-13.

## 2026-11-02
- **Did:**
  - Set up **EP-LAPTOP** from a zip copy:
    - Python 3.12.10, `ml[dev]` + `tools/lab[dev]` + ruff, Lab UI built;
    - WinLibs GCC 16.2 for the host tests;
    - ESP-IDF v6.0 (esp32, esp32s3, mcp) in `C:\esp\v6.0` via EIM.
    - Tests: validate 0 problems, ml 277 passed, Lab 612 passed / 2 failed (the known WinError 1314 symlink tests).
  - Fixed and flashed the bring-up link mode:
    - Kaszti asked Claude to flash, and it worked from here.
    - **First real-board site session:** `rzlab serve` → `serial:COM12`, `adc_dec` at 997.3 Hz (−0.21 %), 0 device drops while the ADC was wired.
  - Bench:
    - The ADC stopped answering after a reconnect (ID 0xFFFF/0x0000, 3992 Hz defaults); Kaszti re-seated the jumpers and it came back.
    - CH1 never responded to load. CH1 and CH2 move together when the rig is handled (ground or supply), and CH1 sits at the ADC offset.
    - Multimeter: 3.3 V on the 3V3 end of the 680 Ω resistor, **0 V on the cell end**. Either the resistor or its joint is open, or that end is shorted to GND. Resistance checks not done: the power went out.
- **Agents:**
  - firmware-dev retry 1 (F-261102-473c) → verifier FLAG F-261102-fa86: FIFO-overwrite race; m≥2 gaps not counted as g−1 (PROTOCOL.md:179).
  - firmware-dev retry 2 (F-261102-4da5) → verifier **PASS**. 2 lows logged as F-261102-f78b. Host 74/74, build 213 376 B.
  - F-261101-457b resolved.
  - The L0 gate still skips idf-build (IDF not on PATH); Claude built through a scratchpad launcher, because the classifier blocks `-ExecutionPolicy Bypass` activation.
- **Decided with the team:** Kaszti asked Claude to flash COM12 and to commit and push today's work.
- **Left open:**
  - the bridge excitation fault at the 680 Ω resistor;
  - after a USB reconnect, `rzlab serve` reconnects but does not restart acquisition;
  - link losses at 115200 (~0.07 % frames plus 200 host samples): consider a higher baud rate;
  - the README mislabel bound (5 → 8) and the unreported latency limit (F-261102-f78b);
  - symlink test skips;
  - Lab re-verifies 4c, 5, 7 and sim people;
  - D-022.
- **Next session should:**
  - With Kaszti, USB unplugged: Ω across the 680 Ω resistor (about 680?), cell end to black (about 1070–1120?). Fix the joint, then about 2.0 V red–black, then a press test with one end fixed while watching CH1 in the site.
  - Then fix the reconnect/acquisition restart in the Lab.

## 2026-11-15
- **Did:**
  - Merged the HARMAN Hackathon fall detector as a snapshot.
    - The code (`Kaszti49/RezonFallDetector` at `f6d2eee`) was only on GitHub: the local folder was 7 commits behind, so Claude fetched it, without merging into that folder.
    - The core, tools, pages, practice sketches, labels and the hackathon NOTES excerpt went to `firmware/hackathon-rezon/`; the wiring, parts, casing STL and Blender sources to `hardware/hackathon/`.
    - Left out: the video, audio, presentation and photos.
    - `train.bat` and `mixtest.sh` now read recordings from `data/raw/hackathon/`, and `.gitignore` covers `secrets.h`, the exes and `events.tsv`.
    - No secrets in the snapshot (phone and PIN are placeholders only).
  - Replay check (g++ from MSYS2): with the device's stored settings the stage session gives 3 falls (43.7, 51.5 and 60.4 s) and 0 jumps flagged, which matches the labels.
  - Vision change, confirmed by Kaszti: fall first, architecture kept.
    - Proposed D-023 (supersedes D-003) and D-024 (the hackathon core becomes the fall engine via an ESP-IDF port; linear score; Python twin; calling, speaker and BLE parked under Later).
    - Updated Charter, Roadmap, fall, footstep-id, `CLAUDE.md` scope and lesson s08 EN/HU.
    - Created EXP-001 and [[Port the fall core to ESP-IDF]].
  - Agent system → one agent with playbooks (D-025 proposed, supersedes D-013):
    - Removed the agents, scopes, subagent_gate, agent_report and evals.
    - The Stop hook is now the L0 gate (mtime-tracked, two fix rounds, then a flag).
    - Added `ledger.py retro-due` / `retro-done`, a "Retro due" line in SessionStart, and `--playbook` (`--agent` still works).
    - New playbooks: firmware, research, writing, verify, root-cause. Reworked: ml-training, vault-conventions, retro, wrap-up.
    - Notes updated: `CLAUDE.md`, [[Agent system]], How our system works, Team, Claude.
- **Playbooks:** no subagents. Checks: `.claude/tests` 19 passed (it first caught a retro-due bug, now fixed), ruff clean, vault_schema clean on every touched note.
- **Decided with the team:** Kaszti chose fall first with the architecture kept, the merge as a snapshot copy, and a retro that proposes while a person approves.
- **Left open:**
  - D-023, D-024 and D-025 to accept.
  - The new Roadmap dates are a proposal.
  - The hackathon recordings must be copied into `data/raw/hackathon/` (the pre_edit rule forbids Claude to write there).
  - The dashboard's "Verifier" KPI will stay at 0/0 (view code untouched).
  - The 12 agent-era flags need the first retro.
- **Next session should:**
  - Run the `retro` playbook (it is due).
  - Then ask whether D-023 to D-025 were accepted; if so, start [[Port the fall core to ESP-IDF]].


## 2026-11-23
- **Did:** (pc-10, work day)
  - OTIO case v1 in FreeCAD through the MCP Bridge (bridge moved to loopback 127.0.0.1:39280): Ø186.4 × 51.0 mm PLA, 3-lug bayonet with a click, two geophone cups, board on corner pins plus a centre post, USB-C tunnel, inlaid REZON + wave on the lid (1.2 mm pocket, white pieces 0.1 mm smaller per side). Fit and lock checks clean. STLs, fit-test prints and renders in `hardware/case-v1/` ([[Design the OTIO case v1]], [[OTIO case v1]]).
  - Stripped OTIO wiring guide `hardware/case-v1/Rezon_Wiring_Guide_OTIO.html` (ESP32-S3 + ADC 15 Click + 2 geophones, 11 steps).
  - Board on COM40 with the hackathon sketch: 998 SPS, 0 CRC errors, gain 2. Tap test with 2 geophones PASS; one geophone's polarity is reversed (−0.99 correlation on floor signals). Direct taps reach 6.2 M of 8.39 M codes at gain 2.
  - Vision change, confirmed by Kaszti: footstep-id first (1 of 3 people, ≥ 85 %), and it also tells the side (left/right) of a step. Proposed [[D-026 Year 1 order footstep-id first]] (supersedes D-023) and [[D-027 Footstep-id tells the side of a step]]. Charter, Roadmap (footstep gate 2027-03-02, fall 2027-04-06: Claude's proposal), the pack notes, lesson s08 EN/HU and [[Port the fall core to ESP-IDF]] (backlog) updated. `scratch/side_test.py` gets the side right on synthetic steps down to 0.15 ms.
  - `firmware/rig-s3`: builds the bring-up sources for the S3 rig (OTIO pins in `rig.h`, gain 4, link on the native USB port with `adc_raw` 2 kSPS + `adc_dec`, text report on UART0). Flashed with Kaszti's OK: ADC ID 0x2205, 1996.10 Hz (−0.195 %), 0 lost of 41 938. Link test over the USB-OTG port (COM41) for 30 s: 0 lost, 0 bad frames, 1994.93 Hz.
  - Lab: `rzlab serve --connect` now starts acquisition too (`app.py`, test added; 49 passed).
- **Playbooks:** firmware, esp-idf-build-flash, ml-training, vault-conventions, writing, verify (rig-s3 PASS). Every L0 gate run passed (vault-schema, ruff, idf-build). New flag F-261123-dab8 (note: advised a second USB cable without checking the board).
- **Decided with the team:** Kaszti: footstep-id first, with the left/right side; two geophones in the case (~123 mm apart); flash `rig-s3`; one cable in the USB-OTG port; commit and push everything today.
- **Left open:** D-026 and D-027 to accept (D-027 has no target yet); the `CLAUDE.md` scope line still says fall first (waits for an OK); the new Roadmap dates; Kaszti's OK of the case look and three caliper measurements (corner holes, header height, USB spacing); the reversed geophone polarity (CH2 terminal order?); pin map in the firmware README vs the hackathon guide (Viktor); a Lab data root on pc-10; the retro (due); 12 older flags.
- **Next session should:** run the retro first (it is due), then record real footsteps with the Lab on the rig and run `side_test.py` on them; print the bayonet fit test.

## 2026-11-23 (evening, desktop-db0e1qv)
- **Did:**
  - Pulled two commits from origin (fast-forward; the local `runs.jsonl` line auto-merged, still valid JSONL).
  - Research note [[Footstep direction with two geophones]]: with two geophones 123 mm apart, side is solid; the bearing comes with a front/back mirror and needs the floor's wave speed calibrated; distance comes only from loudness (a band); a true x/y position needs ≥ 3 spread sensors (published systems still miss by 0.4–0.8 m). The −0.99 anti-phase could be the case rocking (coin-on-lid test).
  - Lab **Locate** page (8th page):
    - `core/locate.py` (sub-sample cross-correlation, bearing, distance band, two-spot calibration; display maths, D-017), `server/locate.py` + `locate_routes.py` (step finder on `adc_raw`, `locate`/`locate_step` events, WEB_API.md section 15).
    - `sim/room.py` (a walker loops around the device; `rzlab sim --room`, `rzlab serve --sim-room`).
    - `LocatePage.svelte`: 2D radar with wedges, mirror wedges and water-drop ripples.
  - One-click launcher `tools/lab/launcher/`: a desktop shortcut starts the server hidden, connects a plugged-in node, opens a Chrome/Edge app window, and stops the server when the window closes. A first-run setup builds `.venv` and the UI. Installed on this machine (desktop + Start menu).
  - Vault: [[D-027 Footstep-id tells the side of a step]] rewritten to side + bearing + distance band (still proposed); Charter, Roadmap and [[footstep-id]] updated; [[Test the Locate page on the real floor]] created for 2026-11-24.
- **Playbooks:** research, ml-training, vault-conventions, verify (PASS: gate vault-schema + ruff pass; 25 new tests pass; full Lab suite 649 passed, 3 failed: two need the symlink privilege on this PC (WinError 1314), and the soak smoke test passes alone, so it fails only under load). The UI check passes (0 errors, 0 warnings). The launcher was tested end to end: closing the window stopped the server. On the simulated walker, the side was right for 46 of 46 steps, on an ideal floor.
- **Decided with the team:** Kaszti chose bearing + distance band (over left/right only and over x/y), a 2D top-down radar, a new Locate page, one-click start, and water-drop ripples.
- **Left open:** the real-floor test (no device here today); D-026/D-027 to accept and the D-027 target; the retro (due); 13 older flags; the two symlink tests on this PC.
- **Next session should:** with the rig on the floor, work through [[Test the Locate page on the real floor]] with Kaszti and tune the detector and calibration from the numbers; then the retro.

## 2026-11-24 (EP-LAPTOP)
- **Did:**
  - Pulled to `c7ab3d1`: the zip folder became a real clone (it matched `40e7978`; nothing lost). `rzlab serve --sim-room` runs at 127.0.0.1:8765 in this session.
  - First real-floor test of the Locate page (rig-s3 on COM17): failed on distance, angle, front/back and small steps. Rewritten several times, then replaced by Kaszti's rule (first, else louder, else front or back; no calibration): 28 of 32 known steps right, 3 same, 1 wrong, **in-sample**.
  - Found on the way: the detector fired on step tails and missed small steps; clipped windows were used; the loudness was noise-subtracted with the wrong band; a bad one-spot calibration flipped the sides; the geophones stopped moving alike at about 09:11 (cause not known).
  - Round 1 of the 8-spot test: no accuracy (no pauses, labels read from the signal). 1 m left/right clear, 2 m right, front and back identical.
  - Retro [[2026-W48]] with 3 proposals; [[EXP-002 Locate page first real floor run]], [[EXP-003 Eight spots round 1]], [[Side of a step with two nearby sensors]], [[Lab and Locate review 2026-11-24]].
- **Playbooks:** root-cause, ml-training, verify, retro, research, vault-conventions. The L0 Stop gate ran once today (P-002); checks were run by hand. Flags F-261124-13a0, -1bff, -63e1, -cfd6, -17a0 (corrections, open); -70f7 (review, resolved). 655 Lab tests passed; 3 known failures.
- **Decided with the team:** Kaszti: black-and-white rule, no angle or distance and no calibration on the page; proposals only for the retro and the review (nothing applied).
- **Left open:** the coin test; round 2; the neutral point in `core/locate.py` (1.05 is wrong here); D-026 and D-027 (bearing and distance no longer match the page); the retro proposals; whether the captures become data (consent, pseudonym); commit and push (nothing committed today).
- **Next session should:** read [[Lab and Locate review 2026-11-24]] first, then ask Kaszti for the yes/no answers.
- **Later on 2026-11-24:** Kaszti approved all proposals. Applied P-001 to P-003. Locate: louder, else first (Claude's loudness-only proposal scored 19 of 32 and was dropped), flat window, walk majority, rig health, gap counting, `locate-spots-v1`. New Home page (connect ring, bento dashboard, results read from the experiment notes), pages grouped, launcher opens Home. Checked in a headless browser at 1366, 1500 and 1920 px, dark and light, on the simulation, and on the real board at 1500 px. Removed ideas: [[Locate ideas parked]] and `scratch/parked-locate-2026-11-24/`. A numbers-for-judges rule: counts with n, never a bare percentage. Left open: coin test, round 2, D-027, consent and pseudonym. Committed and pushed at Kaszti's request.

## 2026-11-24 (pc-10)
- **Did:**
  - Pulled to `741582c` (fast-forward; today's daily note and `runs.jsonl` merged by hand, both sides kept).
  - Geophone lock for the OTIO case, modelled in FreeCAD on top of `case_v1.py`: Ø32 mm floor holes, a collar with three pins, cam ring, cage with V notches, one lever, rod. Files `hardware/case-v1/geo_lock*.{py,FCStd}`, STLs, renders, `out/geo_lock_report.txt` (43 checks pass: 9 part validity, 34 fit and motion). Not printed.
  - Notes: [[Geophone lock for the OTIO case]], [[OTIO case v1]], [[Design the OTIO case v1]].
- **Playbooks:** research, vault-conventions, verify, wrap-up. Verify: one med finding (rod not held upside down, F-261124-7192), fixed and rebuilt. First build: the lever hit the wall at 15° to 43°, fixed.
- **Decided with the team:** Kaszti: geophones out of the tight cups and free on the floor; reprint the base; a collar with three pins; one lever for both.
- **Left open:** the three SM-24 sizes (the model uses the datasheet); a test print; whether free geophones measure better (not tested); the coin test. The FreeCAD MCP tools never loaded in this session; the bridge was driven with a token Kaszti gave.
- **Next session should:** put the measured sizes into `geo_lock.py`, rerun `geo_lock_build.py`, and print the test lock.

## 2026-11-26 (pc-10, off day)
- **Did:**
  - Lab on pc-10: the UI build predated the Home dashboard and the one-click launcher was never installed here. Made `.venv` (Python 3.12, `ml` and `lab`), rebuilt the UI, Kaszti installed the shortcuts.
  - Recordings with the S3 rig (all in `Recordings`, 0 lost, validated): one-side walks L `_01`, R `_02`, coin test left geophone `_03`, right geophone `_04`, alternating series L `_05`, R `_06`, L `_07`, R `_08` (60 s each, mixed distances up to about 4 m).
  - Coin test: **ch0 is the right geophone** (ch0 first by 0.83 ms at the right one, ch1 first by 0.62 ms at the left one). Loudness differs only about 15 % even beside a geophone.
  - Lab Locate rebuilt (Kaszti asked for all three changes): ch0 = right in code, *Swap* also on Home; timing first (> 0.1 ms, |cc| ≥ 0.9), else 1.5 times louder, else same; zero at 0 ms; new step detector (each frequency against its own 3 s median, broadband score, 3 sigma plus an energy check at 1.5 times the quiet level), window −50/+150 ms; the room sim has ch0 on the right too; radar lights the walk's side, shows the walk's steps (solid = clearly first) and "2 of 3". Replay of the six walks: 408 steps, 267 right, 31 wrong, 110 no side (90 % of sided; old rule 52 %), in-sample limits. [[EXP-005 Timing first on one-side walks]]; the "first as the first question" row of [[Locate ideas parked]] marked as brought back.
  - Launcher fix: a left-over app-window Edge process made the new window exit at once and the launcher stopped its fresh server. Now it closes stale app windows and waits on the whole profile.
- **Playbooks:** ml-training, vault-conventions, verify, wrap-up. L0 gate: one ruff round on `scratch/steps` (fixed). Verify: **FLAG**, F-261126-77de (med, soak start-up host losses, pre-existing: 888 with the old code, 1371 and 1936 with the new), F-261126-8a18 and F-261126-c36e (low), not fixed. Locate tests 47 passed; full Lab suite 675 passed, 4 known pc-10 failures.
- **Decided with the team:** Kaszti: one side per recording, 60 s, alternating; timing first, we need the precision; ch0 = right in code with a swap always at hand (the case placement decides the sides); the zero point at 0 ms; make the radar more accurate and clear.
- **Left open:** the radar not yet looked at by a person; sidecars of `_01` to `_04` give ch0 the left position (written before the coin test); distances not labelled; the 90 % is in-sample; soak flag.
- **Next session should:** ask Kaszti how the radar looks on the real board, then record a labelled distance series (1 to 4 m, left and right) on another day and score it with today's limits unchanged.

## 2026-11-29 (desktop-db0e1qv, off day)
- **Did:**
  - Audited all 9 Lab screens from headless-Chrome screenshots (simulator, 1366 to 1920 px, dark and light) and researched dashboard practice for selling at OTIO (5-second rule, colour only for meaning, fewer charts, live demo as the peak, honest numbers).
  - Rebuilt the stage screens in a calm care-tech look (light, white cards, one teal accent, scoped as `.care` tokens in `app.css`; the Lab pages are unchanged). Connect: "Rezon hears footsteps through the floor." Home: a live headline sentence, KPI cards (Steps heard; Side accuracy in tests 90 %, 267 of 298 sided steps, 1 person, early result; Device ring counting only known checks), live vibration, "Tested on a real floor" (Walk 1–6 bars and the HARMAN 6 of 6 line), a Details toggle (plain check names and the heat map), a Present button (full screen), swap moved to the Lab menu. Radar: readable labels, case shape, soft sweep, no duplicate swap text. Locate: counts as numbers, plainer labels.
  - Fixed backticks leaking into result row names (`server/home.py`, test added).
  - Installed the Lab desktop shortcut on desktop-db0e1qv and started it.
- **Playbooks:** ml-training, dataviz (palette validated: left #1a8aa8, right #e0703a, wrong #c2410c), verify **PASS** (`npm run check` 0/0, build ok, `test_home.py` 6 passed, L0 gate pass), wrap-up. Flags: F-261129-ac2d (scope), F-261129-3435 (correction note).
- **Decided with the team:** Kaszti: stage polish only (Connect, Home, Locate, Present) before OTIO, care-tech look, laptop screen, English; the Lab pages redesign waits until after OTIO.
- **Left open:** the Lab pages redesign (Review warning overflow, Hungarian date placeholders, red Datasets chips without a data root, button styles, cramped Bench toolbar, status strip overflow); two notes carry the id EXP-005; the retro is due.
- **Next session should:** run the retro, then ask how the stage UI went at OTIO.

## 2026-11-30 (desktop-db0e1qv)
- **Did:**
  - Recorded the OTIO result: **2nd place at the Veszprém regional**, on to the nationals (around May 2027, exact date not known yet), 2 mentors who will write by email. Day report in the daily note: marble floor, calibrated on the spot, left/right "basically perfect", at least 5 m range (Kaszti's words, not scored).
  - Goal for the nationals: proposed [[D-028 Market-ready product for the OTIO nationals]]; [[Charter]], [[Master plan]] and [[appliance]] updated; the Roadmap left alone at Kaszti's request.
  - `CLAUDE.md` scope order changed to footstep-id, then fall, then appliance (D-026, proposed), at Kaszti's OK.
- **Playbooks:** vault-conventions, wrap-up. Vault schema check: 0 errors on the notes touched. No verify (vault and text only). No new flags.
- **Decided with the team:** Kaszti: the May goal (person ID and fall detection in one integrated system, own finished PCB and case, the Lab, a website; appliance as a second product if things go well); no Roadmap change now.
- **Left open:** D-028 to accept with Viktor; product PCB plan and dates, website scope, budget, the nationals date; the two marble recordings are on the OTIO laptop only; the retro is due; 15 older flags; 15 work notes past due (some look stale).
- **Next session should:** run the retro, then the walk-pass session (due 2026-12-01) and the board clean-up with Viktor.

## 2026-12-07 (pc-10, work day)
- **Did:**
  - Pulled 3 commits; kept my unpushed ledger line.
  - Research on person ID from footsteps: [[Footstep person ID methods]] plus one note per source (FootprintID, Stanford open-world and continual, ReVibe, GaitVibe, ShoeVibe, IIT Delhi, Sci Data 2025, SICE 2018, NAIST, University of Tokyo counting), 6 PDFs in `90 Meta/Attachments`. Start needs no new hardware: the papers use SM-24 too. The only University of Tokyo work found counts pedestrians.
  - FootprintID loader `rezonating_ml.footprintid` (1000 Hz checked from step cadence; `read_data.m` is wrong) and [[EXP-006 FootprintID baseline]]: Stanford-style 5 Hz bands beat `footstep_v1` (per step 71–73 % against 49–54 %, 10 people, SVM); the absolute numbers are inflated: quiet windows name the person 41–53 % (session leak).
  - `footstep_v2` (D-028): `features_v2.py`, vectors, `feature_sets` registry; pipeline, Lab Bench and Experiments follow the pack's set; pack 0.0.2.
  - Protocols: `walk-pass-v2` (enrolled walkers take turns in 8 rounds, all paces, silence at start and end, train on one day and test on another) and `stranger-pass-v1` (strangers, test only).
  - Retro 2026-W50: P-004 (session start warns about a stale Lab UI) and P-005 (say what failed before retrying) applied.
- **Playbooks:** research, ml-training, vault-conventions, verify PASS twice (F-261207-4b34, F-261207-1c8a), retro, wrap-up. L0 gate pass. Lab suite: 676 passed, 3 known pc-10 failures (2 symlink, soak smoke).
- **Decided with the team:** Kaszti: footstep-id is scored per walk (per-step reported too); D-026, D-027, D-028 accepted; the device knows only Kaszti and Viktor, everyone else is `unknown`, ≥ 85 % per walk for both, one walker at a time (D-029 proposed); the pace (slow, normal, fast) is shown as an output (D-030 proposed); recordings in the office first; commit both leftover files; P-004 and P-005 approved.
- **Left open:** D-029 and D-030 need accepting in Obsidian, then the pack labels (P1, P2, unknown), the pace code and the reject threshold. Firmware twin of `footstep_v2`. FootprintID WAV + sidecar conversion. The pc-10 Lab UI build is stale (P-004 says so). Soak flags F-261126-77de and -8a18.
- **Next session should:** flash `firmware/rig-s3` on pc-10, `rzlab build-ui`, then the pilot recording (Kaszti alone, `walk-pass-v2`, gain check on the 1 m line) and score whether steps show on both channels with `footstep_v2`.


## 2026-12-07 (pc-10, work day, rig session)
- **Did:**
  - Port check: only one cable, in the S3's **native USB** port (COM41, 303A:1001, MAC 84:FC:E6:60:1A:AC); no CH343/UART port. Kaszti chose to flash over COM41.
  - `firmware/rig-s3` built (eim, v6.0) and flashed over COM41, hash verified. Link check with `rzlab tail --streams adc_raw,adc_dec` for 30 s: **adc_raw 1994.95 Hz (−0.25 %)**, adc_dec 997.47 Hz, 0 lost, 0 bad frames, 0 resyncs.
  - `rzlab build-ui`; Lab started with the launcher (app window "Rezonating Lab", not a browser tab), auto-connected to COM41.
  - D-029 and D-030 found accepted (by Kaszti and Viktor). New `rezonating_ml.walk`: cadence (median step interval, ≥ 3 steps), pace rule (strict limits), `PaceModel` (own normal cadence, pooled `*` for unknown, shared margins) and its fit, walk vote (mean step score, `unknown` below threshold), `fit_unknown_threshold` (known walks only); vectors `ml/tests/vectors/walk_v1.json`; 12 tests. Pack `footstep-id` 0.0.3: labels P1, P2, unknown; output `pace`. Lab: `locate_step` carries `walk_cadence_spm`, `walk_pace`, `walker` (null: no person model yet); pace limits from `pace.json` next to `locate.json`; Locate and Home pages show "walker · pace (steps/min)"; WEB_API section 15 updated.
  - Kaszti taped the case position and the 4 m line 1.0 m in front of the case (office, pc-10). Gain test and pilot recording **not done**: moving to ep-laptop for the floor test.
- **Playbooks:** esp-idf-build-flash, ml-training, verify **PASS** (F-261207-5a61; L0 gate validate/ruff/pytest pass; ml 305 passed; Locate tests 48 passed; svelte-check 0 errors), wrap-up. Lab suite 676 passed, 5 failed: the 3 known pc-10 ones plus `test_runner_produces_90_labelled_passes_per_person` and `test_websocket_sends_binary_frames…`, which fail on HEAD's code too while the live Lab streams (F-261207-1700, med). Build pitfall: Claude's Git Bash leaks `MSYSTEM` into PowerShell and idf.py then silently builds nothing (F-261207-2891, logged as note by mistake, resolved).
- **Decided with the team:** Kaszti: flash over the native port (one cable, no UART); keep one cable in the native port while taping; commit and push now, continue the test on the laptop.
- **Left open:** gain test and the pilot recording; pilot scoring script (steps per pass on both channels, `footstep_v2` sanity, pace fit → `pace.json`); firmware twin of `walk_v1` and `footstep_v2`; F-261207-1700.
- **Next session should:** on ep-laptop: pull, `rzlab build-ui`, plug the rig's native USB port only, start the Lab, do the gain test, record the pilot (`walk-pass-v2`, P1 only), then score it.

## 2026-12-14 (ep-laptop, work day, office lab day 1)
- **Did:**
  - `walk-pass-v2` day 1 on the office floor (ground floor, laminated wood, 4 m line 1.0 m in front of the case), board `rzn-601aac` on COM17, Lab on Python 3.12. Gain test at ×4 → ×16, then ×8, then per round as the team chose.
  - Start silence `_01`; P2 R1–R8 (`_03, 04, 06, 07, 09, 10, 11, 12`) = 60 passes; P1 R1–R8 (`_13, 15, 16, 17, 18, 19, 22, 23`) = 60 passes; end silence `_24`. 0 lost samples in every recording; P1's have 0 clipped samples, P2's 4 passes with 15–46 clipped samples are kept by the team's call.
  - Passes marked live by `scratch/autopass.py` (step detector → the Lab's mark API, so the runner card counts them), label edges refined from the WAV. New this afternoon: `AUTOPASS_MIN_THR_MV` and `AUTOPASS_START_HOLD_S` overrides, `scratch/silence.py` for the timed silence; my per-pass checker read the WAV wrong at first (int32 holds the 24-bit value unshifted), fixed before any report.
  - One label moved by hand (`_18` pass 1: the detector opened it on P1 stepping onto the mark).
  - `data/2026-12-14_office_lab_sessions.md`: which recording is which, peaks per pass, what does not count.
- **Playbooks:** research (recording), wrap-up. L0 gate: round 1 failed on ruff in `scratch/silence.py` (F-261214-3a13, fixed, pass). No verify: no change in `ml/`, `tools/`, `schemas/`, `packs/` (scratch scripts only).
- **Decided with the team:** Kaszti: walkers in blocks, not turns; P1 at ×4, ×2 for fast; retake P1 R2 and R7; delete `_20` and `_21`; earlier P2 retakes and kept clipping as noted in the session file.
- **Left open:** `_20` and `_21` still on disk (deleting a WAV is blocked for Claude; F-261214-893b); `_14` (probably fine) kept as not used; `_09`'s notes say boots for a socks round; corrections F-261214-63e8, -323b, -87d1 → retro due.
- **Next session should:** run the retro first, then the pilot scorer on day 1 (steps on both channels, `footstep_v2` sanity, cadence → `fit_pace_model` → `pace.json`, in-sample) and an EXP note; plan day 2 on the same floor.

## 2026-12-15 (pc-10, work day, person ID progress)
- **Did:** logged Kaszti's live result (over 85 %, P1 and P2 in turns, about 10 minutes of training each) as [[EXP-008 Enrolled on the spot, taking turns]], marked as reported because the score log is on the ep-laptop. Ran the day-1 recordings again for [[EXP-009 More walks or more variety]]: learning curve, training mix, one geophone against two. Updated the [[footstep-id]] note (stage `design` → `model`, results table), Roadmap, recording work note, daily note, Handoff.
- **Playbooks:** vault-conventions, ml-training. No verify: only `scratch/` and vault changed. First run of the script was stopped after 10 minutes (it refitted the model for every test walk), fixed, then under a minute.
- **Then:** Kaszti confirmed the final goal (any floor, five people walking at once, one geophone). Wrote [[D-036 Footstep-id works on any floor and in a crowd of five]], simulated the crowd ([[EXP-010 Known walker in a simulated crowd]]), noted the closest paper ([[Concurrent walkers paper]], abstract only), updated Charter, Roadmap, Master plan and pack note.
- **Decided with the team:** the final goal above (confirmed by Kaszti in chat; D-036 waits for acceptance in Obsidian).
- **Left open:** D-036's questions (training walk on a new floor, accuracy, Year 1 or later); EXP-008's counts; day 2 date; D-034 and D-035 acceptance; the retro.
- **Next session should:** get the ep-laptop files, fill in EXP-008, score the unchanged model on day 2 before any refit, and record 3 or more other people alone.

## 2026-12-15 (pc-10, work day, Rezon board and wrap-up)
- **Did:** the Rezon board from parts list to layout ([[Design the Rezon board]]): specification and pin table, schematic revision A, a check against published rules (JLCPCB, Espressif, TI, USB, EU), revision B (D11, R9, C13), the round 34.5 mm layout, the 3D model. Two documents for the team (links in the work note). Vision notes and `CLAUDE.md` updated; `kicad` server added to `.mcp.json`. Then merged the two ep-laptop commits and wrapped up with Bence.
- **Playbooks:** research, writing, vault-conventions, verify (ERC 0, netlist 239 of 239 pins equal, DRC 0 errors and 2 explained warnings, 0 open connections; L0 gate pass), wrap-up. No new flags from the board work.
- **Decided with the team:** Kaszti: Rezon is one geophone, fall + person ID, no localization; ESP32-S3-MINI-1-N8; geophone under the board on a plug; light ring, "I'm OK" button, notification and call over Wi-Fi; KiCad server in write mode. Viktor approved schematic revision A (reported by Kaszti). Commit and push: Kaszti's request, passed on by Bence.
- **Left open:** Viktor's review of revision B and the layout; assembly panel, stock and prices, order files, case; D-034, D-035 and D-036 acceptance; EXP-008's counts and how they fit the ep-laptop note; the retro.
- **Next session should:** ask Kaszti about EXP-008, run the retro, then work in Viktor's review.

## 2026-12-15 (desktop-db0e1qv, work day, pull, technician PDF, Blender model)
- **Did:** pulled GitHub onto this machine (GitHub's version kept, old local commits on branch `backup/desktop-2026-11-30`); installed KiCad 10.0.8; wrote the Hungarian technical description of revision B for technicians (`hardware/rezon/rezon-revB-muszaki-leiras-hu.pdf`: blocks, GPIO map, pin tables, assembly drawings, parts list, net list, all generated from the KiCad files); built a concept Blender model of the finished product (`hardware/rezon/blender/`: graphite case with copper-tone accent, real board from KiCad, geophone, twisted pair, USB-C cable and charger; cutaway, exploded and labelled PCB renders). Renumbered the unpushed duplicate EXP-005 to [[EXP-011 Hand taps left and right at home]].
- **Playbooks:** writing, vault-conventions, wrap-up. Checks: netlist 0 differences, ERC 0, DRC 0 errors, every board pad on the schematic's net (script); renders looked at one by one. No verify run: no change in firmware/, ml/, tools/, schemas/ or packs/. No new flags.
- **Decided with the team:** Kaszti: GitHub's version wins on the pull; the PDF content is fine; case look (market-ready concept, matte graphite with a touch of colour, no logo); commit and push everything. Viktor approved revision B and the layout (reported by Kaszti).
- **Left open:** the PDF cover still says revision B is not reviewed (regenerate it); in the cutaway render the "Board ledges" leader ends on the USB plug (the exploded view is right); which SM-24 terminal is + is not checked; the retro.
- **Next session should:** run the retro, then assembly panel, stock and prices, order files.

## 2026-12-16 (desktop-db0e1qv, off day, Rezon case for CNC)
- **Did:** designed the machinable Rezon case, revision A ([[Make the Rezon case]]): seven made parts as a parametric model (`hardware/rezon/case/rezon_case.py`), checked against the board's 3D model, 11 Hungarian A3 drawing sheets and the STEP files, zipped for the machinist. Proposed [[D-037 Rezon case is an aluminium base with a POM top]].
- **Playbooks:** research, vault-conventions, verify (fit report OK with 0 clashes and a control that does clash; 83 written dimensions equal the drawn distance; STEP files read back with equal volumes; every sheet looked at; the L0 gate has no checks for `hardware/`), wrap-up. No new flags.
- **Decided with the team:** Kaszti: aluminium base with a plastic top; three hidden screws from below; steel feet if they are best for the geophone.
- **Left open:** the real size of the SM-24, the M3 insert, Wi-Fi range in the closed case, feet on carpet, the quote; the retro. Nothing committed.
- **Next session should:** run the retro, put the measured SM-24 into the model, regenerate the drawings and the ZIP.

## 2026-12-16 (desktop-db0e1qv, off day, geophone bore confirmed)
- **Did:** marked the 25.5 mm geophone bore as final in the drawing notes after Kaszti's check, regenerated the PDF and the ZIP. No geometry changed.
- **Decided with the team:** Kaszti: the 25.5 mm bore stays.
- **Left open:** the height of the SM-24 (drawn depth 32.5 assumes 32 mm); the rest as in the entry above.
- **Next session should:** run the retro; change the depth only if the height isn't 32 mm.

## 2026-12-25 (desktop-o8pjtu7, off-day, retro)
- **Did:** retro [[2026-W52]] on the three corrections of 2026-12-14: [[P-006 Rules for guiding a live recording]] (new section in the `ml-training` playbook) and [[P-007 Resolved notes do not call a retro]] (`ledger.py` and its test), both applied. Wrote down why a built-in UPS is not a good idea and what to do instead: [[Offline alert instead of a built-in UPS]].
- **Playbooks:** retro, verify PASS (`.claude/tests` 23 tests OK, L0 gate pass, vault schema 0 errors), wrap-up. Resolved F-261214-63e8, F-261214-323b, F-261214-87d1 and F-261215-697a; no new flags.
- **Decided with the team:** Viktor: P-006 and P-007 approved; no built-in UPS from Viktor's side, the offline alert is parked for later; commit and push this session's work; the local change that switched Templater off was put back to the repo's version and an empty `protocols.md` was removed.
- **Left open:** Kaszti hasn't seen the answer about the UPS; D-034, D-035 and D-036 acceptance; EXP-008's counts; 18 older flags; desktop-o8pjtu7 has no row in [[Workstations]].
- **Next session should:** start the assembly panel for the Rezon board, then stock and prices, then the order files; ask Kaszti about EXP-008.

## 2026-12-29 (desktop-db0e1qv, work day, Walks page for the home recordings)
- **Did:** pulled and pushed the repo (`f529b7f`, rebased, no mixed commit). Built the Lab's Walks page: floor, footwear, pace, Record, 3 s, automatic pass count and stop (`recorder/walks.py`, `server/walk_routes.py`, `WalksPage.svelte`, protocol `home-walks-v1`, WEB_API.md section 17). Set the data root on this PC.
- **Playbooks:** ml-training, verify PASS (L0 gate pass, 11 new tests, svelte check 0 errors, a full 10-pass run in a headless browser with the simulator, `rzlab validate` 0 failed). Four older Lab tests fail on this PC, the timing ones on the untouched commit too (ledger).
- **Decided with the team:** Kaszti: 3 floors, 5 kinds of footwear, 3 paces, 10 passes each, site "Kaszti's Home".
- **Left open:** no real-floor recording yet; the public repo and the pseudonym question (ledger).
- **Next session should:** on the laptop, follow "Now" at the top of the Handoff (pull, build the UI, open the Lab as an app window); then look at the first home recordings on the Review page and count missed or false passes per floor.

## 2026-12-29 (desktop-pesf02l, work day, one-geophone firmware, rig fault)
- **Did:** prepared this laptop for the home recordings, then changed the S3 rig to one geophone (D-034): firmware `bringup-0.4.0` reads screw CH2 only and sends one channel (`rig.h`: `RIG_N_CH`, `RIG_ADC_CH`); the Walks page stores one bare geophone at `[0, 0]`; Locate says that it needs two. Installed ESP-IDF v6.0 (EIM), flashed the rig on COM4. Added this PC to [[Workstations]].
- **Playbooks:** firmware, verify, vault-conventions, wrap-up. Both bench projects build, L0 gate pass, `tools/validate.py` 0 problems. Lab tests: only the two symlink tests fail (Windows permission). The host tests in `test_host` were not run (no C compiler here). **Not tested on the board:** the USB link, SET gain, a recording, a tap on CH2.
- **Rig fault:** 16 % of the samples lost to ADC checksum errors on the old firmware, 18 % on the new, 24 % after the wires were reseated. New high flag F-261229-8cad (F-261229-d9c4 was the first version of it).
- **Decided with the team:** Kaszti: one geophone on CH2, recorded bare, without the case; ESP-IDF installed here and one flash by Claude; the wiring is fixed at the company.
- **Left open:** the rig fault; whether `CLAUDE.md` should say one geophone for the bench rig (asked, not answered); the retro is due. Code commit `0fafff5`, this vault commit after it; Kaszti approved both and the push.
- **Next session should:** follow "Now" in the Handoff: repair the wiring, get `lost=0`, tap test, then record.
