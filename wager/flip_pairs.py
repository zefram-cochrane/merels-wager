"""Stage F: flip-pair tests in the stage E world.

    python -m wager.flip_pairs          # writes results/stage_f.json

See PREDICTIONS.md, "Stage F". Each run is played twice from the same seed. At one probe
cycle the runner-up constraint c1 of one stream is set just below the bottleneck c0 (flip:
the right move is to switch effort to c1) or just above it (hold: the right move is to stay).
A structure scores a strict flip when it gets both halves right. Decoys and two dumb
baselines check that a score is not a shortcut. Engine: `wager.realism`, unchanged except
for the probe hook.
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from multiprocessing import Pool

import numpy as np

from .bottleneck import Bottleneck
from .league_e import WORLDS, draw_params
from .realism import FREERIDER, LIAR, NATIVE, PINK, Talk, arms, run

WINDOWS = (1, 3)


def make_probe(R: int, seed: int, streams: int, lo: int = 20, hi: int = 50) -> dict:
    rng = np.random.default_rng(seed + 4049)
    return {"t": rng.integers(lo, hi + 1, R), "s": rng.integers(0, streams, R)}


def black_kinds(R: int, N: int, seed: int, black: float = 1 / 3) -> np.ndarray:
    """Stage E's default mix, fixed: a third black, half liars and half free-riders."""
    rng = np.random.default_rng(seed + 101)
    return np.where(rng.random((R, N)) < black, rng.integers(LIAR, FREERIDER + 1, (R, N)), PINK)


def _window_share(res: dict, probe: dict, k: int) -> np.ndarray:
    """Share of the probed stream's effort on each constraint over k cycles from the probe. [R, C]"""
    R = len(probe["t"])
    e = np.stack([res["effort"][r, probe["t"][r]:probe["t"][r] + k, probe["s"][r]].sum(axis=0) for r in range(R)])
    return e / np.maximum(e.sum(axis=1, keepdims=True), 1e-12)


def pair(world: Bottleneck, arm, R: int, seed: int, tk: Talk = Talk(), kind=None, testing: bool = False,
         eps: float = 0.15, decoy: bool = False, probe: dict | None = None) -> dict:
    """Run one flip pair per run. Returns per-run hits and holds for each window, and the baselines."""
    probe = probe or make_probe(R, seed, world.streams)
    halves = {}
    for name, sign in (("flip", 1), ("hold", -1)):
        p = {**probe, "sign": sign, "eps": eps, "decoy": decoy}
        halves[name] = run(world, arm, R, seed, tk, kind, testing, probe=p)
    f, h = halves["flip"], halves["hold"]
    assert (f["probed"] == h["probed"]).all() and np.allclose(f["cap_before"], h["cap_before"])
    c0, c1 = f["probed"][:, 0], f["probed"][:, 1]
    rows = np.arange(R)
    out = {"t": probe["t"]}
    for k in WINDOWS:
        sf, sh = _window_share(f, probe, k), _window_share(h, probe, k)
        hit = sf.argmax(axis=1) == c1
        hold = sh.argmax(axis=1) != c1
        out[f"k{k}"] = {"hit": hit, "hold": hold, "strict": hit & hold, "gap": sf[rows, c1] - sh[rows, c1]}
    # dumb baselines, read off the true capacities
    stay_hit, stay_hold = c0 == c1, c0 != c1                     # stay on the old bottleneck
    drop_f = (f["cap_before"] - f["cap_after"]).argmax(axis=1)   # chase whatever fell most
    drop_h = (h["cap_before"] - h["cap_after"]).argmax(axis=1)
    out["baseline"] = {"stay": stay_hit & stay_hold, "chase the drop": (drop_f == c1) & (drop_h != c1)}
    return out


def score(p: dict) -> dict:
    s = {f"k{k}": {m: float(np.mean(p[f"k{k}"][m])) for m in ("hit", "hold", "strict", "gap")} for k in WINDOWS}
    early = p["t"] < 35
    for k in WINDOWS:
        s[f"k{k}"]["strict_early"] = float(p[f"k{k}"]["strict"][early].mean())
        s[f"k{k}"]["strict_late"] = float(p[f"k{k}"]["strict"][~early].mean())
    s["baseline"] = {b: float(np.mean(v)) for b, v in p["baseline"].items()}
    return s


