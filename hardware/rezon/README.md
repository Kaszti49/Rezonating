# Rezon board, revision B (specification)

Rezon is one product of the Rezonating brand: a round device that stands on the floor, stays plugged in, detects
falls and recognises who is walking, from **one** SM-24 geophone. This file says what is on its board and why. The
KiCad project is in `kicad/`. Status (2026-12-15): **schematic and layout done and clean in KiCad's checks; nothing
ordered.** Viktor approved schematic revision A, then revision B with the layout (reported by Kaszti, 2026-12-15).

Decisions behind it: D-034 (one geophone, no localization) and D-035 (parts), both proposed.

## What the board must do

1. Read one geophone at 2 kSPS with 24 bits, with no lost samples.
2. Run the fall detector and the person model on the device.
3. Send the alarm over Wi-Fi. A phone notification and a phone call are made by an online service, not by the board.
4. Show its state with a soft light ring, and cancel a false alarm with an "I'm OK" button.
5. Run from a 5 V USB-C wall charger. No battery, and **no mains voltage on the board**.

## Parts and why each one is there

| Block | Part | Why it is needed |
| --- | --- | --- |
| Processor and Wi-Fi | ESP32-S3-MINI-1-N8, 15.4 × 20.5 mm | Same chip as the rig, so the code carries over. Smaller than the WROOM-1 (18 × 25.5 mm). 8 MB flash, no PSRAM; the rig firmware doesn't use PSRAM |
| Converter (ADC) | ADS131M02IRUKR, 3 × 3 mm | Same chip as the rig, so the driver and the recordings stay comparable. 24 bits with built-in gain, so no separate amplifier |
| Second ADC channel | inputs tied to analog ground | TI allows it. It shows the board's own noise all the time, for free |
| ADC clock | 8.192 MHz oscillator SiT1602 (LCSC C347720), 3.3 V, 2.0 × 1.6 mm, 33 Ω in series | The ADC has no clock of its own and stops without one. A fixed-frequency oscillator (listed as ±25 ppm) replaces the LTC6903 (up to 1.65 % off) and its set-up step |
| Geophone plug | JST GH, 2 pins, locking, on the underside | The geophone stands on the floor under the board. The plug locks, so it can't shake loose |
| Damping resistor | 1 kΩ 1 % across the geophone, with a solder jumper | Damps the coil to 0.69 (SM-24 datasheet). On the board, nobody has to solder it to a geophone again |
| Input protection | two 1N4148WS diodes, one each way | A knock can push the coil past the ADC's limit of 1.6 V below ground. The diodes hold it to about ±0.7 V |
| Input filter | 1 kΩ in each wire and 10 nF C0G between them | TI's recommended filter (ADS131M02 datasheet, Figure 9-1). Also limits the current in a knock |
| 3.3 V supply | TLV75533PDRV, 500 mA, 2 × 2 mm with heat pad | Espressif asks for at least 0.5 A. A linear regulator adds no switching noise next to the sensor |
| Quiet 3.0 V supply | TPS7A2030PDQN, 1 × 1 mm | Feeds only the analog side of the ADC, so Wi-Fi bursts and the lights don't show up as vibration |
| USB-C socket | 16-pin, USB 2.0 | Power, flashing and recording to the Lab over one cable |
| USB-C resistors | 2 × 5.1 kΩ | Without them a USB-C charger gives no power |
| Fuse | resettable, 0.75 A, 0805 | The device is plugged in day and night. A short circuit then can't pull the charger's full current; the fuse recovers by itself |
| USB protection | USBLC6-2P6 | Static shocks from plugging and touching |
| Light ring | 8 × WS2812B-2020 (2 × 2 mm, any colour) around the edge | Behind a frosted ring in the case it reads as one soft glow, not as separate LEDs. Can breathe, fade and change colour |
| Light supply | 100 nF at each LED, 4.7 µF for the ring, 330 Ω in the data line | Keeps the LED current pulses local and the data clean. 4.7 µF keeps the whole board under USB's 10 µF limit (7.5 µF in total) |
| Light supply diode (D11) | 1N4007W, 1 A | The LED wants a data signal of 0.65 × its supply: 3.25 V at 5 V, and the processor sends 3.3 V. The diode lowers the supply to about 4.3 V, so about 2.8 V is enough |
| Boot resistor (R9) | 10 kΩ from GPIO0 to 3.3 V | Espressif recommends it; the board then starts normally after every power cut |
| "I'm OK" button | B3U-1000P, 3 × 2.5 mm, on top | The case lid presses it, so there is no visible button |
| Reset circuit | 10 kΩ + 1 µF on EN | Espressif's recommended start-up delay |
| Decoupling | 22 µF + 100 nF at the module; 1 µF on AVDD and DVDD, 220 nF on CAP at the ADC; 1 µF at each regulator's input and output | Datasheet values |
| Test pads | 5V, 3V3, 3V0A, GND, EN, IO0, TXD0, RXD0 | Bring-up and rescue. Shorting IO0 to GND during reset forces flashing mode |

**Left out on purpose:** battery and charger, SIM modem, microSD (recordings go over USB, as on the rig), RJ45 head
ports, ADXL355 connector, buzzer, reset and boot buttons, mounting holes (the case clamps the edge).

## Pin map

The ADC keeps the GPIOs of `firmware/rig-s3`, so the same firmware settings work. `pins_expected.csv` has every
pin of every part.

