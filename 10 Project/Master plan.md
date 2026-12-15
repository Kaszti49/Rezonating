---
type: project
cssclasses: [rz-wide]
---
# Master plan

The full plan lives in the shared Claude doc **Rezonating Master Plan v1** (architecture, universality, packs, hardware, firmware, data, integration, first order, risks). This note keeps the parts we look up most often.

> **2026-12-15:** Rezon, the first product, has one fixed geophone, no swappable heads and no localization ([[D-034 Rezon is one product with one geophone]], [[D-035 Rezon board parts]], both proposed). What its board needs is in `hardware/rezon/README.md`. The architecture and the head, RJ45 and 4-channel lines below describe the general platform, not Rezon.

## Architecture in one line
Heads identify themselves (EEPROM descriptor) → packs declare what they need (`pack.json`) → the node runs every pack whose heads are present → events go to Home Assistant over MQTT, raw data to microSD.

## Hardware
- **MCU:** ESP32-S3 N16R8 (16 MB flash, 8 MB PSRAM). GPIO 35–37 are taken by the PSRAM.
- **ADC:** ADS131M04, 4 simultaneous channels, 24-bit, needs an 8.192 MHz clock on CLKIN.
- **Head ports:** RJ45. Pins 1–2 analog ±, 3–6 I2C, 4–5 +3.3 V, 7–8 GND. Label them "not Ethernet".
- **Heads:** SM-24 geophone (direct to ADC, gain 32–64), ADXL355 (I2C), piezo (buffer + clamp, mandatory).
- **First prototype:** 2 SM-24 geophones on an ADC 15 Click (ADS131M02, 2 channels, own clock) + 1 ADXL355 on I2C, wired directly to the ESP32-S3 and recording to microSD ([[ORD-001 First rig]], [[D-015 Prototype ADC on ADC 15 Click]], proposed). The Rezon board keeps the ADS131M02 ([[D-035 Rezon board parts]], proposed).

## Engines
| Engine | Used by |
| --- | --- |
| classifier | footstep-id, fall |
| anomaly | appliance |
| localizer | later packs |
| rule | fall (stillness), later packs |

## Tier 1 (change only with a decision note)
Dataset format and sidecar schema · head descriptor and pack manifest schemas · firmware core (acquire, buffer, timestamps, pack loader) · shared feature code.

## Top risks
1. Concrete slabs damp footsteps: the first rig's first recordings answer it (the phone kill test was dropped on 2026-10-05).
2. Person ID weaker in a real home (one student replication reached 67%).
3. Fall false alarms.
4. ADC 15 Click stock is thin and some shops list it as retired: buy 2 if possible. (The hand-soldering risk is gone with the ready-made board.)
5. Five people walking at once may be impossible to tell apart with one geophone ([[D-036 Footstep-id works on any floor and in a crowd of five]], [[EXP-010 Known walker in a simulated crowd]]). Tested step by step: 2, then 3, then 5 people.
