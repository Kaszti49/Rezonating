"""Throwaway: replay recorded WAVs through the Lab's real Locate + person code (ring, live detector, anchor, model,
check mode), as if the rig were streaming. Usage: python lab_replay.py STATE_DIR SESSION_DIR TRUTH [SESSION_DIR TRUTH ...]
"""

import json
import sys
from pathlib import Path

import numpy as np

from rezonating_lab.core.ringbuf import SampleRing
from rezonating_lab.server.locate import Locator
from rezonating_ml.io import read_wav


class Mgr:
    def __init__(self, ring, fs):
        self.rings, self.fs, self.events = {0: ring}, fs, []

    def stream_names(self):
        return {0: "adc_raw"}

    def stream_info(self, sid):
        return {"fs_hz": self.fs}

    def publish(self, ev):
        self.events.append(ev)

    def host_log(self, msg, level=3):
        print("log:", msg)


state = Path(sys.argv[1])
pairs = list(zip(sys.argv[2::2], sys.argv[3::2], strict=True))
for sess, truth in pairs:
    d = Path(sess)
    side = json.loads(next(d.glob("*.adc.json")).read_text(encoding="utf-8"))
    codes, _ = read_wav(next(d.glob("*.adc.wav")))
    fs = float(side["sample_rate_measured"])
    ring = SampleRing(2, len(codes) + 10)
    mgr = Mgr(ring, fs)
    loc = Locator(mgr, state / "locate.json")
    loc.person.log_path = None  # do not write the replay into the real check log
    loc.person.set_truth(truth, None)
    for i in range(0, len(codes), 200):  # 0.1 s blocks, like the live link
        ring.write(i, codes[i : i + 200, :2].astype(np.int32))
        loc.tick()
    checks = [e for e in mgr.events if e["type"] == "locate_check"]
    t = loc.view()["person"]["check"]["tally"]
    walks = [lb for lb in side["labels"] if lb["label"] == "walk"]
    print(f"{d.name} truth {truth}: Locate steps {loc.steps}, fingerprinted {sum(c['scored_steps'] for c in checks)}, "
          f"labelled passes {len(walks)}, walks scored {len(checks)}: right {t['right']}, unknown {t['unknown']}, "
          f"wrong {t['wrong']}, too short {t['too_short']}")  # fmt: skip
    for c in checks[:12]:
        print(f"   {c['walker']:8s} conf {c['confidence'] if c['confidence'] is None else round(c['confidence'], 2)} "
              f"steps {c['scored_steps']}/{c['steps']} pace {c['pace']} cad {c['cadence_spm'] and round(c['cadence_spm'])}")  # fmt: skip
