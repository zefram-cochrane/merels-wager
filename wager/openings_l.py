"""Stage L: does starting with The Agile Way help a team of models learn? Rules in PREDICTIONS.md.

Stage J's game, with every call opened by one of several texts. The Agile Way is unpublished and private: it is read from
a path given at run time, checked against the fingerprint below, and never written to this repository or to any result.

    python -m wager.openings_l results/stage_l.json      # print the scores from saved curves
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from .partners_j import SEATS, Arm, boot, verdict

HERE = Path(__file__).parent / "openings"
SEED, REHEARSAL_SEED, SHUFFLE_SEED = 20270101, 787, 66
FORMULAS, ROUNDS, BATCH = 512, 10, 64
FINGERPRINTS = {     # sha256 of each text exactly as used
    "agile": "a7ef1fb10afa0c8c8a0f03b9223fe91111538c8b74a45717b60a3debd634aeb1",
    "unrelated": "f39c1da22a7b91d79f874efd2e9d5c6ea8d0467ad113a822e3fa764540a476cd",
    "words": "e6c8b4f2429526054b5f446578a6714a1d291548485b9d7bbc33c0d779ee2a28",
    "lines": "980563c9d9f00302fd0cb556b10b300526882898b88681d9c64d3650f9044997",
    "gemini": "550fdfbf726d32045ba421ad97a8c9a0ad3fae0eb6ff4c260b910443b8ab0076",
    "plain": "cbd2b236d33cd715005dc8c8dada70305d4d8b71859f689c369dac899afaec00",
    "gnl": "8272096fad6befe1b1211f54bc18f282c129e59420c11b1a7d2e8dfc5b370717",
}
PRIVATE = {"agile", "words", "lines"}      # the two shuffles hold every word of the private text, so they are private too
COPIES = ("agile", "unrelated")            # the only openings the teams of copies play with


def shuffled(text, unit):
    """The same text with its words, or its lines, in random order. Line lengths and blank lines stay where they were."""
    rng = np.random.default_rng([SHUFFLE_SEED, len(unit)])
    lines = text.splitlines()
    full = [i for i, line in enumerate(lines) if line.strip()]
    if unit == "lines":
        for i, j in zip(full, rng.permutation(full)):
            lines[i] = text.splitlines()[j]
    else:
        words = text.split()
        words = iter([words[i] for i in rng.permutation(len(words))])
        for i in full:
            lines[i] = " ".join(next(words) for _ in lines[i].split())
    return "\n".join(lines) + "\n"


def load(agile):
    """The opening texts by name, each checked against its fingerprint. `agile` is the path of the private text."""
    texts = {}
    for name, want in FINGERPRINTS.items():
        text = Path(agile if name == "agile" else HERE / f"{name}.txt").read_bytes().decode() if name not in ("words", "lines") else shuffled(texts["agile"], name)
        if hashlib.sha256(text.encode()).hexdigest() != want:
            raise ValueError(f"the {name} text is not the one registered")
        texts[name] = text
    return texts


def arms(models, openings=tuple(FINGERPRINTS)):
    """The mixed team with no opening and with every opening, and four teams of copies with two of them. No what-ifs."""
    return ([Arm(tuple(models), opening=o) for o in ("", *openings)] +
            [Arm((m,) * SEATS, opening=o) for m in models for o in COPIES])


def score(curves, models):
    """`curves` maps an arm's name to a (formulas, rounds) array of digits."""
    last = lambda team, o: np.asarray(curves[f"{team}|0|share" + (f"|{o}" if o else "")])[:, -1]
    copies = lambda o: np.mean([last(m, o) for m in models], 0)
    lead = lambda a, b: boot(last("mixed", a) - last("mixed", b))

    def against(*others):
        """The Agile Way against each of the others. It has to beat them all to hold, and is lost if it loses to any."""
        each = {}
        for o in others:
            ci, base = lead("agile", o), float(last("mixed", o).mean())
            each[o or "nothing"] = {"lead": ci, "other": base, "ratio": ci[0] / base if base else None, "verdict": verdict(ci, base)}
        said = {e["verdict"] for e in each.values()}
        return {"against": each, "verdict": said.pop() if len(said) == 1 else "lost" if "lost" in said else "not shown"}

    gain = lambda who: who("agile") - who("unrelated")
    no_qwen = lambda o: np.mean([last(m, o) for m in models if m != "qwen"], 0)
    c4 = boot(gain(lambda o: last("mixed", o)) - gain(copies))
    has = [o for o in FINGERPRINTS if f"mixed|0|share|{o}" in curves]
    return {"digits": {n: boot(np.asarray(c)[:, -1]) for n, c in curves.items()},
            "criteria": {"1 its content helps": against("unrelated", "words"), "2 it is worth having": against(""),
                         "3 it beats short prompts": against("gemini", "plain"),
                         "4 it helps partners more than copies": {"difference": c4, "verdict": verdict(c4)}},
            "reported": {**{f"mixed, {o} over nothing": lead(o, "") for o in has}, **{f"mixed, agile over {o}": lead("agile", o) for o in ("lines", "gnl") if o in has},
                         "copies, agile over unrelated": boot(gain(copies)),
                         "criterion 4 without the qwen copies": boot(gain(lambda o: last("mixed", o)) - gain(no_qwen))}}


def joined(files):
    """One set of curves from the batches' files, each arm's formulas in order. An arm run in more than one session may be split over folders."""
    parts = {}
    for f in files:
        d = json.load(open(f))
        if d["rounds"] != ROUNDS or d["fingerprints"] != FINGERPRINTS or d["seed"] != SEED:
            raise ValueError(f"{f} is unfinished or from other texts or formulas")
        for n, c in d["curves"].items():
            if d["first"] in parts.setdefault(n, {}):
                raise ValueError(f"{f} repeats {n} on formulas already read")
            parts[n][d["first"]] = c
    return {n: np.concatenate([np.array(p[k], float) for k in sorted(p)]) for n, p in parts.items()}, d["models"]


if __name__ == "__main__":
    where = Path(sys.argv[1] if len(sys.argv) > 1 else "results/stage_l.json")
    if where.is_dir():
        curves, models = joined(sorted(where.glob("**/b*.json")))
    else:
        saved = json.load(open(where))
        curves, models = {n: np.array(c) for n, c in saved["curves"].items()}, saved["models"]
    print(json.dumps(score(curves, models), indent=1))
