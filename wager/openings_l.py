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
SEED, REHEARSAL_SEED = 20270101, 787
FORMULAS, ROUNDS = 256, 10
FINGERPRINTS = {     # sha256 of each text exactly as used
    "agile": "a7ef1fb10afa0c8c8a0f03b9223fe91111538c8b74a45717b60a3debd634aeb1",
    "plain": "cbd2b236d33cd715005dc8c8dada70305d4d8b71859f689c369dac899afaec00",
    "unrelated": "f39c1da22a7b91d79f874efd2e9d5c6ea8d0467ad113a822e3fa764540a476cd",
    "gnl": "8272096fad6befe1b1211f54bc18f282c129e59420c11b1a7d2e8dfc5b370717",
}
PRIVATE = {"agile"}


def load(private):
    """The opening texts by name. `private` maps the name of each private text to its path."""
    texts = {}
    for name, want in FINGERPRINTS.items():
        raw = Path(private[name] if name in PRIVATE else HERE / f"{name}.txt").read_bytes()
        if hashlib.sha256(raw).hexdigest() != want:
            raise ValueError(f"the {name} text is not the one registered")
        texts[name] = raw.decode()
    return texts


def arms(models, openings=tuple(FINGERPRINTS)):
    """The mixed team and four teams of copies, each with no opening and with every opening. No what-ifs."""
    return [Arm(t, opening=o) for t in [tuple(models)] + [(m,) * SEATS for m in models] for o in ("", *openings)]


def score(curves, models, openings=tuple(FINGERPRINTS)):
    """`curves` maps an arm's name to a (formulas, rounds) array of digits."""
    last = lambda team, o: curves[f"{team}|0|share" + (f"|{o}" if o else "")][:, -1]
    copies = lambda o: np.mean([last(m, o) for m in models], 0)
    against = lambda o: {"lead": (ci := boot(last("mixed", "agile") - last("mixed", o))), "other": (base := float(last("mixed", o).mean())),
                         "ratio": ci[0] / base if base else None, "verdict": verdict(ci, base)}
    c4 = boot((last("mixed", "agile") - last("mixed", "unrelated")) - (copies("agile") - copies("unrelated")))
    out = {"digits": {f"{t} | {o or 'nothing'}": boot(last(t, o)) for t in ("mixed", *models) for o in ("", *openings)},
           "criteria": {"1 its content helps": against("unrelated"), "2 it is worth having": against(""), "3 it beats plain words": against("plain"),
                        "4 it helps partners more than copies": {"difference": c4, "verdict": verdict(c4)}},
           "reported": {"copies, agile over unrelated": boot(copies("agile") - copies("unrelated")), "copies, agile over nothing": boot(copies("agile") - copies("")),
                        "mixed, unrelated over nothing": boot(last("mixed", "unrelated") - last("mixed", "")),
                        "mixed, plain over nothing": boot(last("mixed", "plain") - last("mixed", ""))}}
    if "gnl" in openings:
        out["reported"]["mixed, agile over gnl"] = boot(last("mixed", "agile") - last("mixed", "gnl"))
    return out


if __name__ == "__main__":
    saved = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "results/stage_l.json"))
    print(json.dumps(score({n: np.array(c) for n, c in saved["curves"].items()}, saved["models"], tuple(saved["openings"])), indent=1))
