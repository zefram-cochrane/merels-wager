import numpy as np
import pytest
from dataclasses import replace

from wager.experiments import all_conditions, learning_flow, learning_rate, plant
from wager.world import ALL_ON, Conditions, World, simulate

W = World()
PINK = np.zeros((50, W.n), dtype=bool)


def test_same_seed_same_result():
    a = simulate(W, ALL_ON, plant(50, W.n, 4, 1), 5)
    b = simulate(W, ALL_ON, plant(50, W.n, 4, 1), 5)
    assert np.array_equal(a["throughput"], b["throughput"])


@pytest.mark.parametrize("cond", list(all_conditions()))
def test_rewards_add_up_to_what_was_produced(cond):
    r = simulate(W, cond, plant(50, W.n, 4, 1), 5)
    assert np.allclose(r["cum_reward"].sum(axis=1), r["total_output"].sum(axis=1))


def test_bond_only_moves_reward_around():
    r = simulate(replace(W, bond=0.25), ALL_ON, plant(50, W.n, 4, 1), 5)
    assert np.allclose(r["cum_reward"].sum(axis=1), r["total_output"].sum(axis=1))


def test_pink_org_clears_debt_and_black_org_drowns():
    pink = simulate(W, ALL_ON, PINK, 5)
    black = simulate(W, ALL_ON, ~PINK, 5)
    assert pink["debt"][:, -1].mean() < 1
    assert black["debt"][:, -1].mean() > 5 * W.debt0
    assert pink["throughput"][:, -1].mean() > 5 * black["throughput"][:, -1].mean()


def test_all_pink_orgs_have_nothing_to_catch():
    r = simulate(W, ALL_ON, PINK, 5)
    assert r["shaded"].sum() == 0 and r["caught"].sum() == 0


def test_no_testing_means_no_checking_effort_and_nothing_caught():
    r = simulate(W, Conditions(testing=False), plant(50, W.n, 4, 1), 5)
    assert r["verify_effort"].sum() == 0 and r["caught"].sum() == 0


def test_reward_model_is_irrelevant_when_everyone_is_pink_and_equal():
    a = simulate(W, ALL_ON, PINK, 5)
    b = simulate(W, Conditions(shared_reward=False), PINK, 5)
    assert np.allclose(a["throughput"], b["throughput"])


def test_persistent_black_hats_lose_access_to_the_store():
    hats = PINK.copy(); hats[:, 3] = True
    r = simulate(W, ALL_ON, hats, 5)
    assert np.nanmean(r["first_excluded"][:, 3]) < 4
    reset = simulate(W, Conditions(long_term=False), hats, 5)
    assert r["final_skill"][:, 3].mean() < 0.8 * reset["final_skill"][:, 3].mean()


def test_black_controller_is_never_caught_and_skims():
    hats = PINK.copy(); hats[:, 0] = True
    r = simulate(W, Conditions(spread=False), hats, 5)
    assert r["caught"].sum() == 0
    assert r["cum_reward"][:, 0].mean() > 2 * r["cum_reward"][:, 1:].mean()


def test_hats_only_change_when_drift_is_on():
    hats = plant(50, W.n, 6, 1)
    assert np.array_equal(simulate(W, ALL_ON, hats, 5)["final_black"], hats)
    assert not np.array_equal(simulate(W, ALL_ON, hats, 5, drift=True, turns=40)["final_black"], hats)


def test_learning_measures_on_known_curves():
    t = np.arange(20.0)
    assert np.allclose(learning_flow((t ** 2)[None, :]), 2.0)
    assert np.allclose(learning_rate(np.exp(0.07 * t)[None, :]), 0.07)
