"""Run the rule-based Wager test: all 16 combinations of the four conditions.

    python run.py --runs 2000 --out results/results.json
"""
import argparse
import json
import time
from dataclasses import asdict
from pathlib import Path

from wager.experiments import all_conditions, run_condition, verdict
from wager.world import World


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261204)
    ap.add_argument("--out", default="results/results.json")
    args = ap.parse_args()

    world = World()
    results = {}
    for cond in all_conditions():
        t0 = time.time()
        results[cond.label()] = run_condition(world, cond, args.runs, args.seed)
        c = results[cond.label()]["checks"]
        print(f"{cond.label():75s} {c}  ({time.time() - t0:.0f}s)", flush=True)

    out = {"world": asdict(world), "runs": args.runs, "seed": args.seed,
           "results": results, "verdict": verdict(results)}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=1))
    print(json.dumps(out["verdict"], indent=1))


if __name__ == "__main__":
    main()