def _default(args):
    wn, rate, n, agents, decoy, eh, R = args
    w = replace(Bottleneck(), shock_rate=rate)
    A = arms(w)
    kind = black_kinds(R, w.n, 7) if agents == "black hats" else None
    tk = Talk(equal_hours=eh)
    return score(pair(w, A[n], R, 7, tk, kind, agents == "black hats", decoy=decoy))


def _draw(args):
    d, tp, wp, eps, R = args
    w = replace(Bottleneck(), shock_rate=0.05, **wp)
    A = arms(w)
    out = {}
    for agents in ("honest", "black hats"):
        kind = black_kinds(R, w.n, 60 + d) if agents == "black hats" else None
        for decoy in (False, True):
            for eh in ((None, 1.0) if agents == "honest" and not decoy else (None,)):
                tk = Talk(**{**tp, "equal_hours": eh})
                for n in NATIVE:
                    key = f"{agents} | {'decoy' if decoy else 'plain'} | {'equal' if eh else 'native'} | {n}"
                    out[key] = score(pair(w, A[n], R, 60 + d, tk, kind, agents == "black hats", eps, decoy))
    return out


def main(R=200, draws=24, Rs=80):
    jobs, keys = [], []
    names = list(arms(Bottleneck()))
    for wn, rate in WORLDS.items():
        for agents in ("honest", "black hats"):
            for decoy in (False, True):
                for n in names:
                    jobs.append((wn, rate, n, agents, decoy, None, R))
                    keys.append(f"{wn} | {agents} | {'decoy' if decoy else 'plain'} | native | {n}")
    for n in NATIVE:
        jobs.append(("moderate", 0.05, n, "honest", False, 1.0, R))
        keys.append(f"moderate | honest | plain | equal | {n}")
    rng = np.random.default_rng(52)
    djobs, params = [], []
    for d in range(draws):
        lp, tp, wp, commit = draw_params(rng)
        eps = float(rng.uniform(0.05, 0.30))
        params.append({**tp, **wp, "eps": eps})
        djobs.append((d, tp, wp, eps, Rs))
    with Pool(4) as pool:
        res = dict(zip(keys, pool.map(_default, jobs, chunksize=1)))
        D = pool.map(_draw, djobs, chunksize=1)

    cam = "Camelot 2.0"
    rivals = NATIVE[1:]
    sk = lambda d, key, k=1: d[key][f"k{k}"]["strict"]
    within = lambda a, b: a >= 0.9 * b
    verdict = {
        "1_draws_native_rival_within_10pct_honest_k1": float(np.mean(
            [any(within(sk(d, f"honest | plain | native | {n}"), sk(d, f"honest | plain | native | {cam}")) for n in rivals) for d in D])),
        "1_by_rival": {n: float(np.mean([within(sk(d, f"honest | plain | native | {n}"), sk(d, f"honest | plain | native | {cam}"))
                                         for d in D])) for n in rivals},
        "2_draws_bookless_within_10pct_equal_hours_k1": float(np.mean(
            [any(within(sk(d, f"honest | plain | equal | {n}"), sk(d, f"honest | plain | equal | {cam}"))
                 for n in ("Command hierarchy", "Open Space", "Haudenosaunee council")) for d in D])),
        "3_draws_rival_ahead_with_black_hats_k1": float(np.mean(
            [any(sk(d, f"black hats | plain | native | {n}") > sk(d, f"black hats | plain | native | {cam}") for n in rivals) for d in D])),
        "4_draws_not_above_dumb_baseline_with_decoy_k3": {
            f"{agents} | {n}": float(np.mean([sk(d, f"{agents} | decoy | native | {n}", 3) <= max(d[f"{agents} | decoy | native | {n}"]["baseline"].values())
                                              for d in D]))
            for agents in ("honest", "black hats") for n in NATIVE},
        "median_strict_k1": {key: float(np.median([sk(d, key) for d in D])) for key in D[0]},
        "median_strict_k3": {key: float(np.median([sk(d, key, 3) for d in D])) for key in D[0]},
    }
    json.dump({"default": res, "params": params, "draws": D, "verdict": verdict},
              open("results/stage_f.json", "w"), indent=1, default=float)
    json.dump(verdict, sys.stdout, indent=1, default=float)


if __name__ == "__main__":
    main()
