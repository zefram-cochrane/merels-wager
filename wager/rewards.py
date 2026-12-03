"""Reward models from the Great Game of Business, compared for alignment and throughput.

All other conditions are switched on. Hats are fixed bundles of behaviour, so a
reward model can only matter through which hat agents choose to copy. Each model
is therefore scored on a league of orgs that start with mixed shares of black
hats and may switch strategy for three years (60 turns).
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .experiments import plant, premium
from .world import ALL_ON, Conditions, RewardModel, World, simulate

STACK = RewardModel("Stack schedule 1-2-3-4, one number", bonus_share=0.3)

MODELS = {
    "Tragedy: bonus on local numbers": None,
    "Remedy: 20% on own numbers, paid each turn": RewardModel("remedy", local_weight=0.2),
    "Team stakes: 20% on stream numbers, paid each turn": RewardModel("team", team_weight=0.2),
    "One throughput number, paid each turn": RewardModel(),
    "One throughput number, Stack schedule 1-2-3-4": STACK,
    "Stack schedule, half the bonus as team mini-games": replace(STACK, minigame_share=0.5),
    "Stack schedule, 20% of pay on stream numbers": replace(STACK, team_weight=0.2),
    "Stack schedule, 20% of pay on own numbers": replace(STACK, local_weight=0.2),
}

SCHEDULES = {
    "Stack 1-2-3-4 (baseline)": STACK,
    "Flat 1-1-1-1": replace(STACK, schedule=(1, 1, 1, 1)),
    "Steeper 1-2-4-8": replace(STACK, schedule=(1, 2, 4, 8)),
    "Year end only 0-0-0-1": replace(STACK, schedule=(0, 0, 0, 1)),
    "No rollover of unearned bonus": replace(STACK, rollover=False),
    "Tighter: plan 6% a turn, nothing below 95%": replace(STACK, plan_growth=0.06, threshold=0.95),
    "Looser: plan 2% a turn, nothing below 50%": replace(STACK, plan_growth=0.02, threshold=0.5),
    "Bigger bonus: 60% of pay": replace(STACK, bonus_share=0.6),
}


def mixed_league(R: int, N: int, seed: int) -> np.ndarray:
    """Orgs whose share of black hats runs from none to all."""
    rng = np.random.default_rng(seed)
    return rng.random((R, N)) < rng.random((R, 1))


def score(world: World, rm: RewardModel | None, R: int = 1000, seed: int = 21,
          turns: int = 60) -> dict:
    cond = ALL_ON if rm is not None else Conditions(shared_reward=False)
    w = replace(world, reward=rm)
    hats = mixed_league(R, w.n, seed)
    best = simulate(w, cond, np.zeros_like(hats), seed, turns=turns)["throughput"].sum(axis=1).mean()
    row = {}
    for scope in ("within", "across", "both"):
        run = simulate(replace(w, imitation_scope=scope), cond, hats, seed, drift=True, turns=turns)
        row[scope] = {"final_pink": float(run["pink_share"][:, -1].mean()),
                      "throughput_vs_all_pink": float(run["throughput"].sum(axis=1).mean() / best),
                      "bonus_kept_back": float(run["retained"].sum() / run["total_output"].sum())}
    row["start_pink"] = float(1 - hats.mean())
    half = simulate(w, cond, plant(R, w.n, w.n // 2, seed), seed, drift=True, turns=turns)
    row["one_org_from_even_split"] = float(half["pink_share"][:, -1].mean())
    row["lone_defector_premium"] = premium(w, cond, R // 2, seed)["reward_premium"]
    return row


def compare(world: World | None = None, **kw) -> dict:
    world = world or World()
    return {"models": {name: score(world, rm, **kw) for name, rm in MODELS.items()},
            "schedules": {name: score(world, rm, **kw) for name, rm in SCHEDULES.items()}}
