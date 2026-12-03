import numpy as np
import pytest
from dataclasses import replace

from wager.experiments import all_conditions, learning_flow, learning_rate, plant
from wager.world import ALL_ON, Conditions, RewardModel, World, simulate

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


STACK = RewardModel("stack", bonus_share=0.3)


@pytest.mark.parametrize("rm", [
    RewardModel(), STACK, replace(STACK, minigame_share=0.5), replace(STACK, rollover=False),
    replace(STACK, team_weight=0.2), replace(STACK, schedule=(0, 0, 0, 1), threshold=0.95),
])
def test_every_reward_model_pays_out_exactly_what_was_produced(rm):
    r = simulate(replace(W, reward=rm), ALL_ON, plant(50, W.n, 4, 1), 5, turns=40)
    assert np.all(r["retained"] >= -1e-9)
    assert np.allclose(r["cum_reward"].sum(axis=1) + r["retained"], r["total_output"].sum(axis=1))


def test_one_throughput_number_pays_everyone_the_same():
    r = simulate(replace(W, reward=RewardModel()), ALL_ON, plant(50, W.n, 4, 1), 5)
    assert np.allclose(r["cum_reward"], r["cum_reward"][:, :1])


def test_stack_schedule_back_loads_the_bonus():
    easy = replace(STACK, threshold=0.0, plan_growth=-0.5)     # plan always beaten
    w = replace(W, reward=easy)
    one = simulate(w, ALL_ON, PINK, 5, turns=5)
    year = simulate(w, ALL_ON, PINK, 5, turns=20)
    # after one quarter only a tenth of the reserve so far has been released
    assert np.allclose(one["retained"], 0.9 * 0.3 * one["total_output"].sum(axis=1))
    assert np.allclose(year["retained"], 0.0)


def test_missed_plan_keeps_the_bonus():
    hard = replace(STACK, plan_growth=1.0)
    r = simulate(replace(W, reward=hard), ALL_ON, PINK, 5)
    assert np.allclose(r["retained"], 0.3 * r["total_output"].sum(axis=1))


from wager.world import CARTEL, FREERIDER, OPEN, PATIENT


def lone(kind, seat=3):
    hats = np.zeros((50, W.n), dtype=int); hats[:, seat] = kind
    return hats


def test_bool_hats_mean_open_black_hats():
    a = simulate(W, ALL_ON, plant(50, W.n, 4, 1), 5)
    b = simulate(W, ALL_ON, plant(50, W.n, 4, 1) * OPEN, 5)
    assert np.array_equal(a["cum_reward"], b["cum_reward"])


def test_free_rider_tells_no_lies_so_is_never_caught_or_shut_out():
    r = simulate(W, ALL_ON, lone(FREERIDER), 5)
    assert r["shaded"].sum() == 0 and r["caught"].sum() == 0
    assert np.isnan(r["first_excluded"][:, 3]).all()


def test_free_rider_is_shut_out_when_treaty_breach_costs_trust():
    r = simulate(replace(W, treaty_counts=True), ALL_ON, lone(FREERIDER), 5)
    assert (~np.isnan(r["first_excluded"][:, 3])).all()


def test_patient_black_hat_behaves_first_then_lies():
    early = simulate(W, ALL_ON, lone(PATIENT), 5, turns=W.patience)
    later = simulate(W, ALL_ON, lone(PATIENT), 5, turns=20)
    assert early["shaded"].sum() == 0
    assert later["shaded"].sum() > 0 and later["caught"].sum() > 0


def test_cartel_members_learn_from_each_other():
    hats = np.zeros((200, W.n), dtype=int); hats[:, :4] = CARTEL
    solo = np.zeros((200, W.n), dtype=int); solo[:, :4] = OPEN
    a = simulate(W, ALL_ON, hats, 5); b = simulate(W, ALL_ON, solo, 5)
    assert a["final_skill"][:, :4].mean() > b["final_skill"][:, :4].mean()


def test_innovation_bonus_pays_sharers_and_still_adds_up():
    w = replace(W, p_learning_practice=0.25, reward=RewardModel(innovation_share=0.1))
    hats = np.zeros((200, W.n), dtype=int); hats[:, :4] = FREERIDER
    r = simulate(w, ALL_ON, hats, 5)
    assert np.allclose(r["cum_reward"].sum(axis=1), r["total_output"].sum(axis=1))
    assert r["cum_reward"][:, 4:].mean() > r["cum_reward"][:, :4].mean()   # free-riders earn no credit


def test_learning_practices_speed_up_learning():
    plain = simulate(W, ALL_ON, PINK, 5, turns=40)
    fast = simulate(replace(W, p_learning_practice=0.25), ALL_ON, PINK, 5, turns=40)
    assert not np.allclose(plain["mean_skill"], fast["mean_skill"])
