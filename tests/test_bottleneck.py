import numpy as np
from dataclasses import replace

from wager.bottleneck import POLICIES, Bottleneck, run, water_fill

W = Bottleneck()


def test_water_fill_raises_the_lowest_to_a_common_level():
    cap = np.array([[3.0, 1.0, 5.0, 2.0, 8.0]])
    gain = water_fill(cap, np.array([3.0]))
    assert np.allclose(gain, [[0, 2, 0, 1, 0]])
    assert np.allclose(water_fill(cap, np.array([100.0])).sum(), 100.0)


def test_same_seed_same_world():
    a = run(W, "isolated", 20, 4); b = run(W, "isolated", 20, 4)
    assert np.array_equal(a["throughput"], b["throughput"])


def test_reference_points_are_ordered_in_every_regime():
    for rate in (0.01, 0.05, 0.15):
        for coupling in (0.0, 0.25, 0.5):
            w = replace(W, shock_rate=rate, coupling=coupling)
            thr = {p: run(w, p, 200, 4)["throughput"][:, 20:].mean() for p in POLICIES}
            assert thr["oracle"] > 1.05 * max(v for p, v in thr.items() if p != "oracle")
            assert thr["sees only"] > thr["isolated"]
            assert thr["shares only"] > thr["isolated"]
            assert thr["coordinates only"] >= thr["isolated"]


def test_every_agent_reads_only_its_own_constraints():
    for own in (1, 2):
        w = replace(W, owned_per_agent=own)
        assert (w.owned().sum(axis=1) == own).all()
        assert w.owned().reshape(w.streams, w.team, w.constraints).any(axis=1).all()   # all covered


def test_no_shocks_and_no_new_practices_means_a_steady_world():
    r = run(replace(W, shock_rate=0.0, practices=0), "oracle", 20, 4)
    assert not r["shock"].any()
    assert np.allclose(r["throughput"][:, -1], r["throughput"][:, -2], rtol=0.01)


def test_turbulence_costs_everyone_and_coupling_costs_the_uncoordinated():
    base = run(W, "oracle", 300, 4)["throughput"].mean()
    assert run(replace(W, shock_rate=0.15), "oracle", 300, 4)["throughput"].mean() < base
    assert np.isclose(run(replace(W, coupling=0.5), "oracle", 300, 4)["throughput"].mean(), base)
    loose = run(replace(W, coupling=0.0), "sees only", 300, 4)
    tight = run(replace(W, coupling=0.5), "sees only", 300, 4)
    assert tight["throughput"].mean() < loose["throughput"].mean()
    assert loose["clashes"].sum() == 0 and tight["clashes"].sum() > 0


def test_a_practice_stays_with_its_finder_unless_shared():
    alone = run(W, "isolated", 100, 4)["skill"][:, -1].mean()
    shared = run(W, "shares only", 100, 4)["skill"][:, -1].mean()
    assert 1.0 < alone < shared


# ---- architectures ----
from wager.architectures import NATIVE, Engine, arms, compare, meeting_hours, run_arm, summary


def test_engine_full_knowledge_matches_the_world_reference():
    a = summary(run_arm(W, arms(W)["Full knowledge"], 300, 4))["throughput"]
    b = run(W, "oracle", 300, 4)["throughput"][:, 10:].mean()
    assert abs(a / b - 1) < 0.01


def test_every_arm_sits_between_the_floor_and_full_knowledge_and_pays_for_its_meetings():
    r = compare(W, 150, 4)
    for n in NATIVE:
        assert r["No communication"]["share"] < r[n]["share"] < 1.0
        assert abs(r[n]["meeting_share"] - (meeting_hours(W, arms(W)[n]) + 0.25 * arms(W)[n].book) / 8) < 0.01
    assert r["No communication"]["meeting_share"] == 0 and r["No communication"]["coordinated"] < 0.01


def test_same_seed_same_result_and_the_world_draws_do_not_depend_on_the_arm():
    A = arms(W)
    a = run_arm(W, A["Camelot 2.0"], 30, 4); b = run_arm(W, A["Camelot 2.0"], 30, 4)
    assert np.array_equal(a["throughput"], b["throughput"])
    quiet = replace(W, shock_rate=0.0, practices=0, coupling=0.0, read_noise=0.0)
    x = run_arm(quiet, A["Open book only"], 30, 4)["throughput"]
    y = run_arm(quiet, A["Full knowledge"], 30, 4)["throughput"]
    assert np.allclose(x[:, -1], y[:, -1] * (1 - 0.25 / 8), rtol=0.02)   # the book costs only its reading time


