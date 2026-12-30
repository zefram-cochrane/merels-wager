"""Stage L on a Colab GPU, with stage J's servers.

    python -m wager.openings_l_colab --agile /content/private/agile.txt [--rehearse]

Results hold formulas, scores and fingerprints. No prompt or raw reply is saved, since either could carry the private text.
A rehearsal prints how fast it goes and how many replies are usable, and no scores.
"""

from __future__ import annotations

import argparse
import gzip
import json
import multiprocessing as mp
import os
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np

from .openings_l import FINGERPRINTS, FORMULAS, REHEARSAL_SEED, ROUNDS, SEED, arms, load, score
from .partners_j import MODELS, SEATS, curves_of, fit, play
from .partners_j_colab import SAMPLING, asker, serve


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agile", required=True)
    ap.add_argument("--rehearse", action="store_true")
    ap.add_argument("--share", type=float, default=0.22)
    ap.add_argument("--length", type=int, default=12288, help="the longest prompt and reply a server takes, in tokens")
    ap.add_argument("--out", default="/content/stage_l")
    a = ap.parse_args()
    texts, models = load(a.agile), list(MODELS)
    seed, formulas, rounds = (REHEARSAL_SEED, 32, 3) if a.rehearse else (SEED, FORMULAS, ROUNDS)
    os.makedirs(a.out, exist_ok=True)
    stem = f"{a.out}/stage_l" + ("_rehearsal" if a.rehearse else "")
    ports, began = serve(MODELS, a.share, a.length), time.time()
    name = lambda rnd: f"{stem}_proposals_{rnd:02d}.json.gz"
    old = [] if a.rehearse else [row for r in range(1, rounds + 1) if os.path.exists(name(r)) for row in json.load(gzip.open(name(r), "rt"))]

    def after(rnd, teams, usable):
        rows = [[t.arm.name, t.problem, *r[:5]] for t in teams for r in t.record if r[0] == rnd]
        with gzip.open(name(rnd) + ".part", "wt") as f:
            json.dump(rows, f)
        os.replace(name(rnd) + ".part", name(rnd))
        saved = {"models": models, "repos": MODELS, "seed": seed, "formulas": formulas, "rounds": rnd, "sampling": SAMPLING, "openings": list(texts),
                 "fingerprints": FINGERPRINTS, "seconds": time.time() - began, "usable": {m: u / max(n, 1) for m, (u, n) in usable.items()},
                 "usable by arm": {n: sum(len(t.record) for t in teams if t.arm.name == n) / (formulas * rnd * SEATS) for n in dict.fromkeys(t.arm.name for t in teams)},
                 "curves": {n: c.round(5).tolist() for n, c in curves_of(teams).items()}}
        if rnd == rounds and not a.rehearse:
            saved["score"] = score({n: np.array(c) for n, c in saved["curves"].items()}, models)
        json.dump(saved, open(stem + ".json", "w"))
        print(f"   {time.time() - began:.0f} s   usable " + "  ".join(f"{m} {u:.0%}" for m, u in saved["usable"].items()), flush=True)

    with mp.get_context("spawn").Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        play(asker(ports, {}), models, seed, formulas, rounds, mapper=lambda f, jobs: pool.imap(f, jobs, chunksize=8), only=arms(models),
             log=lambda s: print(s, flush=True), after=after, blind=a.rehearse, saved=old, openings=texts)
    print("finished", flush=True)


if __name__ == "__main__":
    main()
