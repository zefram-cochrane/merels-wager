"""Stage J: do diverse partners out-learn copies and what-ifs? Rules in PREDICTIONS.md.

Teams of four calls a round look for hidden formulas. Models propose, a program fits and scores.
The models sit behind one function, `ask(model, prompts, seeds) -> texts`, so the tests need no GPU.
`wager/partners_j_colab.py` supplies the real models.
"""

from __future__ import annotations

import ast
import json
import math
import re
import sys
import warnings
import zlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import least_squares

MODELS = {
    "qwen": "Qwen/Qwen3-4B",
    "phi": "microsoft/Phi-4-mini-instruct",
    "smol": "HuggingFaceTB/SmolLM3-3B",
    "granite": "ibm-granite/granite-3.3-2b-instruct",
}
SPARES = {"falcon": "tiiuae/Falcon3-3B-Instruct", "ministral": "mistralai/Ministral-3-3B-Instruct-2512"}
SEATS, ROUNDS, FORMULAS, SHOWN, CAP = 4, 20, 64, 5, 6.0
SEED = 20261230
REHEARSAL_SEED = 777
FUNCS = {"sin": np.sin, "cos": np.cos, "exp": np.exp, "log": np.log, "sqrt": np.sqrt, "tanh": np.tanh, "abs": np.abs}
CONSTANTS = 8     # at most this many in one formula; any of the names c0 to c19 will do
TERMS = 2
NAMES = {"x", "y", "z", "pi"} | {f"c{i}" for i in range(20)}


# ---------------------------------------------------------------- hidden formulas

def _term(rng):
    """One random term: a wave, a bump, a ratio, a saturation, a root or a product."""
    v = [str(s) for s in rng.permutation(["x", "y", "z"])]
    a, b = round(rng.uniform(0.6, 3.0), 2), round(rng.uniform(0.3, 2.0), 2)
    return [
        f"sin({a}*{v[0]}+{b}*{v[1]})", f"{v[0]}*sin({a}*{v[1]})", f"exp(-{b}*{v[0]}**2)*{v[1]}",
        f"{v[0]}/({b}+{v[1]}**2)", f"tanh({a}*{v[0]}*{v[1]})", f"sqrt({b}+{v[0]}**2)*{v[1]}",
        f"log({b}+{v[0]}**2+{v[1]}**2)", f"{v[0]}*{v[1]}*{v[2]}", f"cos({a}*{v[0]})*{v[1]}**2",
    ][rng.integers(9)]


@dataclass
class Problem:
    truth: str
    fit_x: np.ndarray
    fit_y: np.ndarray
    test_x: np.ndarray
    test_y: np.ndarray


def make_problem(seed, index):
    """TERMS different terms, each scaled to a spread between 1 and 1.7."""
    rng = np.random.default_rng([seed, index])
    fit_x, test_x = rng.uniform(-2, 2, (64, 3)), rng.uniform(-2, 2, (200, 3))
    terms = []
    while len(terms) < TERMS:
        t = _term(rng)
        if re.sub(r"[\d.]+", "", t) not in {re.sub(r"[\d.]+", "", u) for u in terms}:
            terms.append(t)
    every, parts = np.vstack([fit_x, test_x]), []
    for t in terms:
        v = np.broadcast_to(compile_formula(t)[0](every, np.zeros(0)), len(every))
        w = round(float(rng.choice([-1, 1]) * rng.uniform(1.0, 1.7) / v.std()), 2)
        parts.append(f"{w}*{t}")
    truth = " + ".join(parts)
    y = compile_formula(truth)[0](every, np.zeros(0))
    return Problem(truth, fit_x, y[:64], test_x, y[64:])


# ---------------------------------------------------------------- reading and fitting proposals

class Unusable(ValueError):
    pass