def test_meetings_spread_practices_and_coordination_and_cost_hours():
    A = arms(W)
    none = summary(run_arm(W, A["No communication"], 100, 4)); cam = summary(run_arm(W, A["Camelot 2.0"], 100, 4))
    assert cam["practice_coverage"] > 5 * none["practice_coverage"]
    assert cam["coordinated"] > 0.95 and cam["work_lost"] < 0.01 < none["work_lost"]
    loud = summary(run_arm(W, A["Camelot 2.0"], 100, 4, Engine(hours_scale=3.0)))
    assert loud["meeting_share"] > 2 * cam["meeting_share"] and loud["throughput"] < cam["throughput"]


def test_equal_hours_gives_every_arm_the_same_meeting_time():
    r = compare(W, 50, 4, Engine(equal_hours=0.8), ["Full knowledge", "Command hierarchy", "Open Space"])
    assert abs(r["Command hierarchy"]["meeting_share"] - 0.1) < 0.01
    assert abs(r["Open Space"]["meeting_share"] - 0.1) < 0.01


def test_spillover_world_takes_from_other_streams_only_when_uncoordinated():
    w = replace(W, coupling_rule="spill")
    A = arms(w)
    assert summary(run_arm(w, A["No communication"], 100, 4))["throughput"] < summary(run_arm(replace(w, coupling=0.0), A["No communication"], 100, 4))["throughput"]
    assert np.isclose(summary(run_arm(w, A["Full knowledge"], 100, 4))["throughput"], summary(run_arm(replace(w, coupling=0.0), A["Full knowledge"], 100, 4))["throughput"])


# ---- black hats ----
from wager.architectures import CARTEL, FREERIDER, LIAR, VETO
from wager.blackhats import League, league, pay


def test_no_black_hats_changes_nothing_and_each_kind_hurts():
    A = arms(W); cam = A["Camelot 2.0"]
    clean = run_arm(W, cam, 60, 4)
    assert np.array_equal(clean["throughput"], run_arm(W, cam, 60, 4, kind=np.zeros((60, W.n), dtype=int))["throughput"])
    base = clean["throughput"].mean()
    for k in (LIAR, FREERIDER, CARTEL):
        kind = np.zeros((60, W.n), dtype=int); kind[:, ::3] = k
        assert run_arm(W, cam, 60, 4, kind=kind)["throughput"].mean() < base


def test_free_riders_and_outsiders_to_a_cartel_are_not_credited_or_taught():
    kind = np.zeros((60, W.n), dtype=int); kind[:, :6] = FREERIDER
    r = run_arm(W, arms(W)["Camelot 2.0"], 60, 4, kind=kind)
    assert r["credit"][:, :6].sum() == 0 and r["credit"][:, 6:].sum() > 0


def test_veto_blocks_agreement_only_at_consent_tables():
    w = replace(W, coupling=0.5)
    kind = np.zeros((80, w.n), dtype=int); kind[:, :] = VETO
    for name, blocked in (("Camelot 2.0", True), ("SAFe as published", False)):
        r = summary(run_arm(w, arms(w)[name], 80, 4, kind=kind))
        assert (r["coordinated"] < 0.05) == blocked


def test_pay_models_and_a_league_runs():
    r = run_arm(W, arms(W)["Camelot 2.0"], 40, 4)
    assert np.allclose(pay("flat wage", r, W, 80.0, League()), 0.75)
    x = pay("xscale", r, W, 80.0, League()); h = pay("common harvest", r, W, 80.0, League())
    assert np.allclose(x.mean(axis=1), h.mean(axis=1)) and x.std() > h.std()
    out = league(W, "Open Space", "flat wage", 30, 4, League(seasons=3))
    assert out["pink"][0] > out["pink_end"] and out["premium"]["free-rider"] > 0


# ---- testing of claims ----
def test_testing_off_shuts_nobody_out_and_an_open_book_catches_liars_faster():
    kind = np.zeros((80, W.n), dtype=int); kind[:, 1::6] = LIAR
    A = arms(W)
    assert run_arm(W, A["Camelot 2.0"], 80, 4, kind=kind)["shut_share"].sum() == 0
    book = run_arm(W, A["Camelot 2.0"], 80, 4, kind=kind, testing=True)["shut_share"]
    talk = run_arm(W, A["Haudenosaunee council"], 80, 4, kind=kind, testing=True)["shut_share"]
    assert book[:, 1::6].mean() > talk[:, 1::6].mean() > talk[:, 0::6].mean()
    assert book[:, 1::6].mean() > 0.5 and book[kind == 0].mean() < 0.15


def test_a_way_back_clears_honest_people_and_keeps_liars_out():
    kind = np.zeros((80, W.n), dtype=int); kind[:, 1::6] = LIAR
    cam = arms(W)["Camelot 2.0"]
    harsh = run_arm(W, cam, 80, 4, Engine(strikes=1), kind, True)["shut_share"]
    kind_ = run_arm(W, cam, 80, 4, Engine(strikes=1, forgive=10.0, second_opinion=True), kind, True)["shut_share"]
    assert kind_[kind == 0].mean() < 0.5 * harsh[kind == 0].mean()
    assert kind_[kind == LIAR].mean() > 0.3