| Signal | GPIO | MINI-1 pin |
| --- | --- | --- |
| ADC SCLK | 12 | 16 |
| ADC DOUT (MISO) | 13 | 17 |
| ADC DIN (MOSI) | 14 | 18 |
| ADC CS | 11 | 15 |
| ADC DRDY | 10 | 14 |
| ADC SYNC/RESET | 8 | 12 |
| USB D− / D+ | 19 / 20 | 23 / 24 |
| Light ring data | 48 | 30 |
| "I'm OK" button (to GND, internal pull-up) | 7 | 11 |

GPIO 0, 3, 45 and 46 set the boot mode, so nothing drives them (GPIO 0 has a pull-up). LED and button GPIOs may move if routing needs it.

## Files

| File | What it is |
| --- | --- |
| `kicad/rezon.kicad_pro` | Open this one in KiCad 10 |
| `kicad/rezon.kicad_sch` | The schematic, one A3 sheet |
| `kicad/rezon.kicad_pcb` | The board: placed, routed, checked |
| `kicad/rezon.kicad_dru` | One extra rule, for the USB socket's own pads |
| `rezon-schematic-revB.pdf` | The schematic as a PDF, for reading without KiCad. `revA` is the version Viktor approved |
| `3d/rezon-revB.step`, `.glb` | The 3D model, geophone included. The `.glb` is not in git (11 MB); export it again from KiCad |
| `3d/*.step` (other files) | Simple bodies for parts KiCad has no model for |
| `rezon-revB-muszaki-leiras-hu.pdf` | Technical description for technicians, in Hungarian. Its cover predates Viktor's approval of revision B |
| `case/` | CNC case, revision A: parametric model, STEP files, Hungarian drawing set for the machinist. Not made or tested yet; its README lists what to settle first |
| `blender/` | Concept model of the finished product (case, board, geophone, cables) with labelled renders. The case is a concept, not a checked design. `build_rezon_concept.py` rebuilds it; its top comment says how |
| `pins_expected.csv` | What each pin must connect to |
| `scripts/check_netlist.py` | Compares the schematic with that table |
| `scripts/build_schematic.py` | Draws the schematic |
| `scripts/build_board.py`, `route_board.py` | Place the parts, route the tracks, fill the copper |
| `scripts/build_models.py` | Makes the simple 3D bodies |

The `build_*` scripts **overwrite** their files: stop using them once someone edits the schematic or board by hand.

## Shape and layout rules

- **Round, 34.5 mm.** Cut flat at the antenna side, so that the module's antenna sticks out into free air but stays
  inside the circle. The geophone under it is 25.4 mm wide.
- **Four layers:** parts and signals, whole ground, ground with a few supply tracks, parts and signals. Parts on both
  sides, so it needs JLCPCB's Standard assembly, which takes nothing under 70 × 70 mm: several boards on one panel.
- **Limits used:** track 0.15 mm, space 0.12 mm, via 0.5 / 0.2 mm, copper to edge 0.25 mm. JLCPCB allows 0.09, 0.09,
  0.45 / 0.2 and 0.2 mm.
- **Top:** module, light ring, button, USB-C at the edge opposite the antenna. **Underside:** ADC, its supply and
  filter, geophone plug.
- **Antenna at the edge,** with no copper, parts or LEDs under or beside it. Espressif recommends 15 mm of clearance in
  all directions, also inside the case.
- **The analog side stays away** from the antenna, the USB lines, the oscillator and the LED supply. Geophone wires
  run as a pair.
- **One ground plane, not split.** The heat pad of the ADC goes to ground.

## Known risks

1. **Metal near the antenna.** The geophone is a 74 g metal can below a board not much wider than itself, so the 15 mm
   clearance will be hard to keep. Shift the geophone away from the antenna side and measure the Wi-Fi range.
2. **Light noise.** The LEDs switch their current quickly. Record with the ring off and on and compare the noise.
3. **Two damping resistors.** Our geophones already carry a 1 kΩ resistor. Remove it, or leave the board's jumper
   open; with both, the signal drops about 21 % (calculated).
4. **Espressif's advice not fully met:** parts on the underside, 3.3 V track 0.6 instead of 0.635 mm, USB pair not set to
   90 Ω and without series resistors. Accepted for the size; USB data is only used for flashing and recording.
5. **The board doesn't improve detection.** Person and fall recognition still depend on recordings and the models; the
   fall detector has three staged falls so far.
6. **Geophone wire.** The plug opens towards the edge, so the case needs room for the wire to turn.

## Checks before ordering

1. `python hardware/rezon/scripts/check_netlist.py`: 0 differences. ERC alone has missed wrong joins.
2. ERC, then DRC with the manufacturer's limits, with no unexplained warnings. State on 2026-12-15: ERC 0, DRC 0 errors
   and 2 warnings (the module's printed outline runs past the edge at the antenna), 0 open connections.
3. Compare each footprint with its datasheet drawing. KiCad has no MINI-1 footprint for the S3; its symbol points to
   `ESP32-S2-MINI-1`. All its outer pads match the S3 land pattern in the datasheet (compared by script, 2026-12-15).
4. Viktor reviews the schematic before layout, and the layout before ordering.
5. A person approves the order.

## Sources

ADS131M02 (TI SBAS853A), ESP32-S3-MINI-1 datasheet v1.7, TLV755P (SBVS320D), TPS7A20 (SBVS338H), Espressif's ESP32-S3
PCB layout guide and schematic checklist, WS2812B-2020 datasheet (LCSC C965555), JLCPCB capability pages, Microchip
AVR1017 (USB capacitance). Stock seen in cached search results on 2026-12-15, to be checked again: ADS131M02IRUKR LCSC C5215160,
ESP32-S3-MINI-1-N8 LCSC C2913206, 8.192 MHz oscillators C49361985 (2520) and C347720 (2016). Background:
`60 Research/Custom PCB tools and plan.md`.
