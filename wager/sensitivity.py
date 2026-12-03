"""How far the all-conditions-on results depend on the guessed parameters."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .experiments import drift, gap, premium
from .world import ALL_ON, World

ONE_AT_A_TIME = {
    "local_weight_remedy": [0.05, 0.1, 0.4],
    "turns": [10, 40],
    "bond": [0.1, 0.25],
    "imitation_window": [20],
    "imitation_rule": ["fermi"],
    "verify_cost": [0.01, 0.06],
    "pink_paydown": [0.2, 0.4],
    "p_experiment": [0.1, 0.4],
    "effect_sd": [0.025, 0.1],
    "shade": [0.1, 0.5],
    "trust_threshold": [0.3, 0.7],
    "trust_rate": [0.15, 0.6],
    "debt_drag": [5.0, 20.0],
}

RANGES = {   # joint sweep: uniform draws
    "local_weight_remedy": (0.05, 0.4), "verify_cost": (0.01, 0.06),
    "pink_paydown": (0.2, 0.4), "p_experiment": (0.1, 0.4), "effect_sd": (0.025, 0.1),
    "shade": (0.1, 0.5), "trust_threshold": (0.3, 0.7), "trust_rate": (0.15, 0.6),
    "debt_drag": (5.0, 20.0), "paydown_rate": (0.5, 1.2), "debt_per_output": (0.05, 0.2),
}


def summarise(world: World, R: int, seed: int) -> dict:
    g = gap(world, ALL_ON, R, seed)
    p = premium(world, ALL_ON, R, seed)
    d = drift(world, ALL_ON, R, seed)
    return {"learning_flow_gap": g["black_4"]["learning_flow_gap"],
            "reward_premium": p["reward_premium"],
            "pink_share_from_half": d["from_half"]["final_pink"],
            "invasion_threshold": d["invasion_threshold"]}


def one_at_a_time(R: int = 300, seed: int = 11) -> dict:
    base = World()
    rows = {"baseline": summarise(base, R, seed)}
    for name, values in ONE_AT_A_TIME.items():
        for v in values:
            rows[f"{name}={v}"] = summarise(replace(base, **{name: v}), R, seed)
    return rows


def joint(draws: int = 100, R: int = 200, seed: int = 12) -> dict:
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(draws):
        params = {k: float(rng.uniform(lo, hi)) for k, (lo, hi) in RANGES.items()}
        rows.append({"params": params, **summarise(replace(World(), **params), R, seed)})
    arr = lambda k: np.array([r[k] for r in rows])
    return {"draws": draws,
            "share_gap_at_least_10pct": float((arr("learning_flow_gap") >= 0.10).mean()),
            "share_premium_negative": float((arr("reward_premium") < 0).mean()),
            "share_pink_holds_from_half": float((arr("pink_share_from_half") >= 0.5).mean()),
            "share_threshold_at_least_1_in_12": float((arr("invasion_threshold") >= 1 / 12).mean()),
            "median_invasion_threshold": float(np.median(arr("invasion_threshold"))),
            "rows": rows}
