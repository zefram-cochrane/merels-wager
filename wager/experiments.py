"""The Wager measures, and the pre-registered verdict, for the rule-based tier."""
from __future__ import annotations

from itertools import product

import numpy as np

from .world import ALL_ON, Conditions, World, simulate

MIN_DIFFERENCE = 0.10   # Pete's smallest meaningful difference


def learning_flow(throughput: np.ndarray) -> np.ndarray:
    """Second derivative of throughput, smoothed over 3 cycles, averaged over the run."""
    kernel = np.ones(3) / 3
    smooth = np.apply_along_axis(lambda x: np.convolve(x, kernel, mode="valid"), 1, throughput)
    return np.diff(smooth, n=2, axis=1).mean(axis=1)


def learning_rate(throughput: np.ndarray) -> np.ndarray:
    """Fitted learning flow: the compounding rate of throughput over the run.

    The design says a raw second difference is too noisy and that learning flow
    should be taken as the rate parameter of a fitted curve. With no shocks in
    this world the curve is exponential growth, theta = A * exp(g * t), whose
    second derivative is g^2 * theta. g is the slope of log throughput on time.
    """
    T = throughput.shape[1]
    t = np.arange(T) - (T - 1) / 2
    y = np.log(np.maximum(throughput, 1e-12))
    return (y * t).sum(axis=1) / (t ** 2).sum()


def plant(R: int, N: int, k: int, seed: int) -> np.ndarray:
    """Black hats at k random seats in each run."""
    rng = np.random.default_rng(seed)
    order = rng.random((R, N)).argsort(axis=1)
    return order < k


def boot_ci(stat, arrays, seed=0, n=1000):
    """95% bootstrap interval for stat(*arrays), resampling runs (paired)."""
    rng = np.random.default_rng(seed)
    R = len(arrays[0])
    vals = np.empty(n)
    for b in range(n):
        idx = rng.integers(0, R, R)
        vals[b] = stat(*[a[idx] for a in arrays])
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def _rel_gap(a, b):
    return float((a.mean() - b.mean()) / abs(a.mean()))


def gap(world: World, cond: Conditions, R: int, seed: int) -> dict:
    """Learning-flow gap: an all-pink org against the same org with black hats planted."""
    N = world.n
    base = simulate(world, cond, plant(R, N, 0, seed), seed)
    lf0 = learning_rate(base["throughput"])
    raw0 = learning_flow(base["throughput"])
    cum0 = base["throughput"].sum(axis=1)
    res = {"all_pink": {"learning_flow": float(lf0.mean()),
                        "raw_second_difference": float(raw0.mean()),
                        "cumulative_throughput": float(cum0.mean()),
                        "final_skill": float(base["mean_skill"][:, -1].mean()),
                        "final_debt": float(base["debt"][:, -1].mean()),
                        "verify_effort_share": float(base["verify_effort"].mean() / (N * world.turns))}}
    for k in (1, 4):
        run = simulate(world, cond, plant(R, N, k, seed + 1), seed)
        lf = learning_rate(run["throughput"])
        cum = run["throughput"].sum(axis=1)
        res[f"black_{k}"] = {
            "black_share": k / N,
            "learning_flow": float(lf.mean()),
            "raw_second_difference": float(learning_flow(run["throughput"]).mean()),
            "learning_flow_gap": _rel_gap(lf0, lf),
            "learning_flow_gap_ci": boot_ci(_rel_gap, [lf0, lf]),
            "throughput_gap": _rel_gap(cum0, cum),
            "skill_gap": _rel_gap(base["mean_skill"][:, -1], run["mean_skill"][:, -1]),
            "final_debt": float(run["debt"][:, -1].mean()),
            "deceit_caught": float(run["caught"].sum() / max(run["shaded"].sum(), 1)),
            "turns_to_exclusion": _turns_to_exclusion(run, plant(R, N, k, seed + 1)),
        }
    return res


def _turns_to_exclusion(run, black):
    first = run["first_excluded"][black]
    done = ~np.isnan(first)
    return {"share_excluded": float(done.mean()),
            "mean_turns": float(first[done].mean()) if done.any() else None}


