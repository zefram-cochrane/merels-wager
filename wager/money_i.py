"""Stage I: deflationary money. Rules and predictions are in PREDICTIONS.md, "Stage I".

    python -m wager.money_i
    python -m wager.money_i --followup      # smaller stakes and combinations, after seeing the results
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from multiprocessing import Pool

import numpy as np

from .experiments import plant
from .league_h import ORGS, SEED, TURNS, League, measure as measure_share
from .sensitivity import RANGES
from .world import ALL_ON, FREERIDER, OPEN, PATIENT, World, simulate

CURRENCIES = ("fixed supply", "stable prices", "inflating")
INFLATION = 0.05        # a turn
STAKE = 0.10            # share of savings lost on a turn with a failed check
CELLS = {"no competition": (0.0, 20), "headline": (0.10, 20), "strong": (0.20, 5)}


class Purse:
    """Every agent's savings, in coins, within leagues of `orgs` orgs."""

    def __init__(self, currency, stake=0.0, spend=0.0, orgs=ORGS):
        self.currency, self.stake, self.spend, self.orgs = currency, stake, spend, orgs
        self.savings, self.t = None, 0

    def price(self, total):
        """The price level in each org's league this turn."""
        if self.currency == "fixed supply":             # the same coins chase more output
            return np.repeat(1.0 / total.reshape(-1, self.orgs).sum(axis=1), self.orgs)
        if self.currency == "inflating":
            return np.full(len(total), (1 + INFLATION) ** self.t)
        return np.ones(len(total))

    def __call__(self, reward, caught, total):
        self.paid = reward * self.price(total)[:, None]
        if self.savings is None:
            self.savings = np.zeros_like(reward)
        s = (1 - self.spend) * self.savings + self.paid
        if self.stake:
            lost = np.where(caught, self.stake * s, 0.0)
            s = s - lost + lost.mean(axis=1, keepdims=True)
        self.savings = s
        self.t += 1
        return s


def play(money=None, stake=0.0, spend=0.0, paid_in=False, share=0.10, round_=20, black=6,
         black_kind=OPEN, world=None, cond=ALL_ON, leagues=200, turns=TURNS, seed=SEED):
    world = world or World()
    kinds = plant(leagues * ORGS, world.n, black, seed) * black_kind
    league = League(world, share, round_, "learning flow", True, 0.10, black_kind, seed)
    league.newcomers_paid_in = paid_in
    purse = Purse(money, stake, spend) if money else None
    out = simulate(world, cond, kinds, seed, drift=True, turns=turns, on_turn=league, purse=purse)
    return out["pink_share"].reshape(leagues, ORGS, turns).mean(axis=1)


def named(job):
    name, kw = job
    return name, measure_share(kw, play)


def main_jobs():
    jobs = {}
    monies = [("baseline", {})] + [(f"{m}{', stake' if s else ''}", dict(money=m, stake=s))
                                   for m in CURRENCIES for s in (0.0, STAKE)]
    for kind, k in (("open", OPEN), ("free-rider", FREERIDER)):
        for start, black in (("6/12", 6), ("8/12", 4)):
            for cell, (f, r) in CELLS.items():
                for label, m in monies:
                    jobs[f"{kind} | {start} | {cell} | {label}"] = {
                        **m, "share": f, "round_": r, "black": black, "black_kind": k}
    for s in (0.0, STAKE):
        tag = "fixed supply" + (", stake" if s else "")
        jobs[f"check | spends 10% | {tag}"] = dict(money="fixed supply", stake=s, spend=0.10)
        jobs[f"check | newcomers pay in | {tag}"] = dict(money="fixed supply", stake=s, paid_in=True)
    return jobs


def sweep_jobs(draws=100):
    rng = np.random.default_rng(12)                     # stage 0's own 100 draws
    params = [{k: float(rng.uniform(lo, hi)) for k, (lo, hi) in RANGES.items()} for _ in range(draws)]
    monies = {"baseline": {}, "fixed supply": dict(money="fixed supply"),
              "stable prices": dict(money="stable prices"),
              "fixed supply, stake": dict(money="fixed supply", stake=STAKE),
              "stable prices, stake": dict(money="stable prices", stake=STAKE)}
    return {f"{label} | {i}": dict(m, world=replace(World(), **p), leagues=50)
            for label, m in monies.items() for i, p in enumerate(params)}


