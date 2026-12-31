"""Checks on stage J that need no language model."""
import numpy as np
import pytest

from wager.partners_j import (Arm, Problem, Team, Unusable, arms, compile_formula, curves_of, digits, fit, is_whatif,
                              make_problem, overlap, play, prompt, read_reply, score, shape, straight, verdict)

M = ["a", "b", "c", "d"]


def test_problems_repeat_and_differ():
    p, q, r = make_problem(1, 0), make_problem(1, 0), make_problem(1, 1)
    assert p.truth == q.truth and np.array_equal(p.fit_y, q.fit_y) and p.truth != r.truth
    assert all(np.isfinite(make_problem(1, i).test_y).all() for i in range(40))


def test_the_truth_scores_the_ceiling_and_a_constant_scores_nothing():
    p = make_problem(1, 3)
    assert digits(fit((p.truth, p))[1]) == 6
    assert digits(fit(("c0+0*x", p))[1]) < 0.1


def test_constants_are_fitted():
    x = np.random.default_rng(0).uniform(-2, 2, (264, 3))
    y = 2.5 * x[:, 0] - 0.7 * x[:, 1] ** 2 + 1
    err, unseen = fit(("c0*x+c1*y**2+c2", Problem("", x[:64], y[:64], x[64:], y[64:])))
    assert unseen < 1e-12


@pytest.mark.parametrize("bad", ["__import__('os')", "x.real", "x if y else z", "open(x)", "lambda: x", "x[0]", "q+x", "c20*x", "+".join(f"c{i}*x" for i in range(9)), "", "x" * 500])
def test_only_formulas_are_read(bad):
    with pytest.raises(Unusable):
        compile_formula(bad)


def test_replies_are_tidied():
    assert read_reply("<think>hm x+y</think>\nw = c0*x + c1*y^2.") == "c0*x+c1*y**2"
    assert read_reply("Here is my idea:\n`c0*np.sin(c1*x)`") == "c0*sin(c1*x)"
    assert read_reply("c0*x + c1*tanh(z) = w") == "c0*x+c1*tanh(z)"
    assert read_reply("c0*sin(x)+c3   leaves 5.6%   (fitted: (0.6)*sin(x))") == "c0*sin(x)+c3"
    assert read_reply("1. w = c0*exp(-c1*x) + c2, where c0=1.0, c1=0.2") == "c0*exp(-c1*x)+c2"
    assert read_reply("I cannot do that") is None and read_reply("c0") is None


def test_same_budget_everywhere():
    everyone = arms(M)
    assert len(everyone) == 20 and len({a.name for a in everyone}) == 20
    assert all(len(a.team) == 4 for a in everyone)
    half = Arm(tuple(M), 2)
    assert all(sum(is_whatif(half, s, r) for s in range(4)) == 2 for r in range(1, 21))
    assert all(sum(is_whatif(half, s, r) for r in range(1, 21)) == 10 for s in range(4))


def test_a_whatif_sees_only_the_past_and_loners_only_their_own():
    t = Team(Arm(tuple(M)), 0, record=[(1, 0, "x", .5, .5), (2, 1, "y", .1, .1), (3, 0, "z", .2, .2)])
    assert [r[2] for r in t.best(4)] == ["y", "z", "x"]
    assert [r[2] for r in t.best(2)] == ["x"]
    assert [r[2] for r in t.best(4, seat=0)] == ["z", "x"]


def test_same_prompt_for_every_model():
    p = make_problem(1, 0)
    assert p.truth not in prompt(p, [], False)
    assert "earlier point" in prompt(p, [], True) and "earlier point" not in prompt(p, [], False)


def fake(ideas):
    """Models that each know one kind of term, and add it to the best formula they are shown."""
    def ask(model, prompts, seeds):
        out = []
        for p, s in zip(prompts, seeds):
            best = [l.split("%: ")[1] for l in p.splitlines() if "%: " in l][:1]
            i = 0 if not best else best[0].count("c")
            out.append((best[0] + "+" if best and i < 7 else "") + ideas[model].replace("C", f"c{i if i < 7 else 0}"))
        return out
    return ask


