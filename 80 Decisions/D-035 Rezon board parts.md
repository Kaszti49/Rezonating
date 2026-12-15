---
type: decision
id: D-035
status: proposed
date: 2026-12-15
decided_by: []
tier: 1
supersedes:
---
# D-035 Rezon board parts

**Decision:** For the Rezon board, these parts replace the ones in [[D-004 Core parts]] and the 4-channel plan in [[D-015 Prototype ADC on ADC 15 Click]]:
- **Module:** ESP32-S3-MINI-1-N8 (8 MB flash, no PSRAM) instead of the N16R8.
- **ADC:** ADS131M02, 2 channels, as on the rig, instead of the ADS131M04. One channel reads the geophone, the other is grounded and shows the board's own noise.
- **Clock:** a fixed 8.192 MHz oscillator.
- **Power:** 5 V from a USB-C wall charger. No battery, no mains voltage on the board.
- **Not on the board:** microSD, RJ45 head ports, ADXL355, piezo inputs, SIM modem.

- **Size:** round, 34.5 mm, laid out on 2026-12-15.

The full list with a reason for every part, the pin map and the layout rules are in `hardware/rezon/README.md`.

**Why:** Kaszti wants the board round and as small as possible (2026-12-15) and chose the MINI-1 in chat. It is 15.4 × 20.5 mm against 18 × 25.5 mm. The rig firmware already runs without PSRAM, and the ADC and its pins stay the same, so the driver carries over.

**What it costs:** 8 MB of flash and only the chip's own memory limit how big a model can get. `firmware/main` currently stops with an error when there is no PSRAM, and `firmware/sdkconfig.defaults` is set for 16 MB; both need a change for this board.

**Rejected alternatives:** ESP32-S3-WROOM-1-N16R8 (board of about 42 mm, estimate); a mains supply on the board (dangerous to build and test, noisy next to the sensor, needs safety approval).

**Affects:** `hardware/rezon/`, `firmware/` (board settings, pin map), [[Master plan]], [[ADS131M04 driver]]. Flip `status` to `accepted` and fill `decided_by` in Obsidian.
