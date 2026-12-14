"""Throwaway: find every step inside the walk labels and save one window per step (both channels).

Detector (FootprintID-style, noise-floor based instead of the pack's STA/LTA, which misses most steps after a loud
one because its 2 s LTA stays high):
  d   = the pack-filtered signal high-passed at 30 Hz (impact transient; the ~10 Hz geophone ringing removed)
  env = sqrt(10 ms moving mean of d0^2 + d1^2)
  noise = median env over the recording's samples outside any label (MAD-robust), thr = K_NOISE * noise
  steps = peaks of env above thr, >= MIN_GAP_S apart, and above REL_TAIL of the previous step's peak when they
  fall within TAIL_S of it (the decay of a loud step is not a new step); onset = first env crossing of thr in
  the 120 ms before the peak.
Usage: python steps.py [data_root]  -> <root>/_analysis/steps.npz
"""

import sys
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).parent))
from common import DEFAULT_ROOT, FS, all_walk_sessions, load  # noqa: E402

HP_HZ = 30.0
K_NOISE = 12.0
MIN_GAP_S = 0.28
TAIL_S = 0.45
REL_TAIL = 0.12
PRE, POST = 100, 400  # samples at 1 kHz, the pack window (-100..+400 ms)
THR_MIN_V = 1.5e-3  # one fixed floor for everyone: per-recording noise differs by block (P1's was 2x), and a lower
# threshold for one person would give them more weak, far steps (a distance cue, not a person cue)
MARGIN = 1000  # pass segments saved with 1 s on each side for the noise tests


def envelope(filt: np.ndarray) -> np.ndarray:
    sos = signal.butter(4, HP_HZ, "highpass", fs=FS, output="sos")
    d = signal.sosfiltfilt(sos, filt.astype(np.float64), axis=0)
    e2 = (d**2).sum(1)
    w = int(0.010 * FS)
    return np.sqrt(np.convolve(e2, np.ones(w) / w, mode="same"))


def detect(env: np.ndarray, a: int, b: int, thr: float) -> list[tuple[int, int]]:
    seg = env[a:b]
    pk, _ = signal.find_peaks(seg, height=thr, distance=int(MIN_GAP_S * FS))
    out: list[tuple[int, int]] = []
    for p in pk:
        if out and (p + a - out[-1][1]) < TAIL_S * FS and seg[p] < REL_TAIL * env[out[-1][1]]:
            continue
        lo = max(0, p - int(0.120 * FS))
        above = np.flatnonzero(seg[lo : p + 1] < thr)
        onset = lo + (above[-1] + 1 if above.size else 0)
        out.append((onset + a, p + a))
    return out


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
    rows, wins, segs = [], [], []
    for sfx in all_walk_sessions():
        r = load(sfx, root)
        env = envelope(r.filt)
        outside = np.ones(len(env), bool)
        for lab in r.labels:
            outside[lab["i0"] // 2 : lab["i1"] // 2] = False
        # quietest stretch of the recording as the noise floor: 10th percentile of 1 s medians outside labels
        e = env[outside]
        meds = [np.median(e[i : i + 1000]) for i in range(0, len(e) - 1000, 500)]
        noise = float(np.percentile(meds, 10))
        thr = max(THR_MIN_V, K_NOISE * noise)
        walks = [lab for lab in r.labels if lab["label"] == "walk"]
        for k, lab in enumerate(walks):
            a, b = lab["i0"] // 2, lab["i1"] // 2
            st = detect(env, a, b, thr)
            a0, b0 = max(0, a - MARGIN), min(len(r.filt), b + MARGIN)
            segs.append(
                dict(
                    sfx=sfx,
                    person=r.person,
                    rnd=r.rnd,
                    pace=lab["pace"],
                    shoes=bool(lab["shoes"]),
                    k=k,
                    a=a - a0,
                    b=b - a0,
                    x=r.filt[a0:b0].astype(np.float32),
                    gain=r.gain,
                    suppressed=r.suppressed,
                )
            )
            for j, (on, pk) in enumerate(st):
                if on - PRE < 0 or on + POST > len(r.filt):
                    continue
                w = r.filt[on - PRE : on + POST].astype(np.float32)
                rows.append(
                    (
                        sfx, r.person, r.rnd, lab["pace"], bool(lab["shoes"]), k, j, len(st), on / FS,
                        float(env[pk]), float(np.abs(w).max()), bool(r.raw_clip[on - PRE : on + POST].any()),
                        r.gain, noise, bool(r.suppressed),
                    )
                )  # fmt: skip
                wins.append(w)
        n = sum(1 for x in rows if x[0] == sfx)
        print(f"_{sfx} {r.person} {r.rnd} x{r.gain}: noise env {1e3 * noise:.3f} mV, thr {1e3 * thr:.2f} mV, {n} steps")
    cols = "sfx person rnd pace shoes pass step n_in_pass t_s env_peak abs_peak clipped gain noise suppressed".split()
    tab = {c: np.array([x[i] for x in rows]) for i, c in enumerate(cols)}
    out = root / "_analysis" / "steps.npz"
    np.savez_compressed(out, windows=np.stack(wins), **tab)
    np.save(root / "_analysis" / "passes.npy", np.array(segs, dtype=object), allow_pickle=True)
    print(f"{len(segs)} passes saved")
    print(f"{len(rows)} steps -> {out}")


if __name__ == "__main__":
    main()
