"""Stage I check: do free-riders need both the audited debt share and the stake? Registered in PREDICTIONS.md.

    python -m wager.freeriders_i
"""
from __future__ import annotations

import json
import time
from dataclasses import replace
from multiprocessing import Pool

import numpy as np

from .league_h import measure
from .money_i import STAKE, play
from .sensitivity import RANGES
from .world import FREERIDER, World

SEED = 20270102
DRAWS = 100
ARMS = {"neither": (False, 0.0), "stake only": (False, STAKE), "audit only": (True, 0.0), "both": (True, STAKE)}


def job(item):
    name, kw = item
    return name, measure(kw, play)["honest"]


def jobs(draws=DRAWS):
    rng = np.random.default_rng(SEED)
    worlds = [{k: float(rng.uniform(lo, hi)) for k, (lo, hi) in RANGES.items()} for _ in range(draws)]
    base = dict(money="fixed supply", share=0.10, round_=20, black=6, black_kind=FREERIDER)
    out = {}
    for arm, (audit, stake) in ARMS.items():
        out[f"{arm} | standard"] = dict(base, stake=stake, world=replace(World(), treaty_counts=audit), leagues=200, seed=SEED)
        for i, w in enumerate(worlds):
            out[f"{arm} | {i}"] = dict(base, stake=stake, world=replace(World(), treaty_counts=audit, **w), leagues=50, seed=SEED + 1 + i)
    return out


def summary(res, draws=DRAWS):
    a = {arm: np.array([res[f"{arm} | {i}"] for i in range(draws)]) for arm in ARMS}
    return {arm: {"standard": res[f"{arm} | standard"], "draws mean": float(v.mean()), "draws range": [float(v.min()), float(v.max())],
                  "displaced (80% honest or more)": float((v >= 0.8).mean()), "competitive (under 50% honest)": float((v < 0.5).mean())}
            for arm, v in a.items()}


if __name__ == "__main__":
    t = time.time()
    with Pool() as pool:
        res = dict(pool.imap_unordered(job, jobs().items(), chunksize=1))
    out = {"seed": SEED, "seconds": time.time() - t, "summary": summary(res), "results": res}
    json.dump(out, open("results/stage_i_freeriders.json", "w"), indent=1)
    print(json.dumps(out["summary"], indent=1))
