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
