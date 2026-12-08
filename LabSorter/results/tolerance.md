# Calibration tolerance study

Config: `C:\Users\benedek.kaszti\Desktop\EP_RezonatingProject\LabSorter\config\shelf_current.yaml`. Robot believes it is perfectly aligned; it is actually off by the given amount on one axis.

| axis | error (mm) | C03R2-B4 | C06R1-A2 |
|---|---|---|---|
| x | -16 | FAIL: axis did not reach target (p: -4.5 mm) | not run |
| x | -12 | ok (1.6 mm) | FAIL: path blocked for 60 s (tof_tray_hi_px, 0.42 m) |
| x | -8 | FAIL: axis did not reach target (h: +115.5 mm) | not run |
| x | +8 | FAIL: axis did not reach target (h: +115.6 mm) | not run |
| x | +12 | FAIL: axis did not reach target (h: +3.1 mm) | not run |
| x | +16 | FAIL: axis did not reach target (p: -4.5 mm) | not run |
| z | -3 | FAIL: axis did not reach target (h: -4.8 mm) | not run |
| z | -2 | FAIL: axis did not reach target (h: -5.1 mm) | not run |
| z | -1.5 | FAIL: C03R2-B4 not seated: 188.2 mm from home | not run |
| z | -1 | FAIL: axis did not reach target (h: -2.0 mm) | not run |
| z | +1 | ok (0.5 mm) | ok (0.5 mm) |
| z | +1.5 | ok (0.5 mm) | ok (0.6 mm) |
| z | +2 | ok (0.3 mm) | ok (0.8 mm) |
| z | +3 | FAIL: C03R2-B4 not seated: 2598.9 mm from home | not run |
| y | -4 | FAIL: C03R2-B4 not seated: 4.2 mm from home | not run |
| y | -2 | ok (2.4 mm) | ok (2.6 mm) |
| y | +0.5 | ok (0.6 mm) | ok (0.4 mm) |
| y | +1.5 | touches f_C03R2_31, f_port_3 | ok (1.1 mm) |
