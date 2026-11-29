---
type: handoff
updated: 2026-11-29
---
# Handoff

**Read this first every session.** It's the current state in under a page. Rewrite it at the end of each session; don't append.

## Where we are (2026-11-29, desktop-db0e1qv, off day)
- **OTIO Veszprém is Monday 2026-11-30.** The stage UI is ready: Connect says what Rezon is; Home is a light care-tech dashboard with a live headline ("Someone walked by on the left"), Steps heard, **Side accuracy in tests 90 %** (267 of 298 sided steps, 1 person, early result), Device health, live vibration and "Tested on a real floor" (EXP-005 walks plus the HARMAN 6 of 6). **Details** shows the checks and heat map; **Present** goes full screen (Esc leaves). Swap left/right is in the Lab menu. The Lab pages are unchanged.
- Locate (from 2026-11-26): ch0 is the right geophone; timing first, else 1.5 times louder, else front/back/far. The 90 % is in-sample: limits set on the same six walks, one person, floor and day.
- The Lab desktop shortcut now exists on desktop-db0e1qv too.

## Next up
| Who | What |
| --- | --- |
| Kaszti | On the OTIO laptop: pull, then `rzlab build-ui` (or the launcher's setup) so the new UI is served. Set Swap so the sides match the case, and save the good state (Details → Case position → save as reference) on the stage floor |
| Kaszti + Viktor | OTIO: mats left and right, case fixed, a walk past the device as the demo |
| Kaszti | A labelled distance series on another day: 1–4 m, left and right, 60 s each, plus front and back walks |
| Viktor | Firmware README pin map vs the hackathon guide. Review `firmware/rig-s3` |
| Claude | **Run the retro first** (due). Ask how the stage UI went at OTIO. Score the distance series with the limits unchanged. Ask about the `_01`–`_04` sidecar positions and the duplicate EXP-005 id. Lab pages redesign after OTIO |

## Open questions
- `50 Experiments/EXP-005 Hand taps left and right at home.md` (2026-11-24, only on desktop-db0e1qv, **not committed**) has the same id as [[EXP-005 Timing first on one-side walks]], so `vault_schema --all` fails here. Renaming it to EXP-006 would make it the newest scored experiment, and the Home card would show its 113 of 113 taps instead of the walks. Decide: renumber it and make the card pick walk tests, or keep it out.
- Lab pages redesign after OTIO: Review warning overflow, Hungarian date placeholders, red Datasets chips without a data root, button styles, cramped Bench toolbar, status strip overflow (F-261129-ac2d).

## Open flags
- New: F-261129-3435 (correction: say at once what failed instead of retrying quietly), F-261129-ac2d (Lab redesign parked).
- From 2026-11-26: F-261126-77de (med, soak start-up host losses), F-261126-8a18, F-261126-c36e (re-save the good state), F-261126-26b1.
- Older: Lab 4c, sim people, Lab 7, F-261101-b2c0, F-261102-f78b, F-261103-e4ed, F-261123-dab8. `ledger.py retro-due` says due.

## Watch out
- After any pull: `rzlab build-ui`, or the app shows an old UI. The static build is not in git.
- The stage look is scoped: `.care` on the Home page only. Canvases read colours from their own element, so the Lab theme toggle doesn't change Home.
- The simulator remembers "left and right swapped": check it before a demo.
- The Locate detector needs about 1.7 s of signal after a connect before it reports steps.
- `!` commands run in Git Bash: forward slashes. `python` on PATH may be Espressif's; the Lab runs from `.venv`.
- Accepted decisions are hook-locked: propose a new one with `supersedes`.
