import numpy as np
from wager.bottleneck import Bottleneck
from wager.realism import arms, run
from wager.flip_pairs import pair, score, make_probe

W = Bottleneck(cycles=40)
A = arms(W)


def test_halves_identical_before_probe():
    p = make_probe(6, 1, W.streams, 20, 30)
    f = run(W, A["Camelot 2.0"], 6, 1, probe={**p, "sign": 1, "eps": 0.15, "decoy": False})
    h = run(W, A["Camelot 2.0"], 6, 1, probe={**p, "sign": -1, "eps": 0.15, "decoy": False})
    first = p["t"].min()
    assert np.allclose(f["throughput"][:, :first], h["throughput"][:, :first])
    assert not np.allclose(f["throughput"], h["throughput"])


def test_edit_makes_c1_the_bottleneck_only_in_flip():
    p = make_probe(10, 2, W.streams, 20, 30)
    for sign in (1, -1):
        r = run(W, A["Camelot 2.0"], 10, 2, probe={**p, "sign": sign, "eps": 0.15, "decoy": True})
        c0, c1 = r["probed"][:, 0], r["probed"][:, 1]
        low = r["cap_after"].argmin(axis=1)
        assert ((low == c1) if sign == 1 else (low == c0)).all()


def test_full_knowledge_scores_every_pair():
    s = score(pair(W, A["Full knowledge"], 20, 3, decoy=True, probe=make_probe(20, 3, W.streams, 20, 30)))
    assert s["k1"]["strict"] == 1.0


def test_decoy_defeats_chasing_the_drop():
    p = make_probe(20, 4, W.streams, 20, 30)
    plain = score(pair(W, A["Full knowledge"], 20, 4, probe=p))
    decoy = score(pair(W, A["Full knowledge"], 20, 4, decoy=True, probe=p))
    assert plain["baseline"]["chase the drop"] > 0.5 and decoy["baseline"]["chase the drop"] < 0.1
    assert decoy["baseline"]["stay"] == 0.0


def test_no_probe_leaves_engine_unchanged():
    # with testing on, a probe also switches catch lapses to a fixed-use sampler (same distribution)
    a = run(W, A["SAFe"], 5, 9, testing=False)["throughput"]
    p = {"t": np.full(5, 999), "s": np.zeros(5, dtype=int), "sign": 1, "eps": 0.15, "decoy": False}
    b = run(W, A["SAFe"], 5, 9, testing=False, probe=p)["throughput"]
    assert np.allclose(a, b)


def test_halves_identical_before_probe_with_black_hats():
    from wager.flip_pairs import black_kinds
    p = make_probe(8, 5, W.streams, 20, 30)
    k = black_kinds(8, W.n, 5)
    f = run(W, A["Haudenosaunee council"], 8, 5, kind=k, probe={**p, "sign": 1, "eps": 0.15, "decoy": True})
    h = run(W, A["Haudenosaunee council"], 8, 5, kind=k, probe={**p, "sign": -1, "eps": 0.15, "decoy": True})
    for r in range(8):
        assert np.allclose(f["throughput"][r, :p["t"][r]], h["throughput"][r, :p["t"][r]])
