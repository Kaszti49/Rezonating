---
type: handoff
updated: 2026-12-29
---
# Handoff

**Read this first every session.** It's the current state in under a page. Rewrite it at the end of each session; don't append.

## Now: Kaszti records at home, from a laptop (from 2026-12-29)
Kaszti walks 45 recordings alone: first floor wood, ground floor wood, ground floor tiles; each barefoot, socks, slippers, normal shoes, boots; each slow, normal, fast; 10 passes each. Site label "Kaszti's Home". Protocol: `docs/protocols/home-walks-v1.md`.

**Prepare the laptop, then open the app, without being asked for each step** (PowerShell, repo root):
1. `git status`, then `git pull --rebase`. Local changes or a conflict: stop and ask.
2. Close an open Lab window first. If a recording is running, wait for it.
3. Rebuild the UI, or the Walks page is missing: `.venv\Scripts\rzlab.exe build-ui`. No `.venv` yet: `powershell -ExecutionPolicy Bypass -File tools\lab\launcher\Setup-RezonatingLab.ps1` (needs Python 3.10+ and Node.js).
4. Data root: `Get-Content $env:APPDATA\rzlab\config.toml` must name an existing folder outside the repo (ep-laptop: `C:\Users\enterpartner\Rezonating-recordings`). If there is none, create `Rezonating-recordings` in the user folder and write `data_root = '<full path>'`.
5. Ask Kaszti to plug in the rig **before** the app opens: the launcher connects it by itself.
6. **Open the Lab as its own app window, never as a browser tab or an address to click:**
   `Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','tools\lab\launcher\Start-RezonatingLab.ps1','-Page','walks'`
   Closing that window stops the server.
7. Check: `Invoke-RestMethod http://127.0.0.1:8765/api/state` says `connected` and the node is not a simulator. Gain x2 on both channels (the page has a **Set x2** button).

**Then tell Kaszti:** 4 m line, 1 m in front of the device; one trial recording on each floor first. Kaszti presses Record, not Claude. High beep = go; after each pass stand still until the short beep; it stops after pass 10.
**After the trial:** check on the Review page that 10 walks were counted in the right places. Passes missed (likeliest barefoot on tiles): tune `MIN_THRESHOLD_V` or `MIN_PASS_S` in `tools/lab/src/rezonating_lab/recorder/walks.py`. The WAV always holds everything.
**Don't commit the new sidecars** until Kaszti has decided about the public repo (Open questions).

## Where we are (2026-12-29)
**Home recordings** (`docs/protocols/home-walks-v1.md`)
- The Lab's new **Walks** page counts the passes and stops by itself (WEB_API.md section 17). Verified with the simulator only; the pass limits are in-sample on 2026-12-14. No home recording exists yet.
- Data root on desktop-db0e1qv: `C:\Users\MSI\Rezonating-recordings`.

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
| Kaszti | Confirm the SM-24's height and send the case ZIP for a quote. Say which run the 85 % comes from; copy `footprint_check.jsonl`, `footprint_enrol.jsonl`, `footprint.json`, `pace.json` from `%APPDATA%\rzlab\` on the ep-laptop. Accept or change D-034 to D-037. Day 2 date, consent forms, strangers. Decide about `RezonFallDetector` on pc-10 |
| Viktor | Firmware twins of `footstep_v2` and `walk_v1` (`ml/tests/vectors/`); README pin map; review `firmware/rig-s3`. Check which SM-24 terminal is + (the Blender model doesn't claim it) |
| Claude | Retro 2026-W52 is done (P-006, P-007 applied). If the SM-24 isn't 32 mm high, change the case depth. Next: assembly panel, stock and prices, order files (a person approves the order); regenerate the PDF cover. Fill in EXP-008; on day 2 score the unchanged model first |

## Open questions
- The GitHub repo is public, against D-009 and D-012; and sidecars of a one-person home set show whose pseudonym it is. Kaszti decides before they are committed.
- Offline alert instead of a built-in UPS: parked by Viktor ([[Offline alert instead of a built-in UPS]]); tell Kaszti.
- D-036: is a short training walk on a new floor allowed, which accuracy counts, what belongs to Year 1?
- Delete `_14` too? `_02 _05 _08 _14` are set aside in `Recordings\_suppressed\` on pc-10.
- Day 2 (EXP-007 Next): turns not blocks, 3+ strangers, socks round, real-noise round.

## Open flags (18)
- F-261207-1700 (med): two Lab timing tests failed while the live Lab streamed; re-run with the Lab closed.
- Older ones: `python .claude/scripts/ledger.py list --open`.

## Watch out
- **desktop-o8pjtu7** (used 2026-12-25) has no row in [[Workstations]]. The firmware build check is skipped there (F-261101-b2c0), and its Lab UI build is stale.
- **Blender model:** in the cutaway render the "Board ledges" leader ends on the USB plug (the ledge is behind it); the exploded view is right. Rebuilding (`blender --background --factory-startup --python build_rezon_concept.py -- rezon_parts.json <dir>`) overwrites the `.blend` and renders.
- **desktop-db0e1qv:** old local commits are on branch `backup/desktop-2026-11-30` (not pushed). KiCad 10.0.8 is installed here; `kicad-mcp-pro` is not.
- The scripts in `hardware/rezon/scripts/` overwrite schematic and board: check for hand edits first.
- **Recording:** follow "Guiding a live recording" in the `ml-training` playbook. Ask the gain per round, change it only with acquisition stopped.
- Gain differs per round: compare in volts. WAV int32 holds the 24-bit value unshifted; the scale is in the sidecar.
- Never flash the rig, never delete or edit `*.wav`, never write which pseudonym is Kaszti or Viktor.
- After any pull: `rzlab build-ui`; restart the Lab after Python changes in `tools/lab`.
- Accepted decisions are hook-locked: propose a new one with `supersedes`.
