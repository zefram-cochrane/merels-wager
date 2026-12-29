"""Stage H: orgs that compete. Rules and predictions are in PREDICTIONS.md, "Stage H".

    python -m wager.league_h
    python -m wager.league_h --followup     # controls added after seeing the results
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import replace
from multiprocessing import Pool

import numpy as np

from .experiments import plant
from .sensitivity import RANGES
from .world import ALL_ON, FREERIDER, OPEN, PATIENT, World, simulate

ORGS = 20
TURNS = 240
YEAR = 20
SHARES = (0.05, 0.10, 0.20, 0.30, 0.50)
ROUNDS = (5, 10, 20, 40)
HEADLINE = {"share": 0.10, "round": 20}
SEED = 20261230


class League:
    """Replaces the slowest orgs with copies of the fastest, and brings in newcomers."""

    def __init__(self, world, share, round_, by, carry, newcomers, black_kind, seed, orgs=ORGS):
        self.w, self.round, self.by, self.carry = world, round_, by, carry
        self.k = int(round(share * orgs))
        self.newcomers, self.black_kind, self.orgs = newcomers, black_kind, orgs
        self.rng = np.random.default_rng([seed, 99])
        self.newcomers_paid_in = False

    def score(self, thr):
        """One number per org over the round just played: what the league ranks on."""
        y = np.array(thr[-self.round:])                 # [round, R]
        if self.by == "random":
            return self.rng.random(y.shape[1])
        if self.by == "throughput":
            return y.mean(axis=0)
        t = np.arange(len(y)) - (len(y) - 1) / 2        # learning flow, as in experiments.py
        return (np.log(np.maximum(y, 1e-12)) * t[:, None]).sum(axis=0) / (t ** 2).sum()

    def __call__(self, t, s):
        if (t + 1) % self.round == 0:
            R = s["kind"].shape[0]
            if self.k:
                order = self.score(s["throughput"]).reshape(-1, self.orgs).argsort(axis=1)
                base = np.arange(R // self.orgs)[:, None] * self.orgs
                self.lost = (base + order[:, :self.k]).ravel()
                self.won = (base + order[:, ::-1][:, :self.k]).ravel()
                for name, a in s.items():
                    if name == "recent":
                        for h in a:
                            h[self.lost] = h[self.won]
                    elif name != "throughput":
                        a[self.lost] = a[self.won]
            if self.carry is not True:                  # everyone starts a fresh game
                if self.carry != "skill":               # unless its skill comes along
                    s["skill"][:] = 1.0
                    s["p_exp"][:] = self.w.p_experiment
                if self.carry != "record":              # or its record does
                    s["trust_pub"][:] = 1.0
                    s["trust_priv"][:] = 1.0
                    s["cashing"][:] = False
                    s["good_turns"][:] = 0
                s["debt"][:] = self.w.debt0
                s["last_output"][:] = 0.0
                s["recent"].clear()
        if self.newcomers:
            shape = s["kind"].shape
            new = self.rng.random(shape) < self.newcomers / YEAR
            black = self.rng.random(shape) < 0.5
            s["kind"][new] = np.where(black, self.black_kind, 0)[new]
            s["trust_pub"][new] = 1.0
            s["cashing"][new] = False
            s["good_turns"][new] = 0
            if "savings" in s:                          # stage I: newcomers bring nothing,
                org = s["savings"].mean(axis=1, keepdims=True) * np.ones(shape)
                s["savings"][new] = org[new] if self.newcomers_paid_in else 0.0     # or a buy-in
            r, i = np.nonzero(new)
            s["trust_priv"][r, :, i] = 1.0
            s["trust_priv"][r, i, :] = 1.0


def play(share=0.10, round_=20, by="learning flow", carry=True, newcomers=0.10, black=6,
         black_kind=OPEN, cond=ALL_ON, world=None, leagues=200, turns=TURNS, seed=SEED):
    world = world or World()
    R = leagues * ORGS
    kinds = plant(R, world.n, black, seed) * black_kind
    league = League(world, share, round_, by, carry, newcomers, black_kind, seed)
    out = simulate(world, cond, kinds, seed, drift=True, turns=turns, on_turn=league)
    return out["pink_share"].reshape(leagues, ORGS, turns).mean(axis=1)      # [league, turn]


def measure(kw, play=play):
    t0 = time.time()
    share = play(**kw)
    final = share[:, -YEAR:].mean(axis=1)
    rng = np.random.default_rng(0)
    boots = final[rng.integers(0, len(final), (2000, len(final)))].mean(axis=1)
    path = share.mean(axis=0)
    hit = np.nonzero(path >= 0.8)[0]
    return {"honest": float(final.mean()), "ci": [float(x) for x in np.percentile(boots, [2.5, 97.5])],
            "leagues_80": float((final >= 0.8).mean()), "leagues_under_20": float((final <= 0.2).mean()),
            "turn_80": int(hit[0]) + 1 if len(hit) else None,
            "lowest": float(path.min()), "path": [round(float(x), 4) for x in path[::5]],
            "seconds": round(time.time() - t0, 1)}


def named(job):
    name, kw = job
    return name, measure(kw)


def grid_jobs():
    jobs = {}
    for by in ("learning flow", "throughput", "random"):
        for f in SHARES:
            for r in ROUNDS:
                jobs[f"market | {by} | {f:.2f} | {r}"] = dict(share=f, round_=r, by=by)
    for f in SHARES:
        for r in ROUNDS:
            jobs[f"run again | learning flow | {f:.2f} | {r}"] = dict(share=f, round_=r, carry=False)
    jobs["market | none"] = dict(share=0.0)
    for r in ROUNDS:
        jobs[f"run again | none | {r}"] = dict(share=0.0, round_=r, carry=False)
    for black in (4, 2, 1):
        jobs[f"start {12 - black}/12 | headline"] = dict(black=black)
        jobs[f"start {12 - black}/12 | none"] = dict(black=black, share=0.0)
    for f in SHARES:                                    # prediction 8
        for r in ROUNDS:
            jobs[f"testing off | learning flow | {f:.2f} | {r}"] = dict(
                share=f, round_=r, cond=replace(ALL_ON, testing=False))
    return jobs


def holds(m):
    return m["ci"][0] >= 0.5


def weakest(grid):
    """The setting that holds with the fewest orgs replaced a turn; the longer round if tied."""
    ok = [(f / r, -r, f, r) for f in SHARES for r in ROUNDS
          if holds(grid[f"market | learning flow | {f:.2f} | {r}"])]
    return min(ok)[2:] if ok else None


def follow_jobs(cell):
    jobs = {}
    cells = {"headline": (HEADLINE["share"], HEADLINE["round"])}
    if cell and cell != cells["headline"]:
        cells["weakest"] = cell
    for where, (f, r) in cells.items():
        k = dict(share=f, round_=r)
        for c in ("testing", "shared_reward", "long_term", "spread"):
            jobs[f"{where} | {c} off"] = {**k, "cond": replace(ALL_ON, **{c: False})}
        for label, kind in (("patient", PATIENT), ("free-rider", FREERIDER)):
            jobs[f"{where} | {label}"] = {**k, "black_kind": kind}
        for n in (0.0, 0.3):
            jobs[f"{where} | newcomers {n:.0%}"] = {**k, "newcomers": n}
    return jobs


def sweep_jobs(cell, draws=100):
    rng = np.random.default_rng(12)                     # stage 0's own 100 draws
    params = [{k: float(rng.uniform(lo, hi)) for k, (lo, hi) in RANGES.items()} for _ in range(draws)]
    cells = {"headline": (HEADLINE["share"], HEADLINE["round"])}
    if cell and cell != cells["headline"]:
        cells["weakest"] = cell
    return params, {f"{where} | {i}": dict(share=f, round_=r, world=replace(World(), **p), leagues=50)
                    for where, (f, r) in cells.items() for i, p in enumerate(params)}


def followup():
    """Added after seeing the stage H results, so exploratory: controls and causes."""
    cells = {"headline": dict(share=0.10, round_=20), "weakest": dict(share=0.20, round_=5),
             "no competition": dict(share=0.0, round_=20)}
    debt_counts = replace(World(), treaty_counts=True)
    jobs = {}
    for where, k in cells.items():
        for start, black in (("6/12", 6), ("8/12", 4)):
            for carry in (False, "skill", "record"):
                jobs[f"run again, carries {carry or 'nothing'} | {where} | start {start}"] = {**k, "carry": carry, "black": black}
            jobs[f"open | {where} | start {start}"] = {**k, "black": black}
            jobs[f"patient | {where} | start {start}"] = {**k, "black": black, "black_kind": PATIENT}
            jobs[f"free-rider | {where} | start {start}"] = {**k, "black": black, "black_kind": FREERIDER}
            jobs[f"free-rider, audited debt share | {where} | start {start}"] = {
                **k, "black": black, "black_kind": FREERIDER, "world": debt_counts}
            jobs[f"open, audited debt share | {where} | start {start}"] = {**k, "black": black, "world": debt_counts}
    with Pool() as pool:
        res = dict(pool.imap_unordered(named, jobs.items(), chunksize=1))
    res = {k: res[k] for k in jobs}
    for name, m in res.items():
        print(f"{name:66s} {m['honest']:.3f} [{m['ci'][0]:.3f}, {m['ci'][1]:.3f}] 80% at {m['turn_80']} "
              f"leagues over 80%: {m['leagues_80']:.2f}")
    json.dump(res, open("results/stage_h_followup.json", "w"), indent=1)


def main():
    with Pool() as pool:
        def run(jobs):
            res = {}
            for name, m in pool.imap_unordered(named, jobs.items(), chunksize=1):
                res[name] = m
                print(f"{name:52s} {m['honest']:.3f} [{m['ci'][0]:.3f}, {m['ci'][1]:.3f}] "
                      f"80% at {m['turn_80']}  ({m['seconds']}s)", flush=True)
            return {k: res[k] for k in jobs}

        grid = run(grid_jobs())
        cell = weakest(grid)
        print("weakest setting that holds (share, round):", cell, flush=True)
        follow = run(follow_jobs(cell))
        params, jobs = sweep_jobs(cell)
        sweep = run(jobs)

    head = grid[f"market | learning flow | {HEADLINE['share']:.2f} | {HEADLINE['round']}"]
    lost = {w: float(np.mean([m["honest"] < 0.5 for k, m in sweep.items() if k.startswith(w)]))
            for w in ("headline", "weakest") if any(k.startswith(w) for k in sweep)}
    lf = lambda f, r, by: grid[f"market | {by} | {f:.2f} | {r}"]
    good = [(f, r) for f in SHARES for r in ROUNDS if holds(lf(f, r, "learning flow"))]
    verdict = {
        "1_draws_below_half_at_headline": lost["headline"],
        "1_strong_wager_loses": lost["headline"] > 0.5,
        "2_headline_honest": head["honest"], "2_headline_turn_80": head["turn_80"],
        "2_rapidly_outcompetes_loses": head["turn_80"] is None or head["turn_80"] > 120,
        "3_settings_that_hold": good,
        "3_random_within_10_points_everywhere": bool(good) and all(
            lf(f, r, "learning flow")["honest"] - lf(f, r, "random")["honest"] < 0.10 for f, r in good),
        "3_competition_loses": not good or all(
            lf(f, r, "learning flow")["honest"] - lf(f, r, "random")["honest"] < 0.10 for f, r in good),
        "4_weakest_setting": cell,
        "4_condition_matters": {c: not holds(follow[f"{'weakest' if cell != (0.10, 20) else 'headline'} | {c} off"])
                                for c in ("testing", "shared_reward", "long_term", "spread")} if cell else None,
        "draws_below_half_at_weakest": lost.get("weakest"),
    }
    json.dump({"grid": grid, "follow": follow, "sweep_params": params, "sweep": sweep, "verdict": verdict},
              open("results/stage_h.json", "w"), indent=1)
    json.dump(verdict, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    followup() if "--followup" in sys.argv else main()
