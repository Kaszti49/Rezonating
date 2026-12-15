"""Throwaway: what makes the person model better, more walks or more variety? And is one geophone enough? (EXP-009)

Data: the 16 counting recordings of 2026-12-14 (P1, P2; one day, walkers in blocks). Shared code only:
rezonating_ml.footprint (D-031 steps, D-033 fingerprint + LDA). One geophone = that channel given twice, so step
finding, anchor and fingerprint all see only that channel.
Scores: per walk, no unknown reject (forced choice, chance 50 %). Seed 0.
  A. leave-one-round-out with both geophones, left only, right only
  B. learning curve: n training walks per walker, drawn at random from the other rounds (boots), test = held-out boots round
  C. equal number of training walks, different mix; test rounds never in training
  D. socks: without / with half of the socks passes in training, test = the other half (same recording: optimistic)
Usage: python more_data.py [data_root]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from common import COUNTING, DEFAULT_ROOT, load  # noqa: E402

from rezonating_ml import footprint as fp  # noqa: E402
from rezonating_ml.walk import vote_walk  # noqa: E402

SEED, DRAWS = 0, 20
COND = {"R1": "normal", "R2": "slow", "R3": "fast", "R4": "normal", "R5": "socks", "R6": "normal", "R7": "slow", "R8": "fast"}
ROUNDS = list(COND)
BOOTS = [r for r in ROUNDS if r != "R5"]


def walks_of(root: Path, ch: tuple[int, int]) -> list[dict]:
    out = []
    for sfx, (person, rnd) in COUNTING.items():
        r = load(sfx, root)
        x = r.filt[:, list(ch)]
        e = fp.envelope(x)
        thr = max(fp.THR_MIN_V, fp.K_NOISE * fp.noise_floor(e))
        ratio = 1000.0 / 2000.0
        for k, lb in enumerate(lb for lb in r.labels if lb["label"] == "walk"):
            on = [fp.anchor(e, p) for p in fp.find_steps(e, thr, int(lb["i0"] * ratio), int(lb["i1"] * ratio))]
            w = [fp.fingerprint(s) for o in on if (s := fp.step_window(x, o)) is not None]
            out.append({"person": person, "rnd": rnd, "k": k, "X": np.array(w).reshape(-1, fp.N_BANDS)})
    return out


def fit(train: list[dict]) -> fp.FootprintModel:
    X = np.concatenate([w["X"] for w in train])
    y = np.concatenate([[w["person"]] * len(w["X"]) for w in train])
    mean, scale, coef, icpt, classes = fp._lda(X, y)
    return fp.FootprintModel(classes, mean, scale, coef, icpt, 0.0)


def right(m: fp.FootprintModel, w: dict) -> bool:
    """A walk with no step found counts as wrong."""
    return len(w["X"]) > 0 and vote_walk(m.proba(w["X"]), list(m.classes), 0.0)[0] == w["person"]


def score(m: fp.FootprintModel, test: list[dict]) -> float:
    return float(np.mean([right(m, w) for w in test]))


def loro(walks: list[dict]) -> None:
    rows = []
    for r in ROUNDS:
        m = fit([w for w in walks if w["rnd"] != r and len(w["X"])])
        rows += [(COND[r], w["person"], right(m, w)) for w in walks if w["rnd"] == r]
    ok = np.array([x[2] for x in rows])
    by = "  ".join(f"{c} {np.mean([x[2] for x in rows if x[0] == c]):.0%}" for c in ("normal", "slow", "fast", "socks"))
    steps = sum(len(w["X"]) for w in walks)
    print(f"   {ok.mean():.0%} of {len(ok)} walks   {by}   ({steps} steps, {sum(len(w['X']) == 0 for w in walks)} walks without a step)")


def draw(walks, rng, n, rounds):
    tr = []
    for p in ("P1", "P2"):
        pool = [w for w in walks if w["person"] == p and w["rnd"] in rounds and len(w["X"])]
        if len(pool) < n:
            return None
        tr += [pool[i] for i in rng.choice(len(pool), n, replace=False)]
    return tr


def curve(walks: list[dict]) -> None:
    rng = np.random.default_rng(SEED)
    for n in (3, 5, 10, 15, 20, 30, 40):
        acc = []
        for r in BOOTS:
            test = [w for w in walks if w["rnd"] == r]
            for _ in range(DRAWS):
                tr = draw(walks, rng, n, [q for q in BOOTS if q != r])
                if tr is not None:
                    acc.append(score(fit(tr), test))
        if acc:
            print(f"   {n:2d} walks each: {np.mean(acc):.0%}  (10th-90th percentile of draws {np.percentile(acc, 10):.0%}-{np.percentile(acc, 90):.0%})")


def mix(walks: list[dict], n: int) -> None:
    rng = np.random.default_rng(SEED)
    for name, pool_of in (
        ("normal pace only", lambda r: [q for q in BOOTS if COND[q] == "normal" and q != r]),
        ("all three paces ", lambda r: [q for q in BOOTS if q != r]),
    ):
        res: dict[str, list[float]] = {}
        for r in ROUNDS:
            test = [w for w in walks if w["rnd"] == r]
            for _ in range(DRAWS):
                tr = draw(walks, rng, n, pool_of(r))
                if tr is not None:
                    res.setdefault(COND[r], []).append(score(fit(tr), test))
        print(f"   {name}, {n} walks each:  " + "  ".join(f"{c} {np.mean(v):.0%}" for c, v in res.items()))


def socks(walks: list[dict]) -> None:
    rng = np.random.default_rng(SEED)
    out = {"without": [], "with": []}
    boots = [w for w in walks if w["rnd"] != "R5" and len(w["X"])]
    for _ in range(DRAWS):
        a, b = [], []
        for p in ("P1", "P2"):
            s = [w for w in walks if w["rnd"] == "R5" and w["person"] == p]
            idx = rng.permutation(len(s))
            a += [s[i] for i in idx[:5] if len(s[i]["X"])]
            b += [s[i] for i in idx[5:]]
        m0, m1 = fit(boots), fit(boots + a)
        out["without"].append(np.mean([right(m0, w) for w in b]))
        out["with"].append(np.mean([right(m1, w) for w in b]))
    print(f"   boots only {np.mean(out['without']):.0%}, boots + 5 socks walks each {np.mean(out['with']):.0%}")


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
    for name, ch in (("both geophones", (0, 1)), ("ch0 only", (0, 0)), ("ch1 only", (1, 1))):
        w = walks_of(root, ch)
        print(f"== {name}\nA. leave-one-round-out")
        loro(w)
        print("B. learning curve (boots)")
        curve(w)
        print("C. same number of walks, different mix")
        mix(w, 15)
        print("D. socks (half of the socks passes, same recording)")
        socks(w)


if __name__ == "__main__":
    main()