def compile_formula(text):
    """Turn text into a function, allowing only arithmetic, the named functions and up to CONSTANTS constants."""
    if len(text) > 400:
        raise Unusable("too long")
    try:
        tree = ast.parse(text.strip().replace("^", "**"), mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError) as e:
        raise Unusable("not a formula") from e
    used = set()

    def build(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float) and abs(n.value) < 1e6:
            value = float(n.value)
            return lambda e: value
        if isinstance(n, ast.Name) and n.id in NAMES:
            used.add(n.id)
            name = n.id
            return lambda e: e[name]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            f = build(n.operand)
            return (lambda e: -f(e)) if isinstance(n.op, ast.USub) else f
        if isinstance(n, ast.BinOp):
            f, g = build(n.left), build(n.right)
            ops = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply, ast.Div: np.divide, ast.Pow: np.power}
            if type(n.op) in ops:
                op = ops[type(n.op)]
                return lambda e: op(f(e), g(e))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FUNCS and len(n.args) == 1 and not n.keywords:
            fn, f = FUNCS[n.func.id], build(n.args[0])
            return lambda e: fn(f(e))
        raise Unusable("something other than a formula")

    body = build(tree.body)
    if sum(u[0] == "c" for u in used) > CONSTANTS:
        raise Unusable("too many constants")
    constants = sorted((u for u in used if u[0] == "c"), key=lambda u: int(u[1:]))

    def value(points, c):
        env = {"x": points[:, 0], "y": points[:, 1], "z": points[:, 2], "pi": math.pi, **dict(zip(constants, c))}
        with np.errstate(all="ignore"):
            return body(env)

    return value, constants, used


TAIL = re.compile(r"\s*(,|;|\(\s*(fitted|share|with|where)|\b(leaves|leaving|leave|where|with|which|shares|this|because)\b).*$", re.I)


def read_reply(text):
    """The first formula in a reply that uses at least one variable, tidied; None if there is none."""
    text = re.sub(r"<think>.*?(</think>|$)", " ", text, flags=re.S).replace("\\n", "\n")
    for line in re.sub(r"[`$\\]", " ", text).splitlines():
        line = re.sub(r"^\s*(\d+\.\s+|[-*]\s+)?(\*\*)?(formula|answer|new formula)?(\*\*)?\s*:?\s*", "", line, flags=re.I)
        for part in reversed(TAIL.sub("", line).split("=")):
            part = part.replace("np.", "").replace("math.", "").strip().rstrip(".,;: ")
            try:
                used = compile_formula(part)[2] if part else set()
            except Unusable:
                continue
            if used & {"x", "y", "z"}:
                return re.sub(r"\s+", "", part.replace("^", "**"))
    return None


def straight(text):
    """Constants the formula is a straight line in, taken together: these can be solved for exactly."""
    tree = ast.parse(text, mode="eval")
    names = [n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and re.fullmatch(r"c\d+", n.id)]

    def walk(n):
        if isinstance(n, ast.Name) and names.count(n.id) == 1:
            return {n.id}
        if isinstance(n, ast.UnaryOp):
            return walk(n.operand)
        if isinstance(n, ast.BinOp):
            if isinstance(n.op, (ast.Add, ast.Sub)):
                return walk(n.left) | walk(n.right)
            if isinstance(n.op, ast.Mult):
                return max(walk(n.left), walk(n.right), key=len)
            if isinstance(n.op, ast.Div):
                return walk(n.left)
        return set()
    return walk(tree.body)


