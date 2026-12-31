"""Stage I: the checks that PREDICTIONS.md asks for before anyone reads a result."""
import json
from pathlib import Path

import numpy as np
import pytest

from wager.league_h import ORGS
from wager.money_i import CURRENCIES, Purse, named, play

RESULTS = Path(__file__).parent.parent / "results"


def feed(currency, growth=0.08, stake=0.0, spend=0.0, turns=30, seed=1):
    rng = np.random.default_rng(seed)
    purse, paid = Purse(currency, stake, spend), []
    for t in range(turns):
        reward = rng.random((3 * ORGS, 12)) * (1 + growth) ** t
        if growth == 0:                                 # the same league output every turn
            by_league = reward.reshape(3, -1).sum(axis=1)
            reward = reward / np.repeat(by_league, ORGS)[:, None]
        purse(reward, rng.random(reward.shape) < 0.1, reward.sum(axis=1))
        paid.append(purse.paid)
    return purse, np.array(paid)


def test_baseline_is_stage_h():
    """Check 1."""
    old = json.loads((RESULTS / "stage_h.json").read_text())["grid"]
    for key, kw in (("market | learning flow | 0.10 | 20", {}), ("start 8/12 | headline", dict(black=4))):
        assert named(("x", kw))[1]["honest"] == pytest.approx(old[key]["honest"], abs=1e-12)


def test_no_growth_makes_fixed_supply_stable():
    """Check 2."""
    a, b = feed("fixed supply", growth=0)[0].savings, feed("stable prices", growth=0)[0].savings
    np.testing.assert_allclose(a, b, rtol=1e-12)


def test_fixed_supply_pays_out_the_same_coins():
    """Check 3; and prices do what each currency says."""
    paid = feed("fixed supply")[1].reshape(30, 3, -1).sum(axis=2)
    np.testing.assert_allclose(paid, 1.0, rtol=1e-12)
    assert feed("stable prices")[0].price(np.ones(3 * ORGS))[0] == 1
    assert feed("inflating")[0].price(np.ones(3 * ORGS))[0] == pytest.approx(1.05 ** 30)


def test_stake_moves_savings_and_never_makes_them():
    """Check 4; and it falls on the one who was caught."""
    for c in CURRENCIES:
        purse, paid = feed(c, stake=0.1)
        np.testing.assert_allclose(purse.savings.sum(axis=1), paid.sum(axis=(0, 2)), rtol=1e-12)
    purse = Purse("stable prices", stake=0.1)
    caught = np.zeros((ORGS, 12), bool); caught[:, 0] = True
    s = purse(np.ones((ORGS, 12)), caught, np.full(ORGS, 12.0))
    assert s[0, 0] == pytest.approx(0.9 + 0.1 / 12) and s[0, 1] == pytest.approx(1 + 0.1 / 12)


def test_all_honest_league_stays_honest_apart_from_newcomers():
    for c in CURRENCIES:
        assert play(money=c, stake=0.1, black=0, leagues=5, turns=60)[:, -1].mean() > 0.8
