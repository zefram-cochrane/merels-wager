"""Stage K on a Colab GPU: four models served by vLLM, each with the add-ons its teams have learned.

    python -m wager.improve_k_colab --rehearse      # small, on separate formulas; team scores hidden
    python -m wager.improve_k_colab --repeats 0,1,2
"""

from __future__ import annotations

import argparse
import gzip
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from .improve_k import REHEARSAL_SEED, SEED, run, score
from .partners_j import MODELS
from .partners_j_colab import CHAT, SAMPLING, post

PORT = 8200


def serve(share):
    env = {**os.environ, "VLLM_ALLOW_RUNTIME_LORA_UPDATING": "True"}
    for i, (name, repo) in enumerate(MODELS.items()):
        url = f"http://127.0.0.1:{PORT + i}/health"
        try:
            urllib.request.urlopen(url, timeout=3)
            continue
        except OSError:
            pass
        proc = subprocess.Popen(["vllm", "serve", repo, "--port", str(PORT + i), "--gpu-memory-utilization", str(share), "--max-model-len", "4096",
                                 "--served-model-name", name, "--host", "127.0.0.1", "--enable-lora", "--max-loras", "5", "--max-lora-rank", "8",
                                 "--max-cpu-loras", "10"], stdout=open(f"/content/serve_k_{name}.log", "w"), stderr=subprocess.STDOUT,
                                env=env, start_new_session=True)
        began = time.time()
        while True:
            try:
                urllib.request.urlopen(url, timeout=3)
                break
            except OSError:
                if proc.poll() is not None or time.time() - began > 900:
                    raise RuntimeError(f"{name} did not start")
                time.sleep(3)
        print(f"{name} up in {time.time() - began:.0f} s", flush=True)
    return {name: PORT + i for i, name in enumerate(MODELS)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rehearse", action="store_true")
    ap.add_argument("--repeats", default="0,1,2")
    ap.add_argument("--share", type=float, default=0.17)
    a = ap.parse_args()
    home = "/content/stage_k" + ("_rehearsal" if a.rehearse else "")
    os.makedirs(home, exist_ok=True)
    ports, began, spent = serve(a.share), time.time(), {"asking": 0.0, "teaching": 0.0}

    def ask(maker, models, prompts, seeds):
        def one(job):
            model, text, seed = job
            body = {"model": model, "messages": [{"role": "user", "content": text}], "seed": seed, **SAMPLING}
            if maker in CHAT:
                body["chat_template_kwargs"] = CHAT[maker]
            for attempt in range(4):
                try:
                    return post(f"http://127.0.0.1:{ports[maker]}/v1/chat/completions", body)["choices"][0]["message"]["content"] or ""
                except OSError:
                    if attempt == 3:
                        raise
                    time.sleep(2 ** attempt)
        with ThreadPoolExecutor(128) as pool:
            return list(pool.map(one, zip(models, prompts, seeds)))

    def adapter(name):
        return f"{home}/models/{name}"

    def teach(jobs, generation):
        t = time.time()
        repeat = jobs[0][3].split("_")[0]
        with gzip.open(f"{home}/{repeat}_lessons{generation}.json.gz", "wt") as f:
            json.dump([{"line": j[0], "maker": j[1], "from": j[2], "to": j[3], "examples": j[4]} for j in jobs], f)
        def learn(maker):
            """Retrain one maker's models in a process of its own. True if it worked."""
            fresh = [j for j in jobs if j[1] == maker and not os.path.exists(adapter(j[3]) + "/adapter_model.safetensors")]
            if not fresh:
                return True
            order = [j for j in jobs if j[1] == maker]
            plan = {"base": MODELS[maker], "chat": CHAT.get(maker, {}), "jobs": [
                {"from": None if j[2] == maker else adapter(j[2]), "to": adapter(j[3]), "seed": generation * 100 + i, "examples": j[4]}
                for i, j in enumerate(order) if j in fresh]}
            path = f"{home}/{repeat}_plan{generation}_{maker}.json"
            json.dump(plan, open(path, "w"))
            done = subprocess.run([sys.executable, "-m", "wager.improve_k_teach", path]).returncode == 0
            os.remove(path)
            return done

        makers = list(dict.fromkeys(j[1] for j in jobs))
        pairs = [[m for m in pair if m in makers] for pair in (("qwen", "granite"), ("phi", "smol"))]     # two fit beside the servers
        for pair in pairs:
            with ThreadPoolExecutor(2) as pool:
                worked = dict(zip(pair, pool.map(learn, pair)))
            for maker in pair:
                if not worked[maker] and not learn(maker):       # once more, alone
                    raise RuntimeError(f"could not retrain {maker}")
        for maker in makers:
            mine = [j for j in jobs if j[1] == maker]
            with urllib.request.urlopen(f"http://127.0.0.1:{ports[maker]}/v1/models", timeout=60) as r:
                there = {m["id"] for m in json.load(r)["data"]} - {maker}
            for old in there - {j[3] for j in mine}:
                urllib_post(ports[maker], "unload_lora_adapter", {"lora_name": old})
            for j in mine:
                if j[3] not in there:
                    urllib_post(ports[maker], "load_lora_adapter", {"lora_name": j[3], "lora_path": adapter(j[3])})
        spent["teaching"] += time.time() - t
        print(f"   lesson {generation}: {time.time() - t:.0f} s", flush=True)

    def urllib_post(port, what, body):
        req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/{what}", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            r.read()

    def keep(label, teams):
        rows = [[name, t.problem, *r] for name, group in teams.items() for t in group for r in t.record]
        with gzip.open(f"{home}/{label}.json.gz.part", "wt") as f:
            json.dump(rows, f)
        os.replace(f"{home}/{label}.json.gz.part", f"{home}/{label}.json.gz")
        print(f"   {time.time() - began:.0f} s  {label}  {len(rows)} usable proposals", flush=True)

    def held(label):
        path = f"{home}/{label}.json.gz"
        if not os.path.exists(path):
            return None
        print(f"   {label} was already done", flush=True)
        return json.load(gzip.open(path, "rt"))

    size = dict(seed=REHEARSAL_SEED, exams=3, exam=8, exam_rounds=3, hunt=16, hunt_rounds=4, blind=True) if a.rehearse else dict(seed=SEED)
    results = []
    with mp.get_context("spawn").Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        for repeat in [0] if a.rehearse else [int(x) for x in a.repeats.split(",")]:
            path = f"{home}/result{repeat}.json"
            if os.path.exists(path) and not a.rehearse:
                results.append(json.load(open(path)))
                continue
            results.append(run(ask, teach, list(MODELS), repeat=repeat, keep=keep, held=held, log=lambda s: print(s, flush=True),
                               mapper=lambda f, jobs: pool.imap(f, jobs, chunksize=8), **size))
            json.dump(results[-1], open(path, "w"))
    saved = {"models": MODELS, "sampling": SAMPLING, "seconds": time.time() - began, "teaching seconds": spent["teaching"], "results": results}
    if not a.rehearse:
        saved["score"] = score(results, list(MODELS))
        print(json.dumps({k: v["verdict"] for k, v in saved["score"]["criteria"].items()}, indent=1))
    json.dump(saved, open(f"{home}/stage_k.json", "w"))
    print(f"finished in {time.time() - began:.0f} s, {spent['teaching']:.0f} s of it teaching", flush=True)


if __name__ == "__main__":
    main()
