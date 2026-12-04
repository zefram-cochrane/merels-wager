"""Run every architecture across the worlds, at equal meeting hours, and over a parameter sweep.

    python -m wager.compare_arms            # writes results/architectures.json
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace

import numpy as np

from .architectures import NATIVE, WITH_BOOK, Engine, arms, compare
from .bottleneck import Bottleneck

WORLDS = {"calm": 0.01, "moderate": 0.05, "turbulent": 0.15}
COUPLINGS = {"no coupling": ("clash", 0.0), "25% clashes": ("clash", 0.25), "50% clashes": ("clash", 0.5),
             "v0.1 spillover, 25%": ("spill", 0.25)}
RIVALS = NATIVE[1:]
RIVALS_BOOK = WITH_BOOK[1:]


def grid(R=400, seed=11):
    out = {}
    for wn, rate in WORLDS.items():
        for cn, (rule, c) in COUPLINGS.items():
            w = replace(Bottleneck(), shock_rate=rate, coupling=c, coupling_rule=rule)
            out[f"{wn} | {cn}"] = compare(w, R, seed)
    return out


def equal_hours(R=400, seed=12, hours=(0.4, 0.8, 1.2)):
    out = {}
    for h in hours:
        for wn, rate in WORLDS.items():
            w = replace(Bottleneck(), shock_rate=rate)
            out[f"{wn} | {h}h"] = compare(w, R, seed, Engine(equal_hours=h))
    return out


def sweep(draws=40, R=100, seed=13):
    rng = np.random.default_rng(seed)
    names = list(dict.fromkeys(["Full knowledge", "No communication", *NATIVE, *RIVALS_BOOK, "Camelot 2.0, no book"]))
    rows = []
    for d in range(draws):
        p = dict(rate=rng.uniform(2, 8), book_hours=rng.uniform(0.1, 0.5), p_teach=rng.uniform(0.25, 1.0),
                 coord_life=int(rng.integers(1, 5)), trust_cycles=rng.uniform(1.5, 6.0),
                 hours_scale=rng.uniform(0.5, 1.5))
        wp = dict(read_noise=rng.uniform(0.05, 0.2), wear=rng.uniform(0.05, 0.12),
                  practice_sd=rng.uniform(0.015, 0.05), clash_loss=rng.uniform(0.3, 0.7),
                  coupling=rng.uniform(0.0, 0.5))
        commit = rng.uniform(0.25, 0.75)
        row = {"params": {**p, **wp, "commit": commit}}
        for wn, rate in WORLDS.items():
            w = replace(Bottleneck(), shock_rate=rate, **wp)
            r = compare(w, R, seed + d, Engine(**p), names, commit)
            row[wn] = {n: r[n]["share"] for n in names}
        rows.append(row)
    return rows


def score(g, eq, sw):
    """The four pre-registered ways Camelot loses, and the predictions that can be scored."""
    cam = "Camelot 2.0"
    s = {}
    turb = [r["turbulent"] for r in sw]
    best = [max(r[n] for n in RIVALS) for r in turb]
    s["1_turbulent_draws_rival_ahead_or_within_10pct"] = float(np.mean([b >= 0.9 * r[cam] for b, r in zip(best, turb)]))
    s["1_turbulent_draws_rival_ahead"] = float(np.mean([b > r[cam] for b, r in zip(best, turb)]))
    s["1_turbulent_draws_camelot_ahead_by_10pct"] = float(np.mean([r[cam] >= 1.1 * b for b, r in zip(best, turb)]))
    s["2_book_rival_within_10pct_in_all_three_worlds_default"] = {
        n: bool(all(g[f"{wn} | 25% clashes"][n]["share"] >= 0.9 * g[f"{wn} | 25% clashes"][cam]["share"] for wn in WORLDS))
        for n in RIVALS_BOOK}
    s["2_draws_where_some_book_rival_within_10pct_in_all_three"] = float(np.mean(
        [any(all(r[wn][n] >= 0.9 * r[wn][cam] for wn in WORLDS) for n in RIVALS_BOOK) for r in sw]))
    lead = {wn: g[f"{wn} | 25% clashes"][cam]["share"] / max(g[f"{wn} | 25% clashes"][n]["share"] for n in RIVALS) - 1
            for wn in WORLDS}
    s["3_lead_over_best_native_rival_default"] = lead
    s["3_lead_median_over_draws"] = {wn: float(np.median([r[wn][cam] / max(r[wn][n] for n in RIVALS) - 1 for r in sw]))
                                     for wn in WORLDS}
    s["3_draws_where_lead_grows_calm_to_turbulent"] = float(np.mean(
        [r["turbulent"][cam] / max(r["turbulent"][n] for n in RIVALS) > r["calm"][cam] / max(r["calm"][n] for n in RIVALS)
         for r in sw]))
    s["4_lead_at_equal_hours"] = {k: v[cam]["share"] / max(v[n]["share"] for n in RIVALS) - 1 for k, v in eq.items()}
    s["best_native_arm_by_draw"] = {wn: {n: float(np.mean([max(NATIVE, key=lambda m: r[wn][m]) == n for r in sw]))
                                         for n in NATIVE} for wn in WORLDS}
    s["range_over_draws"] = {wn: {n: [float(np.percentile([r[wn][n] for r in sw], q)) for q in (5, 50, 95)]
                                  for n in sw[0][wn]} for wn in WORLDS}
    return s


def main():
    g = grid(); print("grid done", flush=True)
    eq = equal_hours(); print("equal hours done", flush=True)
    sw = sweep(); print("sweep done", flush=True)
    out = {"grid": g, "equal_hours": eq, "sweep": sw, "score": score(g, eq, sw)}
    json.dump(out, open("results/architectures.json", "w"), indent=1, default=float)
    json.dump(out["score"], sys.stdout, indent=1, default=float)


if __name__ == "__main__":
    main()
