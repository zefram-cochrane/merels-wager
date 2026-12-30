"""Checks on stage L that need no language model and no private text."""
import hashlib

import numpy as np
import pytest

from wager import openings_l as L
from wager.partners_j import Arm, opened, play

M = ["a", "b", "c", "d"]


def test_arm_names_differ_and_older_ones_are_unchanged():
    names = [a.name for a in L.arms(M)]
    assert len(names) == len(set(names)) == 5 * (1 + len(L.FINGERPRINTS))
    assert Arm(tuple(M)).name == "mixed|0|share"


def test_no_opening_leaves_the_prompt_alone():
    assert opened(None, "task") == "task"
    assert opened("words\n", "task").endswith("task") and "words" in opened("words\n", "task")


def test_each_team_gets_its_own_opening():
    seen = []

    def ask(model, prompts, seeds):
        seen.extend(prompts)
        return ["c0*x"] * len(prompts)

    texts = {"agile": "AAA", "plain": "PPP", "unrelated": "UUU", "gnl": "GGG"}
    play(ask, M, seed=1, formulas=2, rounds=2, only=L.arms(M, tuple(texts)), log=lambda s: None, openings=texts)
    each = 5 * 2 * 2 * 4
    assert len(seen) == (1 + len(texts)) * each and all(sum(t in p for p in seen) == each for t in texts.values())


def test_an_opening_without_its_text_is_an_error():
    with pytest.raises((KeyError, TypeError)):
        play(lambda m, p, s: ["x"] * len(p), M, seed=1, formulas=1, rounds=1, only=[Arm(tuple(M), opening="agile")], log=lambda s: None, openings={})


def test_public_texts_match_their_fingerprints_and_a_wrong_private_one_is_refused(tmp_path):
    for n in L.FINGERPRINTS.keys() - L.PRIVATE:
        assert hashlib.sha256((L.HERE / f"{n}.txt").read_bytes()).hexdigest() == L.FINGERPRINTS[n]
    assert not any((L.HERE / f"{n}.txt").exists() for n in L.PRIVATE)
    (tmp_path / "x.txt").write_text("not it")
    with pytest.raises(ValueError):
        L.load({"agile": tmp_path / "x.txt"})


def test_scoring_finds_a_planted_effect_and_no_other():
    rng = np.random.default_rng(0)
    curves = {a.name: np.clip(rng.normal(1, .3, (256, 10)), 0, 6) for a in L.arms(M)}
    flat = L.score(curves, M)["criteria"]
    assert all(c["verdict"] != "holds" for c in flat.values())
    curves["mixed|0|share|agile"] = curves["mixed|0|share|agile"] + 0.5
    assert all(c["verdict"] == "holds" for c in L.score(curves, M)["criteria"].values())
