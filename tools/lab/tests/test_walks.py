"""The Walks page's server side (WEB_API.md section 17): the pass finder on made-up steps, and a whole recording that
counts a simulated walker and stops by itself. Neither says how well the rule works on a real floor."""

from __future__ import annotations

import json
import time

import numpy as np
import pytest

from rec_helpers import REPO, form, lab, wait_idle
from rezonating_lab.recorder.protocol import load_named
from rezonating_lab.recorder.walks import LEAD_S, PROTOCOL, PassFinder, recorded_walks
from rezonating_lab.sim.node import SimConfig
from rezonating_lab.sim.people import WalkerAdcSignal
from rezonating_ml import io

FS = 1996.4
SCHEMA = REPO / "schemas" / "sidecar.schema.json"


def signal(seconds: float, steps: list[float], amp_v: float = 0.02, noise_v: float = 5e-5, seed: int = 1) -> np.ndarray:
    """Two channels of noise with a 30 Hz decaying burst at every time in ``steps``."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * FS)) / FS
    x = noise_v * rng.standard_normal((len(t), 2)) + 0.004  # and a DC offset, as the real channels have
    for s in steps:
        d = t - s
        on = d >= 0
        x[on] += (amp_v * np.exp(-d[on] / 0.05) * np.sin(2 * np.pi * 30 * d[on]))[:, None]
    return x


def walk(start: float, n: int = 6, every: float = 0.55) -> list[float]:
    return [start + k * every for k in range(n)]


def run(x: np.ndarray, arm_s: float = 3.0, chunk: int = 200, noise=()) -> tuple[PassFinder, list]:
    f = PassFinder(FS, noise)
    f.arm_at = int(arm_s * FS)
    out = []
    for a in range(0, len(x), chunk):
        out += f.feed(a, x[a : a + chunk])
    return f, out


def test_every_walk_is_one_pass_with_its_edges():
    starts = [4.0 + 6.0 * k for k in range(10)]
    _, got = run(signal(70, [s for a in starts for s in walk(a)]))
    assert len(got) == 10
    for p, a in zip(got, starts, strict=True):
        assert abs(p.first / FS - a) < 0.1
        assert a + 5 * 0.55 <= p.last / FS < a + 5 * 0.55 + 0.5


@pytest.mark.parametrize("amp_v", [0.001, 0.3])  # barefoot on a stiff floor, boots next to the case
def test_weak_and_strong_steps(amp_v):
    _, got = run(signal(30, walk(5) + walk(12) + walk(19), amp_v=amp_v))
    assert len(got) == 3


def test_slow_steps_stay_one_pass():
    _, got = run(signal(30, walk(5, n=5, every=1.5)))
    assert len(got) == 1


def test_one_geophone_counts_the_same_passes():
    x = signal(20, walk(5) + walk(12))
    assert len(run(x[:, :1])[1]) == len(run(x)[1]) == 2


def test_a_single_thump_is_not_a_pass():
    f, got = run(signal(20, [5.0, 9.0, 9.4]))
    assert got == [] and f.ignored == 2


def test_steps_during_the_countdown_do_not_count():
    _, got = run(signal(20, walk(0.5, n=4) + walk(7)))
    assert len(got) == 1 and got[0].first / FS > 6.9


def test_the_noise_level_follows_the_floor():
    x = signal(40, walk(8) + walk(16), noise_v=4e-4)
    f, got = run(x)
    assert len(got) == 2 and f.threshold_v > 2e-3


def test_a_hole_in_the_data_does_not_end_or_make_a_pass():
    x = signal(20, walk(5))
    f = PassFinder(FS)
    f.arm_at = 0
    a, b = int(6.0 * FS), int(6.3 * FS)
    out = f.feed(0, x[:a])
    f.gap()
    out += f.feed(b, x[b:])
    assert len(out) == 1


# ------------------------------------------------------------------------------------- the whole recording

BODY = {
    "site": "Kaszti's Home",
    "room": "ground floor tiles",
    "floor": "ground floor",
    "surface": "tiles",
    "persons": ["P1"],
    "footwear": "socks",
    "shoes": False,
    "pace": "normal",
    "sensors": [
        {"stream": "adc_raw", "ch": 0, "position_m": [0.0615, 0]},
        {"stream": "adc_raw", "ch": 1, "position_m": [-0.0615, 0]},
    ],
}


def sim_walker() -> SimConfig:
    """P1 walks ten passes, the first one 4.5 s after every START, in real time (the labels use the wall clock)."""
    plan = load_named(REPO, PROTOCOL).expand(["P1"])
    return SimConfig(speed=1.0, adc_signal=WalkerAdcSignal.factory(["P1"], plan, seed=3, start_s=4.5))


def wait_view(client, pred, timeout_s: float) -> dict:
    end = time.time() + timeout_s
    while time.time() < end:
        v = client.get("/api/walks").json()
        if pred(v):
            return v
        time.sleep(0.05)
    raise AssertionError(client.get("/api/walks").json())


def test_a_recording_counts_its_passes_and_stops_by_itself(tmp_path):
    cfg_sim = sim_walker()
    truth = cfg_sim.adc_signal.schedule.passes()
    with lab(tmp_path, cfg_sim) as (client, sim, cfg):
        assert client.get("/api/walks").json()["state"] == "off"
        assert client.post("/api/walks/undo").status_code == 409
        r = client.post("/api/walks/stop")
        assert r.status_code == 409 and client.get("/api/walks").json()["state"] == "off"
        v = client.post("/api/walks/start", json={**BODY, "target": 3})
        assert v.status_code == 200, v.text
        v = v.json()
        assert v["state"] == "countdown" and v["done"] == 0 and v["target"] == 3
        assert client.post("/api/walks/start", json=BODY).status_code == 409
        v = wait_view(client, lambda x: x["state"] == "countdown" and x["go_in_s"] is not None, 3)
        assert 0 < v["go_in_s"] <= LEAD_S
        wait_view(client, lambda x: x["done"] == 1, 20)
        v = client.post("/api/walks/undo").json()  # thrown away; the next one falls into the new countdown
        assert (v["done"], v["state"]) == (0, "countdown")
        v = wait_view(client, lambda x: x["state"] == "done", 60)
        assert v["done"] == 3 and v["clipped"] == 0
        res = wait_idle(client)["last"]
        assert res["ok"], res["problems"]
        assert res["ended_by"] == "all_passes" and res["session"].endswith("_kaszti-s-home_ground-floor-tiles_01")

        doc = json.loads((cfg.data_root / res["session"] / f"{res['session']}.adc.json").read_text(encoding="utf-8"))
        assert io.validate_sidecar(doc, SCHEMA) == []
        assert io.parse_rzlab_notes(doc["notes"])["footwear"] == "socks"
        assert len(doc["labels"]) == 3
        tags = {(x["label"], x["person"], x["pace"], x["shoes"], x["src"]) for x in doc["labels"]}
        assert tags == {("walk", "P1", "normal", False, "auto")}
        which = [
            next(i for i, t in enumerate(truth) if t.t0_s < (x["t0"] + x["t1"]) / 2 < t.t1_s) for x in doc["labels"]
        ]
        # the second walk began during the new countdown: its rest counts only when it is long enough for a pass
        assert which in ([1, 2, 3], [2, 3, 4])
        for x, i in list(zip(doc["labels"], which, strict=True))[1:]:
            assert abs(x["t0"] - truth[i].t0_s) < 0.7 and abs(x["t1"] - truth[i].t1_s) < 0.9, (x, truth[i])
        rec = client.get("/api/walks/recorded").json()["recorded"]
        assert rec == recorded_walks(cfg.data_root)
        assert [(x["floor"], x["surface"], x["footwear"], x["pace"], x["passes"]) for x in rec] == [
            ("ground floor", "tiles", "socks", "normal", 3)
        ]


def test_a_stop_by_hand_leaves_the_steps_to_the_laptop_out(tmp_path):
    with lab(tmp_path, sim_walker()) as (client, sim, cfg):
        bad = client.post("/api/walks/start", json={**BODY, "persons": ["somebody"]})
        assert bad.status_code == 422 and "somebody" not in bad.text
        assert client.post("/api/walks/start", json=BODY).status_code == 200
        wait_view(client, lambda x: x["in_pass"], 20)
        time.sleep(2.0)
        r = client.post("/api/walks/stop")
        assert r.status_code == 200, r.text
        assert r.json()["n_labels"] == 0 and r.json()["ended_by"] == "stop"
        assert client.get("/api/walks").json()["state"] == "done"


def test_a_recording_stopped_on_the_record_page_ends_here_too(tmp_path):
    with lab(tmp_path, SimConfig(speed=10.0)) as (client, sim, cfg):
        assert client.post("/api/record/start", json=form()).status_code == 200
        r = client.post("/api/walks/start", json=BODY)
        assert r.status_code == 409 and r.json()["error"]["code"] == "recording_active"
        assert client.post("/api/record/stop").status_code == 200
        assert client.post("/api/walks/start", json=BODY).status_code == 200
        assert client.post("/api/record/stop").status_code == 200
        wait_view(client, lambda x: x["state"] == "done", 5)
