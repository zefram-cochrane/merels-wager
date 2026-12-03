"""Smarter black hats against the Wager, with all conditions switched on."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .experiments import _rel_gap, learning_rate, plant
from .rewards import mixed_league
from .world import ALL_ON, KINDS, RewardModel, World, simulate

REWARDS = {"20% on own numbers": RewardModel("remedy", local_weight=0.2),
           "one throughput number": RewardModel()}


def score(world: World, kind: int, R: int = 1000, seed: int = 31, turns: int = 60) -> dict:
    N = world.n
    pink = np.zeros((R, N), dtype=int)
    base = simulate(world, ALL_ON, pink, seed)

    # A lone defector of this kind, at every seat in turn.
    prem, skill = [], []
    for j in range(N):
        hats = pink.copy(); hats[:, j] = kind
        run = simulate(world, ALL_ON, hats, seed)
        prem.append(run["cum_reward"][:, j] / base["cum_reward"][:, j] - 1)
        skill.append(run["final_skill"][:, j] / base["final_skill"][:, j] - 1)

    # A faction of four.
    four = plant(R, N, 4, seed + 1)
    run4 = simulate(world, ALL_ON, four * kind, seed)
    pay = run4["cum_reward"]
    excluded = ~np.isnan(run4["first_excluded"][four])

    # Strategy switching.
    def final_pink(hats, scope):
        r = simulate(replace(world, imitation_scope=scope), ALL_ON, hats, seed, drift=True, turns=turns)
        return float(r["pink_share"][:, -1].mean()), float(r["throughput"].sum(axis=1).mean())
    best = simulate(world, ALL_ON, pink, seed, turns=turns)["throughput"].sum(axis=1).mean()
    league = mixed_league(R, N, seed) * kind
    league_pink, league_thr = final_pink(league, "both")
    return {
        "lone_reward_premium": float(np.mean(prem)),
        "lone_skill_premium": float(np.mean(skill)),
        "learning_flow_gap_4": _rel_gap(learning_rate(base["throughput"]), learning_rate(run4["throughput"])),
        "throughput_gap_4": _rel_gap(base["throughput"].sum(axis=1), run4["throughput"].sum(axis=1)),
        "pay_edge_over_pinks_4": float(pay[four].mean() / pay[~four].mean() - 1),
        "deceit_caught_4": float(run4["caught"].sum() / max(run4["shaded"].sum(), 1)),
        "share_ever_shut_out_4": float(excluded.mean()),
        "pink_from_one": final_pink(plant(R, N, 1, seed + 2) * kind, "within")[0],
        "pink_from_three": final_pink(plant(R, N, 3, seed + 3) * kind, "within")[0],
        "pink_from_half": final_pink(plant(R, N, N // 2, seed + 4) * kind, "within")[0],
        "league_start_pink": float((league == 0).mean()),
        "league_final_pink": league_pink,
        "league_throughput_vs_all_pink": league_thr / best,
    }


def compare(world: World | None = None, **kw) -> dict:
    world = world or World()
    res = {}
    for rname, rm in REWARDS.items():
        for treaty in (False, True):
            w = replace(world, reward=rm, treaty_counts=treaty)
            for kname, kind in KINDS.items():
                if treaty and kname != "freerider":
                    continue        # only the free-rider is affected by the treaty rule
                key = f"{kname} | {rname}" + (" | treaty breach costs trust" if treaty else "")
                res[key] = score(w, kind, **kw)
    return res
