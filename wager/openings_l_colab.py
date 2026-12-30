"""Stage L on a Colab GPU, with stage J's servers.

    python -m wager.openings_l_colab --agile /content/private/agile.txt [--rehearse]

Results hold formulas, scores and fingerprints. No prompt or raw reply is saved, since either could carry the private text.
Formulas run in batches. While they run, only speed, usable replies and the average over every team are printed, so stopping
between batches cannot depend on the result. `python -m wager.openings_l <folder>` joins the batches and scores them.
"""

from __future__ import annotations

import argparse
import gzip
import json
import multiprocessing as mp
import os
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from .openings_l import BATCH, FINGERPRINTS, REHEARSAL_SEED, ROUNDS, SEED, arms, load
from .partners_j import MODELS, SEATS, curves_of, fit, play
from .partners_j_colab import SAMPLING, asker, serve


def batch(k, stem, ports, pool, texts, models, seed, formulas, rounds, only):
    """One batch of formulas, every arm. Prints speed and the average over every team, never a score by arm."""
    began, name = time.time(), lambda rnd: f"{stem}_proposals_{rnd:02d}.json.gz"
    old = [row for r in range(1, rounds + 1) if os.path.exists(name(r)) for row in json.load(gzip.open(name(r), "rt"))]

    def after(rnd, teams, usable):
        rows = [[t.arm.name, t.problem, *r[:5]] for t in teams for r in t.record if r[0] == rnd]
        with gzip.open(name(rnd) + ".part", "wt") as f:
            json.dump(rows, f)
        os.replace(name(rnd) + ".part", name(rnd))
        saved = {"models": models, "repos": MODELS, "seed": seed, "first": k * formulas, "formulas": formulas, "rounds": rnd, "sampling": SAMPLING,
                 "openings": list(texts), "fingerprints": FINGERPRINTS, "seconds": time.time() - began, "usable": {m: u / max(n, 1) for m, (u, n) in usable.items()},
                 "usable by arm": {n: sum(len(t.record) for t in teams if t.arm.name == n) / (formulas * rnd * SEATS) for n in dict.fromkeys(t.arm.name for t in teams)},
                 "curves": {n: c.round(5).tolist() for n, c in curves_of(teams).items()}}
        json.dump(saved, open(stem + ".json", "w"))
        print(f"   batch {k}, {time.time() - began:.0f} s   usable " + "  ".join(f"{m} {u:.0%}" for m, u in saved["usable"].items()), flush=True)

    play(asker(ports, {}), models, seed, formulas, rounds, mapper=lambda f, jobs: pool.imap(f, jobs, chunksize=8), only=only,
         log=lambda s: print(s, flush=True), after=after, blind=True, saved=old, openings=texts, first=k * formulas)
    return time.time() - began


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agile", required=True)
    ap.add_argument("--rehearse", action="store_true")
    ap.add_argument("--batches", default="0,1,2,3,4,5,6,7", help=f"which batches of {BATCH} formulas to run, in order")
    ap.add_argument("--skip", default="", help="openings to leave for later, such as gnl,lines")
    ap.add_argument("--only", default="", help="play these openings and nothing else, to fill in batches that ran without them")
    ap.add_argument("--deadline", type=float, default=float("inf"), help="start no batch that would end after this time, in seconds since 1970")
    ap.add_argument("--share", type=float, default=0.22)
    ap.add_argument("--length", type=int, default=12288, help="the longest prompt and reply a server takes, in tokens")
    ap.add_argument("--out", default="/content/stage_l")
    a = ap.parse_args()
    texts, models = load(a.agile), list(MODELS)
    only = [x for x in arms(models) if (x.opening in a.only.split(",") if a.only else x.opening not in a.skip.split(",") or not x.opening)]
    os.makedirs(a.out, exist_ok=True)
    ports, took = serve(MODELS, a.share, a.length), 0
    with mp.get_context("spawn").Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        if a.rehearse:
            batch(0, f"{a.out}/rehearsal", ports, pool, texts, models, REHEARSAL_SEED, 32, 3, only)
        else:
            for k in map(int, a.batches.split(",")):
                if time.time() + 1.05 * took > a.deadline:
                    print(f"no time for batch {k}", flush=True)
                    break
                took = max(took, batch(k, f"{a.out}/b{k:02d}", ports, pool, texts, models, SEED, BATCH, ROUNDS, only))
    print("finished", flush=True)


if __name__ == "__main__":
    main()
