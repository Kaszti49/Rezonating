import json
import sys

persons = sys.argv[1].split(",")
rnd = sys.argv[2]
extra = sys.argv[3] if len(sys.argv) > 3 else ""
gain = sys.argv[4] if len(sys.argv) > 4 else "8"
notes = (
    "office lab, ground floor, laminated wood, both in boots, 4 m line 1.0 m in front of the case, "
    "geophones along the line (ch0 right = top end, ch1 left = bottom end, 123 mm apart; x along the line, "
    "case centre origin), gain "
    + gain
    + ", round "
    + rnd
    + ", walkers recorded in blocks not turns (deviates from walk-pass-v2). "
    "Passes marked live by Claude's step detector via the mark API (src key = detector, not a person); "
    "edges refined from the signal after stop." + extra
)
assert len(notes) <= 500, len(notes)
body = {
    "protocol": "walk-pass-v2",
    "site": "office",
    "room": "lab",
    "floor": "ground",
    "surface": "laminated wood",
    "persons": persons,
    "runner": True,
    "marker": True,
    "marker_host": "192.168.0.57",
    "sensors": [
        {"stream": "adc_raw", "ch": 0, "position_m": [0.0615, 0]},
        {"stream": "adc_raw", "ch": 1, "position_m": [-0.0615, 0]},
    ],
    "notes": notes,
}
json.dump(body, open(f"body_{rnd}.json", "w"))
print(len(notes), "chars")
