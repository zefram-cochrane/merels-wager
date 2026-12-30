"""Stage J on a Colab GPU: four small open models served side by side by vLLM.

    python -m wager.partners_j_colab --rehearse     # 8 separate formulas, 6 rounds; scores not used
    python -m wager.partners_j_colab                # the run
    python -m wager.partners_j_colab --rerun        # 512 new formulas, sharing teams only
"""

from __future__ import annotations

import argparse
import gzip
import json
import multiprocessing as mp
import os
import subprocess
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from .partners_j import FORMULAS, MODELS, REHEARSAL_SEED, ROUNDS, SEED, SPARES, arms, curves_of, fit, play, score

CHAT = {"qwen": {"enable_thinking": False}, "smol": {"enable_thinking": False}}
SAMPLING = {"temperature": 0.8, "top_p": 0.95, "max_tokens": 200}
PORT = 8100
RERUN_SEED = 20261231


def post(url, body, timeout=600):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def serve(models, share, length=4096):
    """Start one server per model, each after the one before is ready, so their memory counts don't collide."""
    ports = {}
    for i, (name, repo) in enumerate(models.items()):
        port = PORT + i
        ports[name] = port
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3)
            print(f"{name} already up", flush=True)
            continue
        except OSError:
            pass
        out = open(f"/content/serve_{name}.log", "w")
        proc = subprocess.Popen(["vllm", "serve", repo, "--port", str(port), "--gpu-memory-utilization", str(share),
                                 "--max-model-len", str(length), "--served-model-name", name, "--host", "127.0.0.1"],
                                stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        began = time.time()
        while True:
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3)
                break
            except OSError:
                if proc.poll() is not None or time.time() - began > 900:
                    raise RuntimeError(f"{name} did not start: see /content/serve_{name}.log")
                time.sleep(3)
        print(f"{name} up in {time.time() - began:.0f} s", flush=True)
    return ports


def asker(ports, samples):
    def ask(model, prompts, seeds):
        def one(job):
            text, seed = job
            body = {"model": model, "messages": [{"role": "user", "content": text}], "seed": seed, **SAMPLING}
            if model in CHAT:
                body["chat_template_kwargs"] = CHAT[model]
            for attempt in range(4):
                try:
                    return post(f"http://127.0.0.1:{ports[model]}/v1/chat/completions", body)["choices"][0]["message"]["content"] or ""
                except OSError:
                    if attempt == 3:
                        raise
                    time.sleep(2 ** attempt)
        with ThreadPoolExecutor(128) as pool:
            out = list(pool.map(one, zip(prompts, seeds)))
        samples.setdefault(model, []).extend(out[:3])
        return out
    return ask


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rehearse", action="store_true")
    ap.add_argument("--rerun", action="store_true")
    ap.add_argument("--take", type=int, default=0, help="which set of rehearsal formulas")
    ap.add_argument("--formulas", type=int, default=FORMULAS)
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--share", type=float, default=0.22)
    ap.add_argument("--out", default="/content")
    a = ap.parse_args()
    repos = {n: {**MODELS, **SPARES}[n] for n in a.models.split(",")}
    seed, formulas, rounds = (REHEARSAL_SEED + a.take, 8, 6) if a.rehearse else (SEED, a.formulas, ROUNDS)
    if a.rerun:
        seed, formulas = RERUN_SEED, 512
    only = [x for x in arms(list(repos)) if x.share] if a.rerun else None
    stem = f"{a.out}/stage_j" + ("_rerun" if a.rerun else "") + ("_rehearsal" if a.rehearse else "")
    ports, samples, began = serve(repos, a.share), {}, time.time()
    old = [] if a.rehearse else [row for rnd in range(1, rounds + 1) if os.path.exists(f"{stem}_proposals_{rnd:02d}.json.gz")
                                 for row in json.load(gzip.open(f"{stem}_proposals_{rnd:02d}.json.gz", "rt"))]
    if old:
        print(f"picking up after round {max(r[2] for r in old)}", flush=True)

    def after(rnd, teams, usable):
        saved = {"models": list(repos), "repos": repos, "seed": seed, "formulas": formulas, "rounds": rnd, "sampling": SAMPLING,
                 "seconds": time.time() - began, "usable": {m: u / max(n, 1) for m, (u, n) in usable.items()},
                 "curves": {n: c.round(5).tolist() for n, c in curves_of(teams).items()}, "samples": samples}
        json.dump(saved, open(stem + ".json", "w"))
        # this round's proposals in a file of their own, so each can be copied off as it lands
        rows = [[t.arm.name, t.problem, r[0], r[1], r[2], r[3], r[4]] for t in teams for r in t.record if r[0] == rnd]
        with gzip.open(f"{stem}_proposals_{rnd:02d}.json.gz.part", "wt") as f:
            json.dump(rows, f)
        os.replace(f"{stem}_proposals_{rnd:02d}.json.gz.part", f"{stem}_proposals_{rnd:02d}.json.gz")
        print(f"   {time.time() - began:.0f} s   usable " + "  ".join(f"{m} {u:.0%}" for m, u in saved["usable"].items()), flush=True)

    with mp.get_context("spawn").Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        play(asker(ports, samples), list(repos), seed, formulas, rounds,
             mapper=lambda f, jobs: pool.imap(f, jobs, chunksize=8), log=lambda s: print(s, flush=True), after=after, blind=a.rehearse, only=only, saved=old)
    if a.rehearse:
        print("rehearsal done; its scores are not used")
        return
    saved = json.load(open(stem + ".json"))
    import numpy as np
    saved["score"] = score({n: np.array(c) for n, c in saved["curves"].items()}, saved["models"])
    json.dump(saved, open(stem + ".json", "w"))
    print(json.dumps(saved["score"]["criteria"], indent=1), flush=True)
    print("finished", flush=True)


if __name__ == "__main__":
    main()
