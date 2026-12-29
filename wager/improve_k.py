"""Stage K: teams that retrain on their own best finds. Rules in PREDICTIONS.md.

Two functions are handed in, so the tests need no GPU: `ask(seats' names, prompts, seeds) -> texts` and
`teach(jobs, generation)`, which retrains models. `wager/improve_k_colab.py` supplies the real ones.
"""

from __future__ import annotations

import json
import math
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np

from .partners_j import SEATS, Arm, Team, digits, fit, is_whatif, make_problem, prompt, read_reply, shape

EXAMS, EXAM, EXAM_ROUNDS, HUNT, HUNT_ROUNDS, LESSON, REPEATS = 4, 48, 6, 64, 8, 128, 3
SEED = 20270101
REHEARSAL_SEED = 888


@dataclass
class Line:
    """One team and its history. `seats` are makers; `taught` says which maker has been retrained, and as what."""
    name: str
    seats: tuple
    twin: bool = False
    private: bool = False
    start: str = ""                  # a twin starts as this team
    taught: dict = field(default_factory=dict)

    def model(self, maker):
        return self.taught.get(maker, maker)


def lines(makers):
    out = [Line("mixed", tuple(makers))] + [Line(m, (m,) * SEATS) for m in makers]
    out += [Line(x.name + "-twin", x.seats, twin=True, start=x.name) for x in list(out)]
    return out + [Line("private", tuple(makers), private=True, start="mixed")]


def session(ask, who, problems, rounds, tag, mapper=map):
    """Every line works through the same problems in step, with half its calls on what-ifs and a shared record.
    Returns {line: [Team]}. Each record row is (round, seat, formula, error, unseen error, prompt)."""
    teams = {x.name: [Team(Arm(x.seats, 2), i) for i in range(len(problems))] for x in who}
    by_name, cache = {x.name: x for x in who}, {}
    for rnd in range(1, rounds + 1):
        calls = {}
        for name, group in teams.items():
            line = by_name[name]
            for team in group:
                for seat, maker in enumerate(line.seats):
                    rng = np.random.default_rng([*tag, zlib.crc32(name.encode()), team.problem, rnd, seat])
                    whatif = is_whatif(team.arm, seat, rnd)
                    record = team.best(int(rng.integers(1, rnd + 1)) if whatif else rnd)
                    text = prompt(problems[team.problem], record, whatif)
                    calls.setdefault(maker, []).append((team, seat, line.model(maker), text, int(rng.integers(2**31))))
        with ThreadPoolExecutor(len(calls)) as pool:
            jobs = {m: pool.submit(ask, m, [c[2] for c in cs], [c[3] for c in cs], [c[4] for c in cs]) for m, cs in calls.items()}
            replies = {m: j.result() for m, j in jobs.items()}
        found = [(team, seat, text, read_reply(reply)) for m, cs in calls.items()
                 for (team, seat, _, text, _), reply in zip(cs, replies[m])]
        new = sorted({(t.problem, f) for t, _, _, f in found if f} - cache.keys())
        cache.update(zip(new, mapper(fit, [(f, problems[p]) for p, f in new])))
        for team, seat, text, formula in found:
            got = cache.get((team.problem, formula))
            if got:
                team.record.append((rnd, seat, formula, *got, text))
        for group in teams.values():
            for team in group:
                top = team.best(rnd + 1)
                team.curve.append(digits(top[0][4]) if top else 0.0)
    return teams


def variety(team):
    """The share of same-round pairs of proposals that differ in structure."""
    rounds = {}
    for r in team.record:
        rounds.setdefault(r[0], []).append(shape(r[2]))
    differ = [a != b for s in rounds.values() for i, a in enumerate(s) for b in s[:i]]
    return float(np.mean(differ)) if differ else float("nan")


def cut(team):
    """How far each proposal cut the team's error when it was made, in digits, against the best before that round."""
    out = []
    for r in team.record:
        before = min([1.0] + [q[3] for q in team.record if q[0] < r[0]])
        out.append(math.log10(max(before, 1e-6)) - math.log10(max(min(r[3], 1.0), 1e-6)))
    return out


