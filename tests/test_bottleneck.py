import numpy as np
from dataclasses import replace

from wager.bottleneck import Bottleneck, run, water_fill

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
            for own in (1, 2):
                w = replace(W, shock_rate=rate, coupling=coupling, owned_per_agent=own)
                thr = {p: run(w, p, 200, 4)["throughput"][:, 20:].mean()
                       for p in ("oracle", "isolated", "random")}
                assert thr["oracle"] > 1.05 * max(thr["isolated"], thr["random"])
                if own == 2:        # a specialist who never moves does no better than chance
                    assert thr["isolated"] > thr["random"]


def test_every_agent_reads_only_its_own_constraints():
    for own in (1, 2):
        w = replace(W, owned_per_agent=own)
        assert (w.owned().sum(axis=1) == own).all()
        assert w.owned().reshape(w.streams, w.team, w.constraints).any(axis=1).all()   # all covered


def test_no_shocks_means_a_steady_world():
    r = run(replace(W, shock_rate=0.0), "oracle", 20, 4)
    assert not r["shock"].any()
    assert np.allclose(r["throughput"][:, -1], r["throughput"][:, -2], rtol=0.01)


def test_turbulence_and_coupling_both_cost_throughput():
    base = run(W, "oracle", 300, 4)["throughput"].mean()
    assert run(replace(W, shock_rate=0.15), "oracle", 300, 4)["throughput"].mean() < base
    assert run(replace(W, coupling=0.5), "oracle", 300, 4)["throughput"].mean() < base