def premium(world: World, cond: Conditions, R: int, seed: int) -> dict:
    """Defection premium: what one agent gains by turning black hat while the rest stay pink."""
    N = world.n
    pink = np.zeros((R, N), dtype=bool)
    base = simulate(world, cond, pink, seed)
    rel_reward, rel_skill = [], []
    for j in range(N):
        hats = pink.copy()
        hats[:, j] = True
        run = simulate(world, cond, hats, seed)
        rel_reward.append(run["cum_reward"][:, j] / base["cum_reward"][:, j] - 1)
        rel_skill.append(run["final_skill"][:, j] / base["final_skill"][:, j] - 1)
    rel_reward, rel_skill = np.array(rel_reward), np.array(rel_skill)   # [N, R]
    per_run = rel_reward.mean(axis=0)
    res = {"reward_premium": float(per_run.mean()),
           "reward_premium_ci": boot_ci(lambda a: a.mean(), [per_run]),
           "skill_premium": float(rel_skill.mean())}
    if not cond.spread:
        res["controller_reward_premium"] = float(rel_reward[0].mean())
        res["other_reward_premium"] = float(rel_reward[1:].mean())
    return res


def drift(world: World, cond: Conditions, R: int, seed: int, turns: int = 60) -> dict:
    """Share of pink hats over time when agents may copy whichever strategy pays better."""
    N = world.n
    res = {"by_start": {}}
    for k in range(1, N):
        run = simulate(world, cond, plant(R, N, k, seed + k), seed, drift=True, turns=turns)
        final = run["pink_share"][:, -1]
        res["by_start"][k] = {"start_pink": 1 - k / N, "final_pink": float(final.mean()),
                              "all_pink": float((final == 1).mean()),
                              "all_black": float((final == 0).mean())}
        if k == N // 2:
            res["from_half"] = {"final_pink": float(final.mean()),
                                "final_pink_ci": boot_ci(lambda a: a.mean(), [final]),
                                "all_pink": float((final == 1).mean()),
                                "all_black": float((final == 0).mean())}
    # Invasion threshold: the largest black share the org shrinks back from.
    threshold = 0.0
    for k in range(1, N):
        row = res["by_start"][k]
        if row["final_pink"] >= row["start_pink"]:
            threshold = k / N
        else:
            break
    res["invasion_threshold"] = threshold
    return res


def run_condition(world: World, cond: Conditions, R: int, seed: int) -> dict:
    g = gap(world, cond, R, seed)
    p = premium(world, cond, R, seed)
    d = drift(world, cond, max(R // 2, 50), seed)
    return {"conditions": vars(cond).copy(), "label": cond.label(),
            "gap": g, "premium": p, "drift": d, "checks": checks(g, p, d)}


def checks(g: dict, p: dict, d: dict) -> dict:
    """The three results the Wager needs, each as pass or fail."""
    return {
        "pink_orgs_out_learn": g["black_4"]["learning_flow_gap_ci"][0] >= MIN_DIFFERENCE,
        "defection_does_not_pay": p["reward_premium_ci"][1] < 0,
        "pink_share_holds": d["from_half"]["final_pink_ci"][0] >= 0.5,
    }


def all_conditions():
    for flags in product([True, False], repeat=4):
        yield Conditions(*flags)


def verdict(results: dict) -> dict:
    """Apply the evidence criteria fixed in section 7 of the design."""
    key = lambda c: c.label()
    on = results[key(ALL_ON)]["checks"]
    holds_all_on = all(on.values())
    reversals = {}
    for name in ("testing", "shared_reward", "long_term"):
        off = Conditions(**{**vars(ALL_ON), name: False})
        c = results[key(off)]["checks"]
        reversals[name] = [k for k in c if on[k] and not c[k]]
    each_condition_matters = all(len(v) > 0 for v in reversals.values())
    black_ever_wins = any(not all(r["checks"].values()) for r in results.values())
    return {
        "all_on_checks": on,
        "wager_holds_with_all_on": holds_all_on,
        "reversed_when_switched_off": reversals,
        "each_condition_matters": each_condition_matters,
        "black_hats_win_somewhere": black_ever_wins,
        "evidence_for_wager": holds_all_on and each_condition_matters,
        "evidence_against_wager": not on["defection_does_not_pay"],
    }
