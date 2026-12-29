# SPI checksum sweep for the S3 rig (throwaway)

Counts bad ADC frames (output CRC) at 2 MHz, 1 MHz, 500 kHz and 250 kHz, each with default and weak pin drive.
Built on 2026-12-29, **never run on the board**. Why: the open high flag of 2026-12-29 (the rig loses samples).

1. Copy `firmware/rig-s3` and `firmware/bringup-esp32` side by side into a temporary folder (without `build`).
2. `python patch_sweep.py <temp>/bringup-esp32/main/bringup_main.c`
3. From PowerShell in `<temp>/rig-s3`: `eim run "idf.py build" v6.0`, then, with a person's OK,
   `eim run "idf.py -p COMx flash" v6.0`
4. `python read_report.py 30 COMx reset` (needs pyserial; COMx = the UART/COM port): read the `[SWEEP]` lines.
5. Flash `firmware/rig-s3` back.

A slower clock with 0 bad frames: the wires are marginal, and a slower `ADC_SPI_HZ` is a way out (a frame has 96 bits
and must fit well inside 500 us). Bad at every speed: a wire or a solder joint.
