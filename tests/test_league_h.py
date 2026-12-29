"""Stage H: the checks that PREDICTIONS.md asks for before anyone reads a result."""
import json
from pathlib import Path

import numpy as np
import pytest

from wager.experiments import gap, plant, premium
from wager.league_h import League, ORGS, play
from wager.world import ALL_ON, OPEN, World, simulate

OLD = json.loads((Path(__file__).parent.parent / "results/results.json").read_text())
ON = OLD["results"][ALL_ON.label()]


def test_no_competition_is_stage_0():
    """Check 1: the league's hook, doing nothing, gives stage 0's published share."""
    w, seed = World(), OLD["seed"]
    idle = League(w, 0.0, 20, "learning flow", True, 0.0, OPEN, seed)
    run = simulate(w, ALL_ON, plant(1000, 12, 6, seed + 6), seed, drift=True, turns=60, on_turn=idle)
    assert run["pink_share"][:, -1].mean() == pytest.approx(ON["drift"]["from_half"]["final_pink"], abs=1e-12)


def test_engine_reproduces_stage_0_gap_and_premium():
    """Check 2."""
    g, p = gap(World(), ALL_ON, OLD["runs"], OLD["seed"]), premium(World(), ALL_ON, OLD["runs"], OLD["seed"])
    assert g["black_4"]["learning_flow_gap"] == pytest.approx(ON["gap"]["black_4"]["learning_flow_gap"], abs=1e-12)
    assert p["reward_premium"] == pytest.approx(ON["premium"]["reward_premium"], abs=1e-12)


def test_all_honest_stays_honest():
    """Check 3."""
    for carry in (True, False):
        assert (play(black=0, newcomers=0.0, leagues=5, turns=80, carry=carry) == 1).all()


def test_copy_equals_parent():
    """Check 4, and the right orgs are picked."""
    w = World()
    seen = []

    class Spy(League):
        def __call__(self, t, s):
            before = {k: v.copy() for k, v in s.items() if k not in ("recent", "throughput")}
            thr = np.array(s["throughput"][-self.round:])
            super().__call__(t, s)
            if (t + 1) % self.round == 0:
                for k, v in before.items():
                    assert (s[k][self.lost] == v[self.won]).all()
                    kept = np.setdiff1d(np.arange(len(v)), self.lost)
                    assert (s[k][kept] == v[kept]).all()
                assert (self.lost // ORGS == self.won // ORGS).all()
                slope = np.polyfit(np.arange(self.round), np.log(thr), 1)[0].reshape(-1, ORGS)
                lost = np.zeros(slope.size, bool); lost[self.lost] = True
                won = np.zeros(slope.size, bool); won[self.won] = True
                assert (np.where(lost.reshape(slope.shape), slope, -np.inf).max(1)
                        <= np.where(lost.reshape(slope.shape), np.inf, slope).min(1) + 1e-9).all()
                assert (np.where(won.reshape(slope.shape), slope, np.inf).min(1)
                        >= np.where(won.reshape(slope.shape), -np.inf, slope).max(1) - 1e-9).all()
                seen.append(t)

    spy = Spy(w, 0.2, 10, "learning flow", True, 0.0, OPEN, 3)
    simulate(w, ALL_ON, plant(4 * ORGS, 12, 6, 3) * OPEN, 3, drift=True, turns=40, on_turn=spy)
    assert seen == [9, 19, 29, 39]


def test_run_again_starts_fresh():
    w = World()
    lg = League(w, 0.1, 10, "learning flow", False, 0.0, OPEN, 3)

    def hook(t, s):
        lg(t, s)
        if (t + 1) % 10 == 0:
            assert (s["skill"] == 1).all() and (s["debt"] == w.debt0).all() and (s["trust_pub"] == 1).all()

    simulate(w, ALL_ON, plant(2 * ORGS, 12, 6, 3) * OPEN, 3, drift=True, turns=30, on_turn=hook)


def test_newcomer_rate_and_mix():
    """In a league that never copies, seats turn over at the stated rate, half to black hats."""
    from dataclasses import replace
    share = play(black=0, share=0.0, newcomers=0.3, leagues=50, turns=21,
                 world=replace(World(), imitation_rate=0.0))
    assert share[:, -1].mean() == pytest.approx(0.5 + 0.5 * (1 - 0.3 / 20) ** 20, abs=0.01)
