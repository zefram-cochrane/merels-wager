"""Black hats and reward models in the moving-bottleneck world (stage B).

A league of orgs, all with the same architecture and reward. Each season is one
run of the world. After it, some agents compare themselves with one other person
and copy that person's kind if it was better off. See PREDICTIONS.md, stage B.

    python -m wager.blackhats        # writes results/blackhats.json
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, replace
from multiprocessing import Pool

import numpy as np

from .architectures import CARTEL, FREERIDER, LIAR, PINK, VETO, Engine, arms, run_arm, summary
from .bottleneck import Bottleneck

KINDS = {PINK: "pink", LIAR: "liar", FREERIDER: "free-rider", CARTEL: "cartel"}
NATIVE_REWARD = {"Camelot 2.0": "xscale", "Command hierarchy": "own objectives", "SAFe as published": "flat wage",
                 "Open Space": "flat wage", "Haudenosaunee council": "common harvest"}
WORLDS = {"calm": 0.01, "moderate": 0.05, "turbulent": 0.15}


@dataclass(frozen=True)
class League:
    """All guesses; all swept."""
    seasons: int = 10
    black0: float = 1 / 3
    private_gain: float = 0.10     # what a liar or free-rider takes for itself, as a share of a wage
    bonus: float = 0.10            # share of the XSCALE pool paid as innovation bonus
    local: float = 0.5             # share of pay on the team's own objectives
    copy_rate: float = 0.3         # share of agents who compare themselves each season
    across: float = 0.5            # how often the comparison is with someone in another org
    noise: float = 0.05            # error in judging who is better off, as a share of a wage


def pay(reward: str, res: dict, w: Bottleneck, full: float, lg: League) -> np.ndarray:
    """Pay per agent for one season, in wages. One wage = what full knowledge would earn each."""
    R, N = res["credit"].shape
    T = res["throughput"].mean(axis=1) / full                    # the org's one number
    if reward == "xscale":
        c = res["credit"] * (1 - res["shut_share"]); tot = c.sum(axis=1, keepdims=True)
        split = np.where(tot > 0, N * c / np.maximum(tot, 1e-12), 1.0)
        return T[:, None] * ((1 - lg.bonus) + lg.bonus * split)
    if reward == "common harvest":
        return np.repeat(T[:, None], N, axis=1)
    if reward == "flat wage":
        return np.full((R, N), 0.75)
    if reward == "own objectives":
        v = res["stream_value"]; rel = (v / v.mean(axis=1, keepdims=True))[:, np.arange(N) // w.team]
        return 0.75 * ((1 - lg.local) + lg.local * rel)
    raise ValueError(reward)


def league(world: Bottleneck, arm_name: str, reward: str, R: int, seed: int, lg: League = League(),
           eng: Engine = Engine(), commit: float = 0.5, testing: bool = False) -> dict:
    rng = np.random.default_rng(seed + 101)
    A = arms(world, commit)
    N = world.n
    full = summary(run_arm(world, A["Full knowledge"], R, seed, eng), eng)["throughput"]
    kind = np.where(rng.random((R, N)) < lg.black0, rng.integers(1, 4, (R, N)), PINK)
    out = {"pink": [], "throughput": [], "kinds": [], "premium": None}
    for s in range(lg.seasons):
        res = run_arm(world, A[arm_name], R, seed + s, eng, kind, testing)
        out["pink"].append(float((kind == PINK).mean()))
        out["kinds"].append({name: float((kind == k).mean()) for k, name in KINDS.items()})
        out["throughput"].append(float(res["throughput"][:, eng.warmup:].mean() / full))
        payoff = pay(reward, res, world, full, lg) + lg.private_gain * 0.75 * ((kind == LIAR) | (kind == FREERIDER)) * (1 - res["shut_share"])
        if s == 0:                                               # how each kind did against pinks in its own org
            pink_mean = np.where(kind == PINK, payoff, np.nan)
            base = np.nanmean(pink_mean, axis=1, keepdims=True)
            out["shut_out"] = {name: float(res["shut_share"][kind == k].mean()) for k, name in KINDS.items()}
            out["premium"] = {name: float(np.nanmean(np.where(kind == k, payoff / base - 1, np.nan)))
                              for k, name in KINDS.items() if k != PINK}
        # ---- copying ----
        looks = rng.random((R, N)) < lg.copy_rate
        far = rng.random((R, N)) < lg.across
        org = np.where(far, rng.integers(0, R, (R, N)), np.arange(R)[:, None])
        who = rng.integers(0, N, (R, N))
        better = payoff[org, who] + rng.normal(0, lg.noise * 0.75, (R, N)) > payoff
        kind = np.where(looks & better, kind[org, who], kind)
    out["pink_end"] = float((kind == PINK).mean())
    out["throughput_end"] = float(np.mean(out["throughput"][-3:]))
    return out


def setups():
    s = [("Camelot 2.0", "xscale"), ("Camelot 2.0", "flat wage")]
    for a, r in list(NATIVE_REWARD.items())[1:]:
        s += [(a, r), (a, "xscale")]
    return s


def _one(args):
    world, a, r, R, seed, lg, eng, commit, testing = args
    return league(world, a, r, R, seed, lg, eng, commit, testing)


def veto_test(R=300, seed=21):
    """One hostage-taker in every org, against the same orgs with none."""
    out = {}
    rng = np.random.default_rng(seed)
    for wn, rate in WORLDS.items():
        for c in (0.25, 0.5):
            w = replace(Bottleneck(), shock_rate=rate, coupling=c)
            kind = np.zeros((R, w.n), dtype=int)
            kind[np.arange(R), rng.integers(0, w.n, R)] = VETO
            for a in ("Camelot 2.0", "Haudenosaunee council"):
                clean = summary(run_arm(w, arms(w)[a], R, seed))["throughput"]
                held = summary(run_arm(w, arms(w)[a], R, seed, kind=kind))["throughput"]
                out[f"{wn} | {int(c * 100)}% coupling | {a}"] = held / clean - 1
    return out


def main(R=150, draws=24, Rs=80, testing=False, wayback=False):
    base = dict(forgive=10.0, second_opinion=True) if wayback else {}
    jobs, keys = [], []
    for wn, rate in WORLDS.items():
        for a, r in setups():
            jobs.append((replace(Bottleneck(), shock_rate=rate), a, r, R, 31, League(), Engine(**base), 0.5, testing))
            keys.append(f"{wn} | {a} | {r}")
    rng = np.random.default_rng(32)
    params = []
    for d in range(draws):
        lp = dict(private_gain=rng.uniform(0.02, 0.25), bonus=rng.uniform(0.02, 0.2), local=rng.uniform(0.2, 0.8),
                  copy_rate=rng.uniform(0.1, 0.5), across=rng.uniform(0.2, 0.8), noise=rng.uniform(0.02, 0.15),
                  black0=rng.uniform(0.15, 0.5))
        ep = dict(rate=rng.uniform(2, 8), book_hours=rng.uniform(0.1, 0.5), p_teach=rng.uniform(0.25, 1.0),
                  coord_life=int(rng.integers(1, 5)), trust_cycles=rng.uniform(1.5, 6.0), hours_scale=rng.uniform(0.5, 1.5))
        ap = dict(audit_rate=rng.uniform(0.03, 0.25), tolerance=rng.uniform(0.3, 0.45), strikes=int(rng.integers(1, 4)))
        if testing:
            ep.update(ap)
        if wayback:
            ep.update(second_opinion=True, forgive=rng.uniform(5, 20))
        wp = dict(read_noise=rng.uniform(0.05, 0.2), wear=rng.uniform(0.05, 0.12), practice_sd=rng.uniform(0.015, 0.05),
                  clash_loss=rng.uniform(0.3, 0.7), coupling=rng.uniform(0.0, 0.5))
        commit = rng.uniform(0.25, 0.75)
        params.append({**lp, **ep, **wp, "commit": commit})
        for a, r in setups():
            jobs.append((replace(Bottleneck(), shock_rate=0.05, **wp), a, r, Rs, 40 + d, League(**lp), Engine(**ep), commit, testing))
            keys.append(f"draw {d} | {a} | {r}")
    with Pool(4) as pool:
        results = pool.map(_one, jobs, chunksize=1)
    res = dict(zip(keys, results))
    cam = "Camelot 2.0 | xscale"
    D = [{f"{a} | {r}": res[f"draw {d} | {a} | {r}"] for a, r in setups()} for d in range(draws)]
    natives = [f"{a} | {r}" for a, r in list(NATIVE_REWARD.items())[1:]]
    given = [f"{a} | xscale" for a in list(NATIVE_REWARD)[1:]]
    pts = lambda d, k: abs(d[k]["pink_end"] - d[cam]["pink_end"]) <= 0.10 or d[k]["pink_end"] > d[cam]["pink_end"]
    score = {
        "C3_draws_rival_with_xscale_within_10pct_and_10_points": float(np.mean(
            [any(d[k]["throughput_end"] >= 0.9 * d[cam]["throughput_end"] and pts(d, k) for k in given) for d in D])),
        "C3_by_rival": {k: float(np.mean([d[k]["throughput_end"] >= 0.9 * d[cam]["throughput_end"] and pts(d, k) for d in D])) for k in given},
        "1_draws_pink_share_fell_under_camelot_xscale": float(np.mean([d[cam]["pink_end"] < d[cam]["pink"][0] for d in D])),
        "2_draws_native_rival_ahead_or_within_10pct": float(np.mean(
            [max(d[k]["throughput_end"] for k in natives) >= 0.9 * d[cam]["throughput_end"] for d in D])),
        "2_by_rival": {k: float(np.mean([d[k]["throughput_end"] >= 0.9 * d[cam]["throughput_end"] for d in D])) for k in natives},
        "3_draws_rival_with_xscale_within_10pct": float(np.mean(
            [max(d[k]["throughput_end"] for k in given) >= 0.9 * d[cam]["throughput_end"] for d in D])),
        "3_by_rival": {k: float(np.mean([d[k]["throughput_end"] >= 0.9 * d[cam]["throughput_end"] for d in D])) for k in given},
        "range_over_draws": {k: {"throughput_end": [float(np.percentile([d[k]["throughput_end"] for d in D], q)) for q in (5, 50, 95)],
                                 "pink_end": [float(np.percentile([d[k]["pink_end"] for d in D], q)) for q in (5, 50, 95)]}
                             for k in D[0]},
    }
    if not testing:
        score["4_veto"] = veto_test()
    json.dump({"default": {k: v for k, v in res.items() if not k.startswith("draw")}, "params": params,
               "draws": D, "score": score}, open("results/blackhats_wayback.json" if wayback else "results/blackhats_testing.json" if testing else "results/blackhats.json", "w"), indent=1)
    json.dump(score, sys.stdout, indent=1)


if __name__ == "__main__":
    main(testing="--testing" in sys.argv or "--wayback" in sys.argv, wayback="--wayback" in sys.argv)