def lesson(teams, how, rng, size=LESSON, seat=None):
    """`size` examples (prompt, formula) from one line's hunt: its biggest cuts in error, or for a twin any at random.
    The same formula for the same problem counts once. Too few are repeated to make up the number."""
    pool = {}
    for team in teams:
        for r, c in zip(team.record, cut(team)):
            if seat is None or r[1] == seat:
                key = (team.problem, r[2])
                if key not in pool or c > pool[key][0]:
                    pool[key] = (c, r[5], r[2])
    rows = [pool[k] for k in sorted(pool)]
    if how == "random":
        picked = [rows[i] for i in rng.permutation(len(rows))[:size]]
    else:
        picked = sorted((r for r in rows if r[0] > 0), key=lambda r: -r[0])[:size]
    if not picked:
        return []
    return [(picked[i % len(picked)][1], picked[i % len(picked)][2]) for i in range(size)]


def lessons(line, teams, tag):
    """What each of a line's makers is taught: {maker: examples}."""
    rng = np.random.default_rng([*tag, zlib.crc32(line.name.encode())])
    how = "random" if line.twin else "best"
    if line.private:
        return {m: lesson(teams, how, rng, seat=s) for s, m in enumerate(line.seats)}
    shared = lesson(teams, how, rng)
    return {m: shared for m in dict.fromkeys(line.seats)}


def run(ask, teach, makers, seed=SEED, repeat=0, exams=EXAMS, exam=EXAM, exam_rounds=EXAM_ROUNDS, hunt=HUNT,
        hunt_rounds=HUNT_ROUNDS, mapper=map, log=print, keep=None, blind=False, held=None):
    """One repeat. `teach(jobs, generation)` gets [(line, maker, model it is now, new name, examples)] and retrains them.
    `keep(label, teams)` saves a finished session and `held(label)` gives one back, or None, to pick up a run that was cut off.
    Returns {line: {"digits": exams x formulas, "variety": exams x formulas}}."""
    def once(label, *args):
        rows = held(label) if held else None
        if rows is None:
            teams = session(ask, *args, mapper)
            if keep:
                keep(label, teams)
            return teams
        active, problems, rounds, _ = args
        teams = {x.name: [Team(Arm(x.seats, 2), i) for i in range(len(problems))] for x in active}
        for name, problem, *r in rows:
            teams[name][problem].record.append(tuple(r))
        for team in (t for group in teams.values() for t in group):
            for rnd in range(1, rounds + 1):
                top = team.best(rnd + 1)
                team.curve.append(digits(top[0][4]) if top else 0.0)
        return teams
    who = lines(makers)
    first = [x for x in who if not x.start]
    paper = [make_problem(seed + repeat, i) for i in range(exam)]
    out = {x.name: {"digits": [], "variety": []} for x in who}
    for g in range(exams):
        active = first if g == 0 else who           # everyone starts from the same models, so exam 0 is run once
        sat = once(f"r{repeat}_exam{g}", active, paper, exam_rounds, [seed, repeat, g, 0])
        for x in who:
            group = sat[x.name if x.name in sat else x.start]
            out[x.name]["digits"].append([t.curve[-1] for t in group])
            out[x.name]["variety"].append([variety(t) for t in group])
        if blind:
            log(f"repeat {repeat} exam {g}: all teams {np.mean([v['digits'][-1] for v in out.values()]):.2f}")
        else:
            log(f"repeat {repeat} exam {g}: " + "  ".join(f"{n} {np.mean(v['digits'][-1]):.2f}/{np.nanmean(v['variety'][-1]):.2f}" for n, v in out.items()))
        if g == exams - 1:
            break
        fresh = [make_problem(seed + 1000 * (repeat + 1) + g, i) for i in range(hunt)]
        trip = once(f"r{repeat}_hunt{g}", active, fresh, hunt_rounds, [seed, repeat, g, 1])
        jobs = []
        for x in who:
            group = trip[x.name if x.name in trip else x.start]
            for maker, examples in lessons(x, group, [seed, repeat, g, 2]).items():
                if examples:
                    jobs.append((x.name, maker, x.model(maker), f"r{repeat}_{x.name}_{maker}_{g + 1}", examples))
        teach(jobs, g + 1)
        for name, maker, _, new, _ in jobs:
            next(x for x in who if x.name == name).taught[maker] = new
    return out


# ---------------------------------------------------------------- scoring against PREDICTIONS.md

def spread(values, seed=1, draws=10000):
    """`values` is one array per repeat. Mean and 95% interval from resampling formulas within repeats, and each repeat's mean."""
    rng = np.random.default_rng(seed)
    values = [np.asarray(v, float) for v in values]
    values = [v[~np.isnan(v)] for v in values]
    means = np.mean([v[rng.integers(0, len(v), (draws, len(v)))].mean(1) for v in values], 0)
    each = [float(v.mean()) for v in values]
    return {"mean": float(np.mean(each)), "interval": [float(x) for x in np.percentile(means, [2.5, 97.5])], "repeats": each}


