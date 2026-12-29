---
type: decision
id: D-037
status: proposed
date: 2026-12-16
decided_by: []
tier: 2
supersedes:
---
# D-037 Rezon case is an aluminium base with a POM top

**Decision:** The Rezon case is machined (turned and milled) from these materials:
- **Base:** anodised aluminium (EN AW-6082). The geophone sits in a bore in it and is clamped from above.
- **Top:** black POM, because the Wi-Fi antenna is inside it. Light ring in opal polycarbonate, button in POM.
- **Closing:** three M3 screws from below, hidden under the device, into brass inserts in the top.
- **Feet:** three domed stainless steel feet, screwed into the base.

**Why:** Kaszti chose the materials and the screws in chat (2026-12-16), and the steel feet if they are best for the geophone. Three points stand on an uneven floor without rocking, and small hard contacts should pass vibration into the base with less loss than rubber. That is engineering reasoning, not measured on our device.

**Rejected alternatives:** all aluminium (blocks Wi-Fi); all plastic (lighter and less stiff under the geophone); rubber feet (soft, they damp what we want to measure).

**Still open:** how the domed feet behave on carpet; Wi-Fi range in the closed case; the height of the SM-24.

**Affects:** `hardware/rezon/case/`, [[Make the Rezon case]], [[Design the Rezon board]]. Flip `status` to `accepted` and fill `decided_by` in Obsidian.