def followup():
    """Added after seeing the stage I results, so exploratory."""
    audited = replace(World(), treaty_counts=True)      # not paying the debt share fails a check
    jobs = {}
    for cell in ("no competition", "headline"):
        f, r = CELLS[cell]
        k = dict(share=f, round_=r)
        for m in CURRENCIES:
            for s in (0.0025, 0.005, 0.01, 0.02, 0.05):
                jobs[f"{cell} | open | {m} | stake {s:.2%}"] = dict(k, money=m, stake=s)
            jobs[f"{cell} | open, testing off | {m} | stake 10%"] = dict(
                k, money=m, stake=STAKE, cond=replace(ALL_ON, testing=False))
            for s in (0.0, 0.01, STAKE):
                jobs[f"{cell} | patient | {m} | stake {s:.0%}"] = dict(k, money=m, stake=s, black_kind=PATIENT)
                jobs[f"{cell} | free-rider, debt share audited | {m} | stake {s:.0%}"] = dict(
                    k, money=m, stake=s, black_kind=FREERIDER, world=audited)
        jobs[f"{cell} | patient | baseline"] = dict(k, black_kind=PATIENT)
        jobs[f"{cell} | free-rider, debt share audited | baseline"] = dict(k, black_kind=FREERIDER, world=audited)
    with Pool() as pool:
        res = dict(pool.imap_unordered(named, jobs.items(), chunksize=1))
    res = {k: res[k] for k in jobs}
    for name, m in res.items():
        print(f"{name:76s} {m['honest']:.3f} [{m['ci'][0]:.3f}, {m['ci'][1]:.3f}] 80% at {m['turn_80']}")
    json.dump(res, open("results/stage_i_followup.json", "w"), indent=1)


def main():
    with Pool() as pool:
        def run(jobs, show=True):
            res = {}
            for name, m in pool.imap_unordered(named, jobs.items(), chunksize=1):
                res[name] = m
            res = {k: res[k] for k in jobs}
            for name, m in res.items() if show else ():
                print(f"{name:58s} {m['honest']:.3f} [{m['ci'][0]:.3f}, {m['ci'][1]:.3f}] "
                      f"80% at {m['turn_80']}  over 80%: {m['leagues_80']:.2f}", flush=True)
            return res

        res = run(main_jobs())
        sweep = run(sweep_jobs(), show=False)

    h = {m: res[f"open | 6/12 | headline | {m}"]["honest"]
         for m in ["baseline"] + [c + s for c in CURRENCIES for s in ("", ", stake")]}
    d = {m: np.array([sweep[f"{m} | {i}"]["honest"] for i in range(100)])
         for m in ("baseline", "fixed supply", "stable prices", "fixed supply, stake", "stable prices, stake")}
    ahead = float(np.mean(d["fixed supply"] - d["stable prices"] >= 0.10))
    ahead_stake = float(np.mean(d["fixed supply, stake"] - d["stable prices, stake"] >= 0.10))
    verdict = {
        "headline_from_half": h,
        "1_draws_fixed_ahead_of_stable_by_10": ahead,
        "1_deflation_by_itself_loses": h["fixed supply"] - h["stable prices"] < 0.10
        or h["fixed supply"] - h["baseline"] < 0.10 or ahead < 0.5,
        "2_no_test": h["stable prices, stake"] >= 0.8,
        "2_deflation_and_stake_loses": h["fixed supply, stake"] - h["stable prices, stake"] < 0.10,
        "2_draws_fixed_ahead_of_stable_by_10": ahead_stake,
        "3_stake_loses": h["fixed supply, stake"] - h["fixed supply"] < 0.10,
        "draws_below_half": {m: float(np.mean(x < 0.5)) for m, x in d.items()},
        "draws_median": {m: float(np.median(x)) for m, x in d.items()},
    }
    json.dump({"results": res, "sweep": sweep, "verdict": verdict},
              open("results/stage_i.json", "w"), indent=1)
    json.dump(verdict, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    followup() if "--followup" in sys.argv else main()
