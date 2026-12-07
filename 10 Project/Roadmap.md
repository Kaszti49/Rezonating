---
type: project
cssclasses: [rz-wide]
milestones:
  - {name: "First order placed", date: 2026-10-06, kind: hardware}
  - {name: "OTIO entry (Győr)", date: 2026-11-01, kind: deadline}
  - {name: "First rig records", date: 2026-11-17, kind: hardware}
  - {name: "First walk-pass dataset", date: 2026-12-01, kind: data}
  - {name: "OTIO (Veszprém)", date: 2026-11-30, kind: deadline}
  - {name: "Footstep ID on own floor", date: 2027-03-02, kind: gate}
  - {name: "Fall pack on the node", date: 2027-04-06, kind: gate}
  - {name: "Appliance working", date: 2027-04-06, kind: gate}
---
# Roadmap

Year 1 only. Milestones live in this note's properties; the dashboard reads them from there. Dates after November are targets, not commitments.

We work on **Monday and Tuesday** only, so every date falls on one of those days and durations count two work days a week. Delivery times are calendar time. Holidays are not yet planned in. Recounted 2026-10-05; the phone kill test was dropped the same day.

**2026-11-15: fall moves first** ([[D-023 Year 1 order fall first]], proposed). The HARMAN Hackathon detector already works, so the fall pack's job is now the port to the node ([[Port the fall core to ESP-IDF]]). The new pack dates are Claude's proposal and need Kaszti's or Viktor's OK. Footstep ID starts on the first walk-pass dataset and ends a month later than before.

**2026-11-23: footstep-id moves first again** ([[D-026 Year 1 order footstep-id first]], proposed). Kaszti set the first goal: recognise 1 of 3 people with ≥ 85 % accuracy. The pack dates go back to the pre-hackathon plan (footstep ID gate 2027-03-02, fall gate 2027-04-06 with appliance); they are Claude's proposal and need Kaszti's or Viktor's OK. The hackathon fall detector keeps working meanwhile; its port to the node waits.

**2026-11-23: footstep-id also tells the side of a step** ([[D-027 Footstep-id tells the side of a step]], proposed): left or right of the device, from the two geophones in the case (about 123 mm apart). Worked on together with person ID; its target is not set yet. The same day it was widened to a bearing (front/back mirrored) plus a distance band, shown live on the Lab's new Locate page for OTIO.

**2026-12-07: the 85 % counts per walk.** Kaszti chose that footstep-id is scored with one answer per pass past the device, from all its steps; the per-step accuracy is reported too. Research: [[Footstep person ID methods]].

**2026-12-07: two known walkers, everyone else unknown, and the pace** ([[D-029 Footstep-id knows Kaszti and Viktor, others are unknown]] and [[D-030 Footstep-id tells the walking pace]], both proposed). Kaszti: the device has to recognise him and Viktor and call everyone else `unknown`, ≥ 85 % per walk for both, one walker at a time; and show the pace (slow, normal, fast) with the name. The first goal is no longer "1 of 3 people". The footstep-id gate date is unchanged.

```mermaid
gantt
    title Year 1
    dateFormat YYYY-MM-DD
    axisFormat %b
    section Prove it
    Pipeline on public data    :a2, 2026-10-05, 2026-11-30
    section Hardware
    First order + delivery     :b1, 2026-10-06, 14d
    First rig (breadboard)     :b2, 2026-10-20, 2026-11-17
    Head-port PCB              :b3, 2027-01-05, 2027-02-15
    section Packs
    Footstep ID                :c1, 2026-11-23, 2027-03-02
    Fall                       :c2, 2027-01-18, 2027-04-06
    Appliance                  :c3, 2027-02-01, 2027-04-06
    section Deadlines
    OTIO entry (Győr)          :milestone, m1, 2026-11-01, 0d
    OTIO (Veszprém)            :milestone, m2, 2026-11-30, 0d
```

## Later (not Year 1 unless someone proposes it)
- From the hackathon device: phone call for help over a SIM868 modem, a voice prompt on a speaker, an "I'm OK" button, and a BLE link to the pages ([[D-024 Hackathon core is the fall pack engine]]).