def fit(job):
    """Fit the constants. Returns (error on the fitting points, error on the unseen points)."""
    text, problem = job
    value, constants, _ = compile_formula(text)
    line = straight(text)
    li = [i for i, c in enumerate(constants) if c in line]
    ni = [i for i, c in enumerate(constants) if c not in line]
    var, var_t, huge = problem.fit_y.var(), problem.test_y.var(), 1e6
    clean = lambda v: np.clip(np.nan_to_num(np.real(v), nan=huge, posinf=huge, neginf=-huge), -huge, huge)

    def solve(bent):
        """The best straight-line constants for given values of the others, and what is left over."""
        c = np.zeros((len(li) + 1, len(constants)))
        c[:, ni] = bent
        c[np.arange(1, len(li) + 1), li] = 1.0
        out = np.broadcast_to(value(problem.fit_x, [k[:, None] for k in c.T]), (len(li) + 1, 64))
        if li:
            base, slopes = clean(out[0]), clean(out[1:] - out[0]).T
            size = np.maximum(np.linalg.norm(slopes, axis=0), 1e-12)
            best = np.linalg.lstsq(slopes / size, problem.fit_y - base, rcond=1e-10)[0] / size
            c[0, li] = best
            return c[0], clean(np.broadcast_to(value(problem.fit_x, c[0]), 64) - problem.fit_y)
        return c[0], clean(out[0] - problem.fit_y)

    rng = np.random.default_rng(zlib.crc32(text.encode()))
    starts = [np.ones(len(ni))] + [rng.normal(0, 1.5, len(ni)) for _ in range(5)] if ni else [np.zeros(0)]
    err, best = np.inf, None
    for bent in starts:
        try:
            if ni:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    bent = least_squares(lambda b: solve(b)[1], bent, method="lm", max_nfev=20 * (len(ni) + 1)).x
            c, left = solve(bent)
        except (ValueError, np.linalg.LinAlgError):
            continue
        if np.mean(left ** 2) / var < err:
            err, best = float(np.mean(left ** 2) / var), c
        if err < 1e-12:
            break
    if best is None:
        return None
    unseen = clean(np.broadcast_to(value(problem.test_x, best), 200)) - problem.test_y
    return err, float(np.mean(unseen ** 2) / var_t)


def digits(unseen):
    return float(min(CAP, max(0.0, -math.log10(max(unseen, 1e-12)))))


def shape(text):
    """A formula's structure: constants and numbers alike, and the order of sums and products ignored."""
    def walk(n):
        if isinstance(n, ast.Expression):
            return walk(n.body)
        if isinstance(n, ast.Constant) or (isinstance(n, ast.Name) and re.fullmatch(r"c\d+", n.id)):
            return "C"
        if isinstance(n, ast.Name):
            return n.id
        if isinstance(n, ast.UnaryOp):
            return walk(n.operand)
        if isinstance(n, ast.Call):
            return f"{n.func.id}({walk(n.args[0])})"
        kind = {ast.Add: "+", ast.Sub: "+", ast.Mult: "*", ast.Div: "/", ast.Pow: "^"}[type(n.op)]
        if kind in "+*":
            def parts(m):
                same = isinstance(m, ast.BinOp) and {ast.Add: "+", ast.Sub: "+", ast.Mult: "*"}.get(type(m.op)) == kind
                return parts(m.left) + parts(m.right) if same else [walk(m)]
            return "(" + kind.join(sorted(parts(n))) + ")"
        if kind == "^" and isinstance(n.right, ast.Constant):
            return f"({walk(n.left)}^{n.right.value:g})"
        return f"({walk(n.left)}{kind}{walk(n.right)})"
    return walk(ast.parse(text, mode="eval"))


def overlap(rows):
    """From saved proposals (arm, problem, round, seat, text, ...): for each arm, the share of same-round pairs with
    one structure, and the share of proposals whose structure the team had already tried in an earlier round."""
    shapes, teams = {}, {}
    for arm, problem, rnd, _, text, *_ in rows:
        if text not in shapes:
            shapes[text] = shape(text)
        teams.setdefault(arm, {}).setdefault(problem, {}).setdefault(rnd, []).append(shapes[text])
    out = {}
    for arm, problems in teams.items():
        pairs, repeats = {}, {}
        for problem, rounds in problems.items():
            seen, same, total, old, n = set(), 0, 0, 0, 0
            for rnd in sorted(rounds):
                now = rounds[rnd]
                same += sum(a == b for i, a in enumerate(now) for b in now[:i])
                total += len(now) * (len(now) - 1) // 2
                old, n = old + sum(s in seen for s in now), n + len(now)
                seen.update(now)
            pairs[problem], repeats[problem] = same / max(total, 1), old / max(n, 1)
        out[arm] = {"same round": pairs, "tried before": repeats}
    return out


# ---------------------------------------------------------------- teams

