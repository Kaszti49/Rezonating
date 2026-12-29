---
type: work
status: doing
owner: claude
priority: p1
area: hardware
due:
pack:
created: 2026-12-15
done:
---
# Design the Rezon board

**Goal:** a round, minimal 4-layer board for Rezon, drawn in KiCad 10 and checked well enough to order.

## Done when
- [x] Every part listed with a reason (`hardware/rezon/README.md`)
- [x] Expected pin-to-net table typed from the datasheets (`hardware/rezon/pins_expected.csv`)
- [x] Schematic drawn, ERC clean, netlist equal to the table
- [x] Viktor reviewed the schematic
- [x] Board laid out, DRC clean with the manufacturer's limits
- [x] Viktor reviewed the layout and the three schematic changes in revision B
- [ ] Order files ready and a person approved the order

## Notes
- Decisions: [[D-034 Rezon is one product with one geophone]], [[D-035 Rezon board parts]] (both proposed). Background: [[Custom PCB tools and plan]].
- To check before ordering: stock and prices; the assembly panel (JLCPCB Standard assembly needs at least 70 × 70 mm).
- Documents for the team: [what we built and why](https://claude.ai/artifact/QTtBDD793PFgiZK8hYsjAq), [reaching a phone without Wi-Fi or a SIM](https://claude.ai/artifact/VCVukEoZzm7t3zgRLjrQRb). Private to Kaszti until shared.

### For Viktor's review of revision B
1. **D11** (1N4007W) in the light ring's supply: the LED datasheet wants 0.65 × supply on its data pin, 3.25 V at 5 V.
2. **C13** from 10 to 4.7 µF: the board is now at 7.5 µF on the USB 5 V line, under the 10 µF limit.
3. **R9** 10k from GPIO0 to 3.3 V, as Espressif recommends.
4. **The layout:** `hardware/rezon/kicad/rezon.kicad_pcb`, known gaps in `hardware/rezon/README.md`.

### Viktor's review of revision A, done (`hardware/rezon/rezon-schematic-revA.pdf`)
1. **Pins:** are the GPIOs fine for the firmware? ADC as on the rig, light ring on 48, button on 7, nothing on 0, 3, 45, 46.
2. **Geophone input:** 1k damping resistor with a jumper, two clamp diodes, 1k + 1k + 10 nF filter, negative side on ground as on the rig.
3. **Supplies:** 5 V through a 0.75 A resettable fuse, then 3.3 V (500 mA) and a separate 3.0 V for the converter's analog side.
4. **Light ring:** 5 V LEDs with 3.3 V data. OK, or add a level shifter?
5. **Anything missing** for bring-up? Eight test pads; no reset or boot button.

## Log
- 2026-12-15 created. Specification and pin table written; KiCad server switched to write mode at Kaszti's OK and test-started: schematic tools are there, board-drawing tools need KiCad's board editor open. Checked by script: all outer pads of KiCad's ESP32-S2-MINI-1 footprint match the S3-MINI-1 drawing, and the pin table matches KiCad's symbols
- 2026-12-15 schematic revision A drawn (58 parts, one A3 sheet): ERC 0 findings, 235 of 235 pins equal to the table, every part has a footprint with matching pads. Added a resettable fuse that the first parts list lacked. Waiting for Viktor's review before the layout
- 2026-12-15 Viktor approved schematic revision A (reported by Kaszti). Checked it against JLCPCB, Espressif, TI and USB rules: three small changes, revision B (60 parts, 239 of 239 pins, ERC 0). Board laid out: round, 34.5 mm, 4 layers, DRC 0 errors, 2 explained warnings, 0 open connections. 3D model with geophone exported
- 2026-12-15 desktop-db0e1qv: Viktor reviewed and approved revision B and the layout (reported by Kaszti). Technical description for technicians in Hungarian: `hardware/rezon/rezon-revB-muszaki-leiras-hu.pdf` (its cover still says B is not reviewed). Concept model of the finished product in Blender with labelled renders: `hardware/rezon/blender/` (case is a concept)
- 2026-12-17 JLCPCB answered the review request (`hardware/rezon/fab/jlcpcb-reply-2026-12-17.txt`): no problem found, but the real review comes only after ordering with Review Before Payment. Add the Depaneling Service and Confirm Parts Placement to the order. LED fee and edge overhang are settled in that review. The design files need no change
- 2026-12-17 Order options set in the JLCPCB cart: Confirm Parts Placement (+$0.45), depaneling (+$2.32), LED baking (+$7.94, subject to review). About $175 for boards and assembly, plus about $22.58 DHL. Submission for review and order number not confirmed yet. Nothing paid
