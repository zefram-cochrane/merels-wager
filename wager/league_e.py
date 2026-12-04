"""Stage E leagues: black hats, rewards and firm failure with the corrected rules.

    python -m wager.league_e            # writes results/stage_e.json

See PREDICTIONS.md, "Stage E". Engine: `wager.realism`.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, replace
from multiprocessing import Pool

import numpy as np

from .bottleneck import Bottleneck
from .realism import FREERIDER, LIAR, NATIVE, PINK, Talk, arms, meeting_hours, run, summary

KINDS = {PINK: "pink", LIAR: "liar", FREERIDER: "free-rider"}
NATIVE_REWARD = {"Camelot 2.0": "xscale", "Command hierarchy": "own objectives", "SAFe": "company bonus",
                 "Open Space": "own objectives", "Haudenosaunee council": "common harvest"}
WORLDS = {"calm": 0.01, "moderate": 0.05, "turbulent": 0.15}


@dataclass(frozen=True)
class League:
    """All guesses; all swept."""
    seasons: int = 10
    black0: float = 1 / 3
    private_gain: float = 0.10  # a free-rider's leisure, or a liar's take at half its pay on local numbers
    bonus: float = 0.10         # XSCALE innovation bonus share
    local: float = 0.5          # share of pay on own objectives
    company: float = 0.2        # SAFe company-wide bonus share
    safe_local: float = 0.1     # SAFe share of pay on team objectives
    copy_rate: float = 0.3
    across: float = 0.5
    noise: float = 0.05
    fail_share: float = 0.10    # worst share of orgs that fail each season
    fail_cost: float = 0.30     # share of the season's pay lost when an org fails


def local_stake(reward: str, lg: League) -> float:
    return {"own objectives": lg.local, "company bonus": lg.safe_local}.get(reward, 0.0)


def pay(reward: str, res: dict, w: Bottleneck, lg: League) -> np.ndarray:
    """Base pay per slot for the season, before private gains. Units: wages."""
    R, N = res["credit"].shape
    Tn = res["throughput"].mean(axis=1)
    Tn = Tn / Tn.mean()                                       # the org's one number, against the league
    rel = (res["stream_value"] / res["stream_value"].mean(axis=1, keepdims=True))[:, np.arange(N) // w.team]
    if reward == "xscale":
        c = res["credit"]; tot = c.sum(axis=1, keepdims=True)
        split = np.where(tot > 0, N * c / np.maximum(tot, 1e-12), 1.0)
        return 0.75 * Tn[:, None] * ((1 - lg.bonus) + lg.bonus * split)
    if reward == "common harvest":
        return np.repeat(0.75 * Tn[:, None], N, axis=1)
    if reward == "flat wage":
        return np.full((R, N), 0.75)
    if reward == "own objectives":
        return 0.75 * ((1 - lg.local) + lg.local * rel)
    if reward == "company bonus":
        return 0.75 * ((1 - lg.company - lg.safe_local) + lg.safe_local * rel + lg.company * Tn[:, None])
    raise ValueError(reward)


def league(world, arm_name, reward, R, seed, lg=League(), tk=Talk(), commit=0.5):
    rng = np.random.default_rng(seed + 101)
    A = arms(world, commit)
    N = world.n
    kind = np.where(rng.random((R, N)) < lg.black0, rng.integers(1, 3, (R, N)), PINK)
    out = {"pink": [], "learning_flow": [], "throughput": [], "kinds": [], "removed": [], "removed_honest": []}
    for s in range(lg.seasons):
        mixv = np.array([(kind == k).mean() for k in (PINK, LIAR, FREERIDER)])
        res = run(world, A[arm_name], R, seed + s, tk, kind, True, np.tile(mixv, (R, 1)))
        sm = summary(res, tk)
        out["pink"].append(float((kind == PINK).mean()))
        out["kinds"].append({nm: float((kind == k).mean()) for k, nm in KINDS.items()})
        out["learning_flow"].append(sm["learning_flow"]); out["throughput"].append(sm["throughput"])
        out["removed"].append(sm["removed_per_org"]); out["removed_honest"].append(sm["removed_honest_per_org"])
        base = pay(reward, res, world, lg)
        k0 = res["kind_start"]; served = res["served"]
        gain = lg.private_gain * 0.75 * (
            (k0 == FREERIDER) * served
            + (k0 == LIAR) * (local_stake(reward, lg) / 0.5) * res["stood"])
        payoff = base * served + gain                              # what whoever started the season earned
        newcomer = base * (1 - served)                             # what a replacement earned
        Tn = res["throughput"].mean(axis=1)
        failed = Tn <= np.quantile(Tn, lg.fail_share) if lg.fail_share > 0 else np.zeros(R, dtype=bool)
        payoff = np.where(failed[:, None], payoff * (1 - lg.fail_cost), payoff)
        newcomer = np.where(failed[:, None], newcomer * (1 - lg.fail_cost), newcomer)
        if s == 0:
            pm = np.where(k0 == PINK, payoff, np.nan)
            b = np.nanmean(pm, axis=1, keepdims=True)
            out["premium"] = {nm: float(np.nanmean(np.where(k0 == k, payoff / b - 1, np.nan)))
                              for k, nm in KINDS.items() if k != PINK}
            out["removed_share"] = {nm: float(res["removed"][k0 == k].mean()) for k, nm in KINDS.items()}
        # ---- copying: compare yourself with one person's season, copy their kind if they did better ----
        kind_now = res["kind_end"]
        mine = np.where(res["removed"], newcomer, payoff)
        looks = rng.random((R, N)) < lg.copy_rate
        far = rng.random((R, N)) < lg.across
        org = np.where(far, rng.integers(0, R, (R, N)), np.arange(R)[:, None])
        who = rng.integers(0, N, (R, N))
        better = payoff[org, who] + rng.normal(0, lg.noise * 0.75, (R, N)) > mine
        kind = np.where(looks & better, k0[org, who], kind_now)
        # ---- failed orgs are restaffed from the league's mix ----
        mixv = np.array([(kind == k).mean() for k in (PINK, LIAR, FREERIDER)])
        fresh = (rng.random((R, N))[..., None] > np.cumsum(mixv)[None, None, :]).sum(axis=2)
        kind = np.where(failed[:, None], np.minimum(fresh, 2), kind)
    out["pink_end"] = float((kind == PINK).mean())
    out["learning_flow_end"] = float(np.mean(out["learning_flow"][-3:]))
    out["throughput_end"] = float(np.mean(out["throughput"][-3:]))
    return out


def setups():
    s = [("Camelot 2.0", "xscale"), ("Camelot 2.0", "flat wage")]
    for a, r in list(NATIVE_REWARD.items())[1:]:
        s += [(a, r), (a, "xscale")]
    s += [("Haudenosaunee council, annual", "common harvest")]
    return s


def _one(args):
    world, a, r, R, seed, lg, tk, commit = args
    return league(world, a, r, R, seed, lg, tk, commit)


def honest(R=200, seed=11):
    """Honest agents: native hours and equal hours, three worlds."""
    out = {}
    for wn, rate in WORLDS.items():
        w = replace(Bottleneck(), shock_rate=rate)
        A = arms(w)
        for eh in (None, 1.0):
            tk = Talk(equal_hours=eh)
            for n in A:
                if eh and not A[n].meetings:
                    continue
                r = summary(run(w, A[n], R, seed, tk, testing=False), tk)
                r.pop("learning_flow_runs")
                r["meeting_hours"] = meeting_hours(w, A[n])
                out[f"{wn} | {'equal hours' if eh else 'native hours'} | {n}"] = {k: float(v) for k, v in r.items()}
    return out


def _honest_draw(args):
    d, tp, wp = args
    w = replace(Bottleneck(), shock_rate=0.05, **wp)
    A = arms(w)
    out = {}
    for eh in (None, 1.0):
        tk = Talk(**{**tp, "equal_hours": eh})
        for n in NATIVE:
            out[f"{'equal' if eh else 'native'} | {n}"] = summary(run(w, A[n], 80, 60 + d, tk, testing=False), tk)["learning_flow"]
    return out


def honest_sweep(draws=24):
    rng = np.random.default_rng(52)
    args = []
    for d in range(draws):
        lp, tp, wp, commit = draw_params(rng)
        args.append((d, tp, wp))
    with Pool(4) as pool:
        D = pool.map(_honest_draw, args)
    lead = lambda d, h: d[f"{h} | Camelot 2.0"] / max(d[f"{h} | {n}"] for n in NATIVE[1:]) - 1
    return {"draws": D,
            "4_draws_camelot_lead_under_10pct_at_equal_hours": float(np.mean([lead(d, "equal") < 0.10 for d in D])),
            "camelot_lead_native_hours_median": float(np.median([lead(d, "native") for d in D])),
            "camelot_lead_equal_hours_median": float(np.median([lead(d, "equal") for d in D]))}


def draw_params(rng):
    lp = dict(private_gain=rng.uniform(0.02, 0.25), bonus=rng.uniform(0.02, 0.2), local=rng.uniform(0.2, 0.8),
              company=rng.uniform(0.1, 0.3), safe_local=rng.uniform(0.0, 0.2),
              copy_rate=rng.uniform(0.1, 0.5), across=rng.choice([0.0, rng.uniform(0.0, 0.8)]),
              noise=rng.uniform(0.02, 0.15), black0=rng.uniform(0.15, 0.5),
              fail_share=rng.choice([0.0, rng.uniform(0.0, 0.2)]), fail_cost=rng.uniform(0.1, 0.5))
    tp = dict(rate=rng.uniform(2, 8), book_hours=rng.uniform(0.1, 0.5), p_teach=rng.uniform(0.25, 1.0),
              coord_life=int(rng.integers(1, 5)), trust_cycles=rng.uniform(1.5, 6.0), hours_scale=rng.uniform(0.5, 1.5),
              p_recombine=rng.uniform(0.0, 0.05), audit_rate=rng.uniform(0.03, 0.25), tolerance=rng.uniform(0.3, 0.45),
              lapse=rng.uniform(0.05, 0.2), lie=rng.uniform(0.05, 0.4), fire_strikes=int(rng.integers(1, 4)))
    wp = dict(read_noise=rng.uniform(0.05, 0.2), wear=rng.uniform(0.05, 0.12), practice_sd=rng.uniform(0.015, 0.05),
              clash_loss=rng.uniform(0.3, 0.7), coupling=rng.uniform(0.0, 0.5))
    return lp, tp, wp, rng.uniform(0.25, 0.75)


def main(R=150, draws=24, Rs=80):
    jobs, keys = [], []
    for wn, rate in WORLDS.items():
        for a, r in setups():
            jobs.append((replace(Bottleneck(), shock_rate=rate), a, r, R, 31, League(), Talk(), 0.5))
            keys.append(f"{wn} | {a} | {r}")
    rng = np.random.default_rng(52)
    params = []
    for d in range(draws):
        lp, tp, wp, commit = draw_params(rng)
        params.append({**lp, **tp, **wp, "commit": commit})
        for a, r in setups():
            jobs.append((replace(Bottleneck(), shock_rate=0.05, **wp), a, r, Rs, 40 + d, League(**lp), Talk(**tp), commit))
            keys.append(f"draw {d} | {a} | {r}")
    # honest sweep for criterion 4: equal hours, same draws
    with Pool(4) as pool:
        results = pool.map(_one, jobs, chunksize=1)
    res = dict(zip(keys, results))
    cam = "Camelot 2.0 | xscale"
    D = [{f"{a} | {r}": res[f"draw {d} | {a} | {r}"] for a, r in setups()} for d in range(draws)]
    natives = [f"{a} | {r}" for a, r in list(NATIVE_REWARD.items())[1:]]
    given = [f"{a} | xscale" for a in list(NATIVE_REWARD)[1:]]
    lf = lambda d, k: d[k]["learning_flow_end"]
    near = lambda d, k: lf(d, k) >= 0.9 * lf(d, cam)
    pts = lambda d, k: d[k]["pink_end"] >= d[cam]["pink_end"] - 0.10
    score = {
        "1_draws_pink_share_fell_under_camelot_xscale": float(np.mean([d[cam]["pink_end"] < d[cam]["pink"][0] for d in D])),
        "2_draws_native_rival_within_10pct_learning_flow": float(np.mean([any(near(d, k) for k in natives) for d in D])),
        "2_by_rival": {k: float(np.mean([near(d, k) for d in D])) for k in natives},
        "3_draws_rival_with_xscale_within_10pct_and_10_points": float(np.mean([any(near(d, k) and pts(d, k) for k in given) for d in D])),
        "3_by_rival": {k: float(np.mean([near(d, k) and pts(d, k) for d in D])) for k in given},
        "throughput_draws_native_rival_within_10pct": float(np.mean(
            [any(d[k]["throughput_end"] >= 0.9 * d[cam]["throughput_end"] for k in natives) for d in D])),
        "range_over_draws": {k: {m: [float(np.percentile([d[k][m] for d in D], q)) for q in (5, 50, 95)]
                                 for m in ("learning_flow_end", "throughput_end", "pink_end")} for k in D[0]},
        "pink_fell_by_condition": {
            f"across={'0' if a0 else '>0'}, failure={'0' if f0 else '>0'}": {
                k: float(np.mean([D[i][k]["pink_end"] < D[i][k]["pink"][0] for i in range(draws)
                                  if (params[i]["across"] == 0) == a0 and (params[i]["fail_share"] == 0) == f0] or [np.nan]))
                for k in D[0]}
            for a0 in (True, False) for f0 in (True, False)},
    }
    json.dump({"default": {k: v for k, v in res.items() if not k.startswith("draw")}, "params": params,
               "draws": D, "score": score}, open("results/stage_e.json", "w"), indent=1, default=float)
    json.dump(score, sys.stdout, indent=1, default=float)


if __name__ == "__main__":
    if "--honest" in sys.argv:
        sw = honest_sweep()
        json.dump({"default": honest(), "sweep": sw}, open("results/stage_e_honest.json", "w"), indent=1)
        print({k: v for k, v in sw.items() if k != "draws"})
    else:
        main()
