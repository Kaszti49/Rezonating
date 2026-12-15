---
type: research
kind: article
status: read
relevance: high
url: "https://jlcpcb.com/blog/kicad-mcp-how-to-design-a-pcb-with-claude-code"
---
# Custom PCB tools and plan

**Takeaway for Rezonating:** Use **KiCad 10 with the kicad-mcp-pro server**: free, local, read-only until we allow writing, and already used with Claude on a published test board. Let the fab solder everything small. Put the **1 kΩ geophone shunt on the PCB**, so nobody solders resistors again; the geophone then only needs a two-wire plug. No method guarantees a first board without faults, but reusing the rig's pin map, checking the netlist against the datasheets and adding repair options make a second order unlikely to be needed for a basic mistake (inferred). The board outline waits for the product idea.

Asked by Kaszti on 2026-12-15. Everything here was checked that day. Nothing is ordered, installed or decided.

## 1. Software

| Option | For | Against |
| --- | --- | --- |
| **KiCad 10 + [kicad-mcp-pro](https://github.com/oaslananka/kicad-mcp-pro)** (recommended) | Free; text files that fit git; starts with 25 read-only tools, writing is opt-in; ERC/DRC run KiCad's own engines; v4.30.4, pushed 2026-12-15 | AGPL-3.0; no autorouter in the version JLCPCB tested |
| KiCad + [KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server) | Most used (3,943 stars), MIT, 263 tools, Freerouting built in | Write access from the start |
| EasyEDA Pro + [its API skill](https://github.com/easyeda/easyeda-api-skill) | Direct link to JLCPCB parts and ordering | The bridge has no authentication (skill 1.1.43); tied to one vendor's editor |

**What Claude does badly here.** JLCPCB published two Claude tests. Both ended with zero DRC errors, but in the KiCad one two overlapping labels joined two nets and ERC gave only a warning; a pin-by-pin netlist comparison found it. That KiCad board had not been built or bench-tested. In the EasyEDA one the same kind of check found six missing GND connections. So ERC and DRC are not enough.

pc-10 has no KiCad in `C:\Program Files\KiCad`, and its Java is 1.8; the EasyEDA test used Java 21 for Freerouting.

## 2. What goes on the board (draft)

| Block | Part | Why, source |
| --- | --- | --- |
| Processor | ESP32-S3-WROOM-1-N16R8 module | Same chip as the rig. Antenna at or over the board edge, 15 mm clear in all directions inside the case (Espressif) |
| Power and data | USB-C, ESD protection, 3.3 V regulator | Espressif: 3.3 V supply of at least 500 mA |
| ADC | ADS131M04, 4 channels | D-004, D-015. 1 µF on AVDD and DVDD, 220 nF on CAP, one whole layer as ground (TI) |
| Clock | 8.192 MHz oscillator, resistor in series | Replaces the LTC6903 and its set-up step. TI suggests source termination |
| Each geophone input | plug → 1 kΩ shunt → clamp → 1 kΩ in each line + 10 nF C0G → ADC | The filter is TI's Figure 9-1. Absolute limit AGND − 1.6 V to AVDD + 0.3 V |
| Storage | microSD on its own SPI bus | The ADC needs SPI mode 1; avoids sharing the bus |
| Digital sensor | I²C connector for the ADXL355 | Appliance pack |
| Service | reset and boot buttons, LED, test points, spare GPIO header | Bring-up and repair |

**Why the clamp:** with the shunt the SM-24 gives 20.9 V/(m/s) (calculated), so about 77 mm/s of floor or handling speed reaches 1.6 V (calculated). A knock on the geophone could do that (inferred).

**Layers:** four. TI asks for a whole ground layer (its example needs at least two layers). Espressif recommends four for designs with the bare chip; with the module two could work, but four makes the analog side easier (inferred).

## 3. The 1 kΩ resistor

- It damps the coil. The datasheet gives 0.25 open, 0.60 at 1,339 Ω and 0.69 at 1,000 Ω.
- Damping follows 0.25 + 605 / (375 + R) (fitted to the 1,000 Ω point; gives 0.603 at 1,339 Ω). One ohm of cable changes 0.6900 to 0.6897. **Electrically it can sit on the PCB**, behind a short cable.
- A [guide for the Geofón audio sensor](https://knowledge.lom.audio/guides/geofon-damping-mod/) says an added resistor must go directly across the element's pins. The same guide counts the recorder's input impedance, at the far end of the cable, as the damping load, so a load after a cable does damp the coil. Keep our pair short and twisted, and confirm it by comparing one geophone both ways.
- **Never fit two.** Our geophones already carry one. With a second on the PCB the shunt is 500 Ω: damping 0.94 and 21 % less signal (calculated). Remove the old ones, or leave the PCB one disconnected.
- Give each shunt a solder jumper, so a channel can serve a piezo head.

| Way to connect | Soldering | Verdict |
| --- | --- | --- |
| Shunt on the main PCB, geophone on a cable with a locking plug | two wires per geophone, once | **recommended** |
| Small round PCB on the geophone's pins, with shunt and plug | two pins per geophone, once | neat if geophones become separate heads |
| Geophone soldered straight to the main PCB | two pins | no: it ties the floor sensor to the board and case |
| Push-on or crimp contacts on the pins | none | possible; pin diameter and spacing are not in the datasheet, measure them |

## 4. Making the first board work

1. **Reuse what works:** the pin map of `firmware/rig-s3` (SCK 12, MISO 13, MOSI 14, CS 11, DRDY 10, RST 8). GPIO 9 becomes free. The firmware still needs the 4-channel frame.
2. **Copy reference circuits** from TI and Espressif; invent nothing.
3. **Check connections by script:** export the netlist and compare every pin with a table typed from the datasheets.
4. **Check shapes:** every footprint against its package drawing; print the board 1:1 and lay the real parts on it; put the 3D model in the FreeCAD case.
5. **Run ERC, DRC with the fab's limits, and the fab's DFM check.** Zero unexplained warnings.
6. **Viktor reviews** the schematic before layout starts, and the layout before ordering.
7. **Build in repairs:** test points on every supply and SPI line, 0 Ω links between blocks, spare unfitted pads.
8. **Order few:** have about two boards assembled and keep the rest bare. The minimum quantity was not checked.
9. **Bring up in order:** supplies, USB, ADC ID, sample rate, shorted-input noise, then one geophone side by side with the rig.

## 5. Cost (JLCPCB, USD, before shipping and VAT)

| Fee | Economic | Standard |
| --- | --- | --- |
| Setup | 8.18 | 25.56 per side |
| Stencil | 1.53 | 8.21 per side |
| Per different part | 3.07, extended only | 1.53, all |

- The ESP32-S3-WROOM-1-N16R8 is listed **Standard only**; the ADS131M04 is allowed in both. With about 30 different parts the fixed fees come to about USD 80 (calculated), plus boards, parts, shipping and VAT. The total needs a live quote.
- ADS131M04 stock: 1,667 (JLCPCB) and 1,242 (LCSC) in a search summary. Check again before ordering.

## Open
- **Answered 2026-12-15:** the product is Rezon, one geophone under a round board on a plug, plugged in, no ports ([[D-034 Rezon is one product with one geophone]]). The draft in section 2 is replaced by `hardware/rezon/README.md`.
- Product idea: case shape, geophones inside or on cables, how many, battery or not, RJ45 ports or not.
- A PCB makes the node robust. It doesn't by itself improve person ID, which was close to 50/50 confidence live on 2026-12-14. If tests show that 3 or 4 geophones help, that changes the board.
- SM-24 pin diameter and spacing.

## Sources
- TI ADS131M04 datasheet SBAS890D, sections 9.1.2, 10 and 11: https://www.ti.com/lit/ds/symlink/ads131m04.pdf
- SM-24 datasheet: https://cdn.sparkfun.com/datasheets/Sensors/Accelerometers/SM-24%20Brochure.pdf
- Espressif layout and schematic guides: https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html
- JLCPCB tests with Claude: https://jlcpcb.com/blog/kicad-mcp-how-to-design-a-pcb-with-claude-code and https://jlcpcb.com/blog/claude-code-pcb-design
- JLCPCB assembly fees: https://jlcpcb.com/help/article/pcb-assembly-price
- Assembly type: https://jlcpcb.com/partdetail/C2913202 and https://jlcpcb.com/partdetail/C2862562
- Related: [[ADS131M04 datasheet]], [[SM-24 geophone]], [[D-015 Prototype ADC on ADC 15 Click]], [[OTIO case v1]], [[Footstep direction with two geophones]]