@dataclass(frozen=True)
class Arm:
    team: tuple            # one model name per seat
    whatifs: int = 0       # how many of the four calls are what-ifs
    share: bool = True
    opening: str = ""      # stage L: the name of a text every call starts with

    @property
    def name(self):
        who = "mixed" if len(set(self.team)) > 1 else self.team[0]
        return f"{who}|{self.whatifs}|{'share' if self.share else 'alone'}" + (f"|{self.opening}" if self.opening else "")


def arms(models):
    teams = [tuple(models)] + [(m,) * SEATS for m in models]
    return [Arm(t, w) for t in teams for w in (0, 2, 4)] + [Arm(t, 0, False) for t in teams]


@dataclass
class Team:
    arm: Arm
    problem: int
    record: list = field(default_factory=list)   # (round, seat, text, error, unseen)
    curve: list = field(default_factory=list)

    def best(self, before, seat=None):
        """The five best different formulas on record before a round, for one seat or the whole team."""
        seen, out = set(), []
        for r in sorted((r for r in self.record if r[0] < before and (seat is None or r[1] == seat)), key=lambda r: r[3]):
            if r[2] not in seen:
                seen.add(r[2])
                out.append(r)
        return out[:SHOWN]


def is_whatif(arm, seat, rnd):
    """At half, seats 0 and 1 replay the past on odd rounds and seats 2 and 3 on even rounds."""
    return arm.whatifs == SEATS or (arm.whatifs == 2 and (seat // 2 + rnd) % 2 == 0)


def prompt(problem, record, whatif):
    rows = "\n".join(" ".join(f"{v:.2f}" for v in (*p, t)) for p, t in zip(problem.fit_x[:12], problem.fit_y[:12]))
    text = ("Find a formula for w in terms of x, y and z.\n\nSome of the data (x y z w):\n" + rows +
            "\n\nYou may use + - * / **, sin, cos, exp, log, sqrt, tanh, abs, and at most 8 constants, c0 to c7. "
            "A program fits the constants to the data, so write c0, c1 and so on, not numbers. "
            "The true formula is short, two terms added together, so keep yours short.\n")
    if record:
        text += "\nBest formulas so far, with the share of the variation each leaves unexplained:\n"
        text += "\n".join(f"{100 * min(r[3], 9.99):.3g}%: {r[2]}" for r in record) + "\n"
    if whatif:
        text += ("\nThis is how things stood at an earlier point. What if you had gone a different way from here? "
                 "Propose one formula built differently from everything above.")
    else:
        text += "\nPropose one new formula that leaves less unexplained. You can improve on these or try something else."
    return text + " Reply with the formula only, on one line, with no explanation."


def opened(opening, task):
    """Stage L: the same frame around every opening text, and nothing at all without one."""
    return f"Read this before you start.\n\n{opening.strip()}\n\nNow the task.\n\n{task}" if opening else task


def play(ask, models, seed=SEED, formulas=FORMULAS, rounds=ROUNDS, mapper=map, log=print, only=None, after=None, blind=False, saved=(), openings=None, first=0):
    """Run every arm on every formula in step. Returns the teams, with everything they proposed.
    `saved` holds the proposals of rounds already finished, as the runner writes them, to pick up a run that was cut off."""
    problems = {i: make_problem(seed, i) for i in range(first, first + formulas)}
    teams = [Team(a, i) for a in (only or arms(models)) for i in problems]
    usable = {m: [0, 0] for m in models}
    cache = {}
    where = {(t.arm.name, t.problem): t for t in teams}
    for name, problem, rnd, seat, text, err, unseen in saved:
        where[name, problem].record.append((rnd, seat, text, err, unseen))
    done = max((r[2] for r in saved), default=0)
    for rnd in range(1, done + 1):
        for team in teams:
            top = team.best(rnd + 1)
            team.curve.append(digits(top[0][4]) if top else 0.0)
    for rnd in range(done + 1, rounds + 1):
        calls = {m: [] for m in models}
        for k, team in enumerate(teams):
            for seat, model in enumerate(team.arm.team):
                # crc32 of the arm's name, so a call's seed never depends on the order of the arms
                call_seed = [seed, zlib.crc32(team.arm.name.encode()), team.problem, rnd, seat]
                rng = np.random.default_rng(call_seed)
                whatif = is_whatif(team.arm, seat, rnd)
                before = int(rng.integers(1, rnd + 1)) if whatif else rnd
                record = team.best(before, None if team.arm.share else seat)
                calls[model].append((k, seat, opened(openings[team.arm.opening] if team.arm.opening else None, prompt(problems[team.problem], record, whatif)), int(rng.integers(2**31))))
        with ThreadPoolExecutor(len(models)) as pool:   # the models answer side by side
            jobs = {m: pool.submit(ask, m, [c[2] for c in cs], [c[3] for c in cs]) for m, cs in calls.items() if cs}
            replies = {m: j.result() for m, j in jobs.items()}
        found = []
        for m, texts in replies.items():
            for (k, seat, _, _), text in zip(calls[m], texts):
                formula = read_reply(text)
                usable[m][1] += 1
                if formula:
                    found.append((k, seat, m, formula))
        new = sorted({(teams[k].problem, f) for k, _, _, f in found} - cache.keys())
        cache.update(zip(new, mapper(fit, [(f, problems[p]) for p, f in new])))
        for k, seat, m, formula in found:
            got = cache[(teams[k].problem, formula)]
            if got:
                usable[m][0] += 1
                teams[k].record.append((rnd, seat, formula, *got))
        for team in teams:
            top = team.best(rnd + 1)
            team.curve.append(digits(top[0][4]) if top else 0.0)
        done = {}
        for team in teams:
            done.setdefault(team.arm.name, []).append(team.curve[-1])
        if blind:   # a rehearsal shows only the average over every team
            log(f"round {rnd}: all teams {np.mean([t.curve[-1] for t in teams]):.2f}, at the ceiling {np.mean([t.curve[-1] > 5.9 for t in teams]):.0%}")
        else:
            log(f"round {rnd}: " + "  ".join(f"{n} {np.mean(v):.2f}" for n, v in done.items()))
        if after:
            after(rnd, teams, usable)
    return teams, {m: a / max(b, 1) for m, (a, b) in usable.items()}


# ---------------------------------------------------------------- scoring against PREDICTIONS.md

def boot(values, seed=1, draws=10000):
    """Mean and 95% interval, resampling formulas."""
    values = np.asarray(values, float)
    picks = np.random.default_rng(seed).integers(0, len(values), (draws, len(values)))
    lo, hi = np.percentile(values[picks].mean(1), [2.5, 97.5])
    return [float(values.mean()), float(lo), float(hi)]


def leaver(curves, models, half_seed=2, late=False):
    """Criterion 2: both sides pick their best option on half the formulas and are scored on the other half.
    With `late`, options are still picked on final digits but scored on digits gained in the second half of the rounds."""
    last = {n: c[:, -1] for n, c in curves.items()}
    gain = {n: c[:, -1] - c[:, c.shape[1] // 2 - 1] for n, c in curves.items()} if late else last
    n = len(next(iter(last.values())))
    order = np.random.default_rng(half_seed).permutation(n)
    halves = [order[: n // 2], order[n // 2:]]
    mixed = [f"mixed|{w}|share" for w in (0, 2, 4)]
    solo = [f"{m}|{w}|share" for m in models for w in (0, 2, 4)]
    diff, other, picks = np.zeros(n), np.zeros(n), []
    for choose, score in (halves, halves[::-1]):
        a, b = (max(options, key=lambda o: last[o][choose].mean()) for options in (mixed, solo))
        diff[score], other[score] = gain[a][score] - gain[b][score], gain[b][score]
        picks.append([a, b])
    return diff, other, picks


def verdict(ci, base=None):
    mean, lo, _ = ci
    if base is None:
        return "holds" if lo > 0 else "lost" if mean <= 0 else "not shown"
    if lo > 0 and mean >= 0.10 * base:
        return "holds"
    return "lost" if mean <= 0 or mean < 0.05 * base else "not shown"


def score(curves, models):
    """`curves` maps an arm's name to a (formulas, rounds) array of digits."""
    solo = lambda w, how="share": np.mean([curves[f"{m}|{w}|{how}"] for m in models], 0)
    mixed = lambda w, how="share": curves[f"mixed|{w}|{how}"]
    lead = mixed(0) - solo(0)
    mid = lead.shape[1] // 2 - 1
    out = {"arms": {n: boot(c[:, -1]) for n, c in curves.items()}}
    base = float(solo(0)[:, -1].mean())
    c1 = boot(lead[:, -1])
    diff, other, picks = leaver(curves, models)
    c2, c3 = boot(diff), boot(lead[:, -1] - lead[:, mid])
    alone_too = "mixed|0|alone" in curves     # the rerun leaves these arms out
    if alone_too:
        share_mixed, share_solo = (mixed(0) - mixed(0, "alone"))[:, -1], (solo(0) - solo(0, "alone"))[:, -1]
        c4 = boot(share_mixed - share_solo)
    out["criteria"] = {
        "1 diversity beats copies": {"lead": c1, "copies": base, "ratio": c1[0] / base if base else None, "verdict": verdict(c1, base)},
        "2 the strongest loses by leaving": {"lead": c2, "leaver": float(other.mean()), "ratio": c2[0] / float(other.mean()) if other.mean() else None,
                                             "picked": picks, "verdict": verdict(c2, float(other.mean()))},
        "3 the lead grows": {"change": c3, "verdict": verdict(c3)},
    }
    if alone_too:
        out["criteria"]["4 the benefit is mutual"] = {"difference": c4, "mixed": boot(share_mixed), "copies": boot(share_solo), "verdict": verdict(c4)}
    extra_solo, extra_mixed = (solo(2) - solo(0))[:, -1], (mixed(2) - mixed(0))[:, -1]
    out["whatifs"] = {
        "mixed by share": {w: boot(mixed(w)[:, -1]) for w in (0, 2, 4)},
        "copies by share": {w: boot(solo(w)[:, -1]) for w in (0, 2, 4)},
        "half adds to mixed": boot(extra_mixed), "half adds to copies": boot(extra_solo),
        "half adds more to copies": boot(extra_solo - extra_mixed),
        "all adds to copies": boot((solo(4) - solo(0))[:, -1]), "all adds to mixed": boot((mixed(4) - mixed(0))[:, -1]),
    }
    if alone_too:
        alone = np.mean([curves[f"{t}|0|alone"][:, -1] for t in ("mixed", *models)], 0)
        shared = np.mean([curves[f"{t}|0|share"][:, -1] for t in ("mixed", *models)], 0)
        out["sharing beats alone"] = boot(shared - alone)
    late = leaver(curves, models, late=True)
    out["late learning against the leaver"] = {"difference": boot(late[0]), "leaver": float(late[1].mean())}
    means = {w: out["whatifs"]["mixed by share"][w][0] for w in (0, 2, 4)}
    out["predictions"] = {
        1: c1[0] > 0, 2: c1[0] >= 0.10 * base, 3: c2[0] > 0, 4: c3[0] > 0, 7: max(means, key=means.get) == 0,
        8: out["whatifs"]["half adds to copies"][0] > 0, 9: out["whatifs"]["half adds more to copies"][0] > 0,
        12: out["late learning against the leaver"]["difference"][0] > 0}
    if alone_too:
        out["predictions"].update({5: c4[0] > 0, 6: out["sharing beats alone"][0] > 0})
    out["lead by round"] = [boot(lead[:, r], draws=2000) for r in range(lead.shape[1])]
    return out


def curves_of(teams):
    out = {}
    for t in teams:
        out.setdefault(t.arm.name, {})[t.problem] = t.curve
    return {n: np.array([c[i] for i in sorted(c)]) for n, c in out.items()}


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "results/stage_j.json"
    saved = json.load(open(path))
    if "digits" in saved:    # the committed copy: digits at rounds 10 and 20
        curves = {n: np.array([d["round 10"], d["round 20"]]).T for n, d in saved["digits"].items()}
    else:                    # the runner's own output: every round
        curves = {n: np.array(c) for n, c in saved["curves"].items()}
    print(json.dumps(score(curves, list(saved["models"])), indent=1))
