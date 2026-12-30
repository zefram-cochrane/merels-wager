"""Checks on stage L that need no language model and no private text."""
import hashlib

import numpy as np
import pytest

from wager import openings_l as L
from wager.partners_j import Arm, opened, play

M = ["a", "b", "c", "d"]


def test_arm_names_differ_and_older_ones_are_unchanged():
    names = [a.name for a in L.arms(M)]
    assert len(names) == len(set(names)) == 1 + len(L.FINGERPRINTS) + 4 * len(L.COPIES) == 16
    assert Arm(tuple(M)).name == "mixed|0|share" and "mixed|0|share|agile" in names and "a|0|share|unrelated" in names


def test_no_opening_leaves_the_prompt_alone():
    assert opened(None, "task") == "task"
    assert opened("words\n", "task").endswith("task") and "words" in opened("words\n", "task")


def test_each_team_gets_its_own_opening():
    seen = []

    def ask(model, prompts, seeds):
        seen.extend(prompts)
        return ["c0*x"] * len(prompts)

    texts = {o: f"<<{o}>>" for o in L.FINGERPRINTS}
    play(ask, M, seed=1, formulas=2, rounds=2, only=L.arms(M), log=lambda s: None, openings=texts)
    each = 2 * 2 * 4      # formulas, rounds, seats
    count = {o: sum(t in p for p in seen) for o, t in texts.items()}
    assert len(seen) == 16 * each
    assert count == {o: each * (5 if o in L.COPIES else 1) for o in texts}


def test_an_opening_without_its_text_is_an_error():
    with pytest.raises((KeyError, TypeError)):
        play(lambda m, p, s: ["x"] * len(p), M, seed=1, formulas=1, rounds=1, only=[Arm(tuple(M), opening="agile")], log=lambda s: None, openings={})


def test_shuffles_keep_every_word_and_the_shape():
    text = "1. One\n\nfirst line here, now\nsecond\n\n2. Two\nthird line\n" * 5
    lines, words = L.shuffled(text, "lines"), L.shuffled(text, "words")
    assert sorted(lines.splitlines()) == sorted(text.splitlines()) and lines != text
    assert sorted(words.split()) == sorted(text.split()) and words != text
    shape = lambda t: [len(line.split()) for line in t.splitlines()]
    assert shape(words) == shape(text) and [n == 0 for n in shape(lines)] == [n == 0 for n in shape(text)]


def test_public_texts_match_their_fingerprints_and_a_wrong_private_one_is_refused(tmp_path):
    for n in L.FINGERPRINTS.keys() - L.PRIVATE:
        assert hashlib.sha256((L.HERE / f"{n}.txt").read_bytes()).hexdigest() == L.FINGERPRINTS[n]
    assert not any((L.HERE / f"{n}.txt").exists() for n in L.PRIVATE)
    (tmp_path / "x.txt").write_text("not it")
    with pytest.raises(ValueError):
        L.load(tmp_path / "x.txt")


def made_up(**lift):
    rng = np.random.default_rng(0)
    curves = {a.name: np.clip(rng.normal(1, .3, (512, 10)), 0, 6) for a in L.arms(M)}
    for o, by in lift.items():
        curves[f"mixed|0|share|{o}"] = curves[f"mixed|0|share|{o}"] + by
    return {k: c["verdict"] for k, c in L.score(curves, M)["criteria"].items()}


def test_scoring_finds_a_planted_effect_and_no_other():
    assert "holds" not in made_up().values()
    assert set(made_up(agile=0.5).values()) == {"holds"}


def test_the_agile_way_has_to_beat_both_rivals():
    assert made_up(agile=0.5, words=0.5)["1 its content helps"] == "lost"
    assert made_up(agile=0.5, gemini=0.5)["3 it beats short prompts"] == "lost"
    assert made_up(agile=0.5, lines=0.5)["1 its content helps"] == "holds"      # reported, not judged


def test_batches_join_into_the_same_formulas_as_one_run(tmp_path):
    import json
    from wager.partners_j import curves_of
    ask = lambda model, prompts, seeds: [["c0*x+c1*y", "c0*sin(c1*z)", "c0*x*y"][s % 3] for s in seeds]
    texts, only = {o: o for o in L.FINGERPRINTS}, L.arms(M)[:3]
    go = lambda first, n: curves_of(play(ask, M, seed=L.SEED, formulas=n, rounds=2, only=only, log=lambda s: None, openings=texts, first=first)[0])
    whole = go(0, 4)
    for k in (0, 1):
        json.dump({"rounds": L.ROUNDS, "fingerprints": L.FINGERPRINTS, "seed": L.SEED, "first": 2 * k, "models": M,
                   "curves": {n: c.tolist() for n, c in go(2 * k, 2).items()}}, open(tmp_path / f"b{k:02d}.json", "w"))
    got, models = L.joined(sorted(tmp_path.glob("b*.json")))
    assert models == M and all(np.allclose(got[n], whole[n]) for n in whole)
