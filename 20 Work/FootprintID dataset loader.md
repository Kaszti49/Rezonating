---
type: work
status: doing
owner: claude
priority: p2
area: ml
due: 2026-10-20
pack: "[[footstep-id]]"
created: 2026-10-01
done:
---
# FootprintID dataset loader

**Goal:** Turn the public [[FootprintID dataset]] into our WAV + sidecar format so the whole ML pipeline can start before any hardware arrives.

## Done when
- [ ] Loader in `ml/`
- [ ] Sidecars pass `tools/validate.py`
- [ ] Short README of what was converted

## Notes

## Log
- 2026-10-01 created
- 2026-10-05 Claude: due 2026-10-18 → 2026-10-20 (work days are Mon/Tue, schedule recounted at Kaszti's request)
- 2026-12-07 Claude: owner viktor → claude, status todo → doing, at Kaszti's request ("Claude, today"). Loader `rezonating_ml.footprintid` reads `People.mat` straight into traces (tests in `ml/tests/test_footprintid.py`); the file sits on the data root under `public/footprintid/`. Checked: 1000 Hz (step cadence; `read_data.m` says 25600), amplifier n = 1, 2, 3 is 6000×, 4000×, 2000×; sensors 2–4 missing for people 7–10. WAV + sidecar conversion not done: the sidecar needs node fields a public dataset doesn't have; ask before inventing them
