"""silence.py <body.json> <runner index>: start, goto the timed silence step, mark start once the floor is still,
let the Lab end its countdown, then stop."""

import json
import sys
import time
import urllib.request

B = "http://127.0.0.1:8765"


def call(m, p, body=None, timeout=60):
    req = urllib.request.Request(
        B + p,
        method=m,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def note(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


body, idx = json.load(open(sys.argv[1])), int(sys.argv[2])
rec = call("POST", "/api/record/start", body)
session = rec["session"]
r = call("POST", "/api/record/runner/goto", {"index": idx})
st = r["steps"][idx]
note("started", session, "runner at", r["current"], st["key"], st.get("kind"))
t0 = time.time()
while True:
    lv = call("GET", "/api/view/levels?stream=adc_raw&window_s=1.5")["channels"]
    if any(c["peak"] is None for c in lv):  # buffer is empty right after the start
        time.sleep(0.5)
        continue
    pk = max(c["peak"] for c in lv)
    if pk < 1.5e-3 or time.time() - t0 > 30:
        break
    time.sleep(0.5)
m = call("POST", "/api/record/mark", {"edge": "start"})
note(f"mark start sent at {time.time() - t0:.1f} s after start (floor peak {pk * 1e3:.2f} mV)", json.dumps(m)[:200])
while True:
    time.sleep(1.0)
    r = call("GET", "/api/record/runner")
    st = r["steps"][idx]
    if st["done"] >= st["target"] or time.time() - t0 > 120:
        break
note("runner step", st["key"], f"{st['done']}/{st['target']}", st.get("status"), "countdown", r.get("countdown"))
time.sleep(1.0)
res = call("POST", "/api/record/stop", timeout=180)
s = res["streams"][0]
note(
    "stopped ok",
    res["ok"],
    session,
    s["duration_s"],
    "s loss",
    s["loss"],
    "labels",
    s["labels"],
    "problems",
    res["problems"],
    s["problems"],
    "validation",
    res["validation"]["ok"],
)
