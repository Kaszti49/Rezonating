"""Record one round: live pass detection that marks in the Lab, stop after the target, refine the label edges from the WAV.

Usage: python autopass.py <body.json> <runner_step_index> <target_passes>
Marks go through POST /api/record/mark (the runner gives person/pace/shoes), so the Lab's runner card counts them.
After the stop each live label's edges are moved to the matching pass found in the WAV (Review API, one save).
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt

B = "http://127.0.0.1:8765"
body_file, idx, target = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
HERE = os.path.dirname(os.path.abspath(__file__))
BLK = 0.2  # live block, s
GAP_END = 2.0  # quiet this long ends a pass, s
MIN_BLOCKS = 2  # a pass needs at least this many active blocks, else its mark is deleted
QUIET_AFTER = 3.0  # after the last pass, this long quiet before stopping
START_HOLD = float(os.environ.get("AUTOPASS_START_HOLD_S", "3.0"))  # no pass may start in the first seconds (people settling after the start)
PAD = 0.5  # label padding around the steps found offline, s


def call(method, path, body=None, timeout=60, ok_err=False):
    req = urllib.request.Request(
        B + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        msg = f"HTTP {e.code} {path}: {e.read().decode()[:600]}"
        if ok_err:
            return {"error": msg}
        raise SystemExit(msg) from None


def note(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


rec = call("POST", "/api/record/start", json.load(open(body_file)))
session = rec["session"]
r = call("POST", "/api/record/runner/goto", {"index": idx}) if idx else call("GET", "/api/record/runner")
step = r["steps"][idx]
note("started", session, "runner at", r["current"], step["key"], f"{step['done']}/{step['target']}")
time.sleep(1.5)
q = call("GET", "/api/view/levels?stream=adc_raw&window_s=1.2")["channels"]
quiet = max(c["std"] for c in q)
thr = min(max(10 * quiet, 1.5e-3), 3.0e-3)
thr = max(thr, float(os.environ.get("AUTOPASS_MIN_THR_MV", "0")) / 1000)  # per-call floor, e.g. 4 for slow rounds
note(f"quiet std {quiet * 1000:.3f} mV, live threshold {thr * 1000:.2f} mV")

passes, cur, last_active, t_start, done_at = 0, None, None, time.time(), None
while True:
    t = time.time()
    lv = call("GET", f"/api/view/levels?stream=adc_raw&window_s={BLK}")["channels"]
    pk = max(c["peak"] - abs(c["mean"]) for c in lv)
    clipped = sum(c["clipped"] for c in lv)
    if pk > thr and passes < target and t - t_start >= START_HOLD:
        if cur is None:
            m = call("POST", "/api/record/mark", {"edge": "start"}, ok_err=True)
            if "error" in m:
                note("mark start refused:", m["error"])
                time.sleep(BLK)
                continue
            cur = {"id": m["mark"]["id"], "t0": t - t_start, "n": 0, "peak": 0.0, "clipped": 0}
        cur["n"] += 1
        cur["peak"] = max(cur["peak"], pk)
        cur["clipped"] += clipped
        last_active = t
    elif cur is not None and t - last_active >= GAP_END:
        if cur["n"] >= MIN_BLOCKS:
            m = call("POST", "/api/record/mark", {"edge": "end"}, ok_err=True)
            if "error" in m:
                note("mark end refused:", m["error"])
            else:
                passes += 1
                note(
                    f"pass {passes}/{target}: {cur['t0']:.1f} s, peak {cur['peak'] * 1000:.1f} mV, clipped {cur['clipped']}"
                )
        else:
            call("POST", "/api/record/mark", {"edge": "end"}, ok_err=True)
            d = call("DELETE", f"/api/record/labels/{cur['id']}", ok_err=True)
            note(f"blip at {cur['t0']:.1f} s ({cur['peak'] * 1000:.1f} mV) deleted", d.get("error", ""))
        cur = None
    if passes >= target and cur is None and done_at is None:
        done_at = t
    if done_at and t - max(done_at, last_active or 0) >= QUIET_AFTER:
        break
    time.sleep(max(0.0, BLK - (time.time() - t)))

res = call("POST", "/api/record/stop", timeout=180)
st = res["streams"][0]
note(
    "stopped ok",
    res["ok"],
    "loss",
    st["loss"],
    "labels",
    st["labels"],
    "problems",
    res["problems"],
    st["problems"],
    "validation",
    res["validation"]["ok"],
)

# --- refine the edges from the WAV (5-80 Hz, 50 ms blocks, same gap rule) ---
rv = call("GET", f"/api/review/sessions/{session}")["streams"]["adc_raw"]
fs, x = wavfile.read(os.path.join(res["path"], rv["wav"]))
sr = rv["sample_rate"]
v = x.astype(float) * rv["channels"][0]["scale"]
y = np.abs(sosfiltfilt(butter(4, [5, 80], "bandpass", fs=fs, output="sos"), v, axis=0)).max(axis=1)
b = int(0.05 * fs)
n = len(y) // b
pk = y[: n * b].reshape(n, b).max(axis=1)
othr = max(10 * np.percentile(pk, 20), 1.0e-3)
act = pk > othr
segs, i, gapb = [], 0, int(GAP_END / 0.05)
while i < n:
    if act[i]:
        j, k = i, i + 1
        while k < n and k - j <= gapb:
            if act[k]:
                j = k
            k += 1
        if act[i : j + 1].sum() >= 2:
            segs.append((max(0, i * b - int(PAD * fs)), min(rv["frames"], (j + 1) * b + int(PAD * fs))))
        i = j + 1
    else:
        i += 1
labels = rv["labels"]
walk = [k for k, l in enumerate(labels) if l["label"] == "walk"]
note(f"offline: {len(segs)} segments, {len(walk)} walk labels, threshold {othr * 1000:.2f} mV")
moved, unmatched = 0, []
for k in walk:
    l = labels[k]
    ov = [s for s in segs if s[0] < l["i1"] and s[1] > l["i0"] - int(1.0 * fs)]
    if len(ov) != 1:
        unmatched.append((k, round(l["t0"], 1), len(ov)))
        continue
    a, c = ov[0]
    # move end first when the new start lies past the old end, else start first (an edge may not pass the other)
    order = [("end", c), ("start", a)] if a >= l["i1"] else [("start", a), ("end", c)]
    for edge, iv in order:
        labels = call(
            "POST",
            f"/api/review/sessions/{session}/edit",
            {"stream": "adc_raw", "labels": labels, "op": {"kind": "move", "n": k, "edge": edge, "i": int(iv)}},
        )["labels"]
    moved += 1
sv = call(
    "PUT",
    f"/api/review/sessions/{session}/labels",
    {"stream": "adc_raw", "labels": labels, "version": rv["version"]},
    ok_err=True,
)
note(
    "refined",
    moved,
    "labels; unmatched",
    unmatched,
    "save",
    sv.get("saved"),
    sv.get("problems") or sv.get("error", ""),
    "validation",
    (sv.get("validation") or {}).get("ok"),
)
json.dump(
    {
        "session": session,
        "step": step["key"],
        "segments_s": [[a / sr, c / sr] for a, c in segs],
        "labels": labels,
        "result": res,
        "save": sv,
    },
    open(os.path.join(HERE, f"autopass_{session}.json"), "w"),
    indent=1,
    default=str,
)
note("DONE")