def test_a_run_repeats_and_a_team_never_forgets():
    ideas = {"a": "C*x*y", "b": "C*sin(x)", "c": "C*z**2", "d": "C*x"}
    one, usable = play(fake(ideas), M, seed=5, formulas=2, rounds=3, log=lambda s: None)
    two, _ = play(fake(ideas), M, seed=5, formulas=2, rounds=3, log=lambda s: None)
    assert [t.curve for t in one] == [t.curve for t in two] and min(usable.values()) == 1
    for t in one:
        fits = [min(r[3] for r in t.record if r[0] <= k) for k in (1, 2, 3)]
        assert fits == sorted(fits, reverse=True)


def test_scoring_finds_a_planted_lead_and_no_lead():
    rng = np.random.default_rng(0)
    def world(gain):
        ramp, hard = np.linspace(0, 1, 20), rng.normal(0, .3, (64, 1))
        def arm(top): return hard + 2 * ramp + top * ramp + rng.normal(0, .05, (64, 20))
        c = {a.name: arm(gain if a.name.startswith("mixed") and a.share else 0) for a in arms(M)}
        return score(c, M)["criteria"]
    assert [v["verdict"] for v in world(1.0).values()] == ["holds"] * 4
    assert "holds" not in [v["verdict"] for v in world(0.0).values()]


def test_verdicts_follow_the_rules():
    assert verdict([.3, .1, .5], 2) == "holds" and verdict([.15, .1, .2], 2) == "not shown"
    assert verdict([.05, .01, .1], 2) == "lost" and verdict([.3, -.1, .7], 2) == "not shown"
    assert verdict([-.1, -.2, 0]) == "lost" and verdict([.1, -.1, .3]) == "not shown"


def test_overlap_counts_structures_not_spelling():
    assert shape("c0*x+c1*sin(c2*y)") == shape("sin(c0*y)*c3-c1*x") != shape("c0*x+c1*cos(c2*y)")
    assert shape("x**2") != shape("x**3") and shape("x/y") != shape("y/x")
    rows = [["m", 0, 1, 0, "c0*x"], ["m", 0, 1, 1, "x*c1"], ["m", 0, 1, 2, "c0*y"], ["m", 0, 2, 0, "c0*x"], ["m", 0, 2, 1, "c0*z"]]
    got = overlap(rows)["m"]
    assert got["same round"][0] == 1 / 4 and got["tried before"][0] == 1 / 5


def test_straight_constants_are_found():
    assert straight("c0+c1*x-c2*sin(c3*y)/3") == {"c0", "c1", "c2"}
    assert len(straight("c0*(c1*x+c2*y)")) == 2 and straight("c0*x/c1") == {"c0"} and straight("c0*x+c0") == set()


def test_scoring_works_without_the_loners():
    rng = np.random.default_rng(0)
    c = {a.name: rng.normal(1 + a.name.startswith("mixed"), .1, (64, 20)) for a in arms(M) if a.share}
    got = score(c, M)
    assert len(c) == 15 and len(got["criteria"]) == 3 and 5 not in got["predictions"]
    assert got["criteria"]["2 the strongest loses by leaving"]["verdict"] == "holds"


def test_a_run_cut_off_picks_up_where_it_was():
    ideas = {"a": "C*x*y", "b": "C*sin(x)", "c": "C*z**2", "d": "C*x"}
    kw = dict(seed=5, formulas=2, log=lambda s: None)
    whole, _ = play(fake(ideas), M, rounds=4, **kw)
    part, _ = play(fake(ideas), M, rounds=2, **kw)
    saved = [[t.arm.name, t.problem, *r] for t in part for r in t.record]
    rest, _ = play(fake(ideas), M, rounds=4, saved=saved, **kw)
    assert [t.curve for t in rest] == [t.curve for t in whole]
    assert [sorted(t.record) for t in rest] == [sorted(t.record) for t in whole]
