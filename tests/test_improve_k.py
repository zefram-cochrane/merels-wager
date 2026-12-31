"""Checks on stage K that need no language model."""
import numpy as np

from wager.improve_k import Line, cut, lesson, lessons, lines, run, score, session, variety
from wager.partners_j import Arm, Team, make_problem

M = ["a", "b", "c", "d"]
IDEA = {"a": "x", "b": "y", "c": "z", "d": "x*y"}


def team(rows):
    return Team(Arm(tuple(M), 2), 0, record=rows)


def test_who_plays():
    who = lines(M)
    assert len(who) == 11 and sum(x.twin for x in who) == 5 and [x.name for x in who if x.private] == ["private"]
    assert all(len(x.seats) == 4 for x in who)


def test_cuts_are_measured_against_the_best_before_the_round():
    t = team([(1, 0, "x", .1, .1, "p"), (1, 1, "y", .01, .01, "p"), (2, 0, "z", .001, .001, "p"), (2, 1, "x*y", .5, .5, "p")])
    assert np.allclose(cut(t), [1, 2, 1, np.log10(.01 / .5)])


def test_lessons_pick_success_or_chance_and_always_the_same_number():
    t = team([(1, 0, "x", .1, .1, "p1"), (1, 1, "y", .01, .01, "p2"), (2, 0, "x*z", .5, .5, "p3"), (2, 0, "x", .1, .1, "p4")])
    rng = np.random.default_rng(0)
    best = lesson([t], "best", rng, size=6)
    assert len(best) == 6 and best[0] == ("p2", "y") and "x*z" not in {f for _, f in best}
    assert {f for _, f in lesson([t], "random", rng, size=6)} == {"x", "y", "x*z"}
    assert {f for _, f in lesson([t], "best", rng, size=2, seat=0)} == {"x"}


def test_pooled_lessons_are_shared_and_private_ones_are_not():
    t = team([(1, s, f, .1, .1, "p") for s, f in enumerate(IDEA.values())])
    pooled = lessons(Line("mixed", tuple(M)), [t], [1])
    private = lessons(Line("private", tuple(M), private=True), [t], [1])
    assert len({id(v) for v in pooled.values()}) == 1
    assert [{f for _, f in private[m]} for m in M] == [{f} for f in IDEA.values()]


def test_variety():
    assert variety(team([(1, 0, "c0*x", 1, 1, ""), (1, 1, "x*c1", 1, 1, ""), (2, 0, "y", 1, 1, ""), (2, 1, "z", 1, 1, "")])) == .5


def test_a_run_uses_retrained_models_and_repeats():
    seen, taught = [], []

    def ask(maker, models, prompts, seeds):
        seen.append(set(models))
        assert all(m == maker or f"_{maker}_" in m for m in models)
        return [f"c0*{IDEA[maker]}+c1*{'xyz'[s % 3]}" for s in seeds]

    def teach(jobs, generation):
        taught.append(jobs)
        assert all(len(j[4]) == 128 for j in jobs)

    small = dict(exams=3, exam=3, exam_rounds=2, hunt=3, hunt_rounds=2, log=lambda s: None)
    one = run(ask, teach, M, **small)
    first = [[j[:4] for j in jobs] for jobs in taught]
    assert [len(j) for j in taught] == [20, 20]                      # 4+4 for teams, 4+4 for twins, 4 for private
    assert all(j[2] == j[1] for j in taught[0]) and all(j[2] == f"r0_{j[0]}_{j[1]}_1" for j in taught[1])
    assert any("r0_mixed_a_2" in s for s in seen)
    taught.clear()
    assert run(ask, teach, M, **small) == one and [[j[:4] for j in jobs] for jobs in taught] == first
    assert one["mixed"]["digits"][0] == one["mixed-twin"]["digits"][0] == one["private"]["digits"][0]


def test_a_run_cut_off_picks_up_where_it_was():
    ask = lambda maker, models, prompts, seeds: [f"c0*{IDEA[maker]}+c1*{'xyz'[s % 3]}" for s in seeds]
    small = dict(exams=3, exam=2, exam_rounds=2, hunt=2, hunt_rounds=2, log=lambda s: None)
    store, first, again = {}, [], []
    keep = lambda label, teams: store.__setitem__(label, [[n, t.problem, *r] for n, g in teams.items() for t in g for r in t.record])
    whole = run(ask, lambda jobs, g: first.append(jobs), M, keep=keep, **small)
    assert list(store) == ["r0_exam0", "r0_hunt0", "r0_exam1", "r0_hunt1", "r0_exam2"]
    for label in list(store)[3:]:
        del store[label]
    assert run(ask, lambda jobs, g: again.append(jobs), M, held=store.get, **small) == whole and again == first


def world(mixed, copies, twin=0.0, variety_left=0.9):
    rng = np.random.default_rng(3)
    out = []
    for _ in range(3):
        r = {}
        for x in lines(M):
            path = twin * np.arange(4) if x.twin else np.array(mixed if len(set(x.seats)) > 1 else copies, float)
            v = np.linspace(.9, .8 + .1 * variety_left, 4) if len(set(x.seats)) > 1 else np.full(4, .8)
            hard = rng.normal(1, .3, 48)
            r[x.name] = {"digits": [(hard + p + rng.normal(0, .05, 48)).tolist() for p in path],
                         "variety": [(k + rng.normal(0, .01, 48)).tolist() for k in v]}
        out.append(r)
    return score(out, M)


def test_scoring_finds_planted_worlds():
    good = world([0, .2, .5, 1.0], [0, .1, .2, .3])
    assert good["learning from success"]["verdict"] == "holds"
    assert [c["verdict"] for c in good["criteria"].values()] == ["holds"] * 4
    bad = world([0, .3, .4, .45], [0, .3, .6, .9], variety_left=.2)
    assert [c["verdict"] for c in bad["criteria"].values()] == ["lost"] * 4
    flat = world([0, 0, 0, 0], [0, 0, 0, 0])
    assert [c["verdict"] for k, c in flat["criteria"].items() if k[0] in "14"] == ["no answer"] * 2