def verdict(s, base=None):
    hold, lose = (0.10 * base, 0.05 * base) if base is not None else (0.0, 0.0)
    if s["interval"][0] > 0 and s["mean"] >= hold and min(s["repeats"]) > 0:
        return "holds"
    return "lost" if s["mean"] <= 0 or s["mean"] < lose else "not shown"


def score(results, makers):
    """`results` is a list of what `run` returned, one per repeat."""
    D = lambda n, g: [np.asarray(r[n]["digits"][g], float) for r in results]
    V = lambda n, g: [np.asarray(r[n]["variety"][g], float) for r in results]
    each = lambda f, *a: [f(*x) for x in zip(*a)]
    copies = lambda F, g: [np.nanmean(x, 0) for x in zip(*[F(m, g) for m in makers])]
    last = len(results[0]["mixed"]["digits"]) - 1
    gain = lambda n, a=0, b=last: each(lambda x, y: y - x, D(n, a), D(n, b))
    teams = ["mixed", *makers]
    above = [np.mean([a - b for a, b in zip(x, y)], 0) for x, y in
             zip(zip(*[gain(t) for t in teams]), zip(*[gain(t + "-twin") for t in teams]))]
    valid = spread(above)
    taught = verdict(valid) == "holds"
    mixed_gain, copies_gain = gain("mixed"), each(lambda x, y: y - x, copies(D, 0), copies(D, last))
    c1 = spread(each(np.subtract, mixed_gain, copies_gain))
    # criterion 2: the best copies are picked on half of each repeat's formulas, pooled, and scored on the other half
    halves = [np.array_split(np.random.default_rng([2, k]).permutation(len(x)), 2) for k, x in enumerate(D("mixed", last))]

    def against_best(team, g=last):
        diff, base, picked = [np.zeros(len(x)) for x in D(team, g)], [], []
        for pick, mark in ((0, 1), (1, 0)):
            best = max(makers, key=lambda m: np.mean([x[h[pick]].mean() for x, h in zip(D(m, g), halves)]))
            picked.append(best)
            for k, h in enumerate(halves):
                other = D(best, g)[k][h[mark]]
                diff[k][h[mark]] = D(team, g)[k][h[mark]] - other
                base.append(other.mean())
        return spread(diff), float(np.mean(base)), picked
    c2, base, picked = against_best("mixed")
    p2, p_base, _ = against_best("private")
    lead = lambda g: each(np.subtract, V("mixed", g), copies(V, g))
    c3 = spread(each(lambda now, then: now - 0.5 * then, lead(last), lead(0)))
    c4 = spread(each(np.subtract, gain("mixed", last - 1, last), gain("mixed", 0, 1)))
    void = lambda v: v if taught else "no answer"
    names = list(results[0])
    out = {
        "learning from success": {**valid, "verdict": "holds" if taught else "not shown"},
        "criteria": {
            "1 partners improve faster": {**c1, "mixed gain": spread(mixed_gain), "copies gain": spread(copies_gain), "verdict": void(verdict(c1))},
            "2 even the best copies fall behind": {**c2, "copies": base, "ratio": c2["mean"] / base, "picked": picked, "verdict": verdict(c2, base)},
            "3 variety survives sharing": {**c3, "lead by exam": [spread(lead(g)) for g in range(last + 1)], "verdict": verdict(c3)},
            "4 learning flow accelerates": {**c4, "verdict": void(verdict(c4))}},
        "digits": {n: [spread(D(n, g)) for g in range(last + 1)] for n in names},
        "variety": {n: [spread(V(n, g)) for g in range(last + 1)] for n in names},
        "private less pooled": {"variety": spread(each(np.subtract, V("private", last), V("mixed", last))),
                                "digits": spread(each(np.subtract, D("private", last), D("mixed", last)))},
        "private against the best copies": {**p2, "copies": p_base, "ratio": p2["mean"] / p_base},
        "pooled against the best copies, by exam": [against_best("mixed", g)[0] for g in range(last + 1)]}
    c = out["criteria"]
    out["predictions"] = {1: taught, 2: c1["mean"] > 0, 3: c2["mean"] > 0, 4: c3["mean"] > 0, 5: c4["mean"] > 0,
                          6: out["private less pooled"]["variety"]["mean"] > 0, 7: out["private less pooled"]["digits"]["mean"] > 0}
    return out


if __name__ == "__main__":
    saved = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "results/stage_k.json"))
    print(json.dumps(score(saved["results"], list(saved["models"])), indent=1))
