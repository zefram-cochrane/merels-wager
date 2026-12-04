import numpy as np
from dataclasses import replace
from wager.bottleneck import Bottleneck
from wager.realism import arms, run, summary, Talk, LIAR, FREERIDER, PINK
from wager.league_e import league, League, pay

W = Bottleneck()
A = arms(W)


def test_same_seed_same_result():
    a = run(W, A["Camelot 2.0"], 8, 3)["throughput"]
    b = run(W, A["Camelot 2.0"], 8, 3)["throughput"]
    assert np.allclose(a, b)


def test_recombination_adds_practices():
    off = summary(run(W, A["Camelot 2.0"], 30, 1, Talk(p_recombine=0.0)))["practices_found"]
    on = summary(run(W, A["Camelot 2.0"], 30, 1, Talk(p_recombine=0.05)))["practices_found"]
    assert on > off + 5


def test_no_communication_finds_only_base_rate():
    r = summary(run(W, A["No communication"], 30, 1))
    assert 10 < r["practices_found"] < 30


def test_careful_liar_never_fails_the_free_check():
    kind = np.full((10, W.n), LIAR)
    r = run(W, A["Camelot 2.0"], 10, 2, Talk(audit_rate=0.0, lie=0.4), kind)
    assert r["stood"].mean() > 0.99          # caught only when its own honest reading is that low


def test_clumsy_audits_dismiss_in_hierarchy():
    kind = np.full((10, W.n), LIAR)
    r = run(W, A["Command hierarchy"], 10, 2, Talk(audit_rate=1.0, tolerance=0.05, lie=0.4), kind)
    assert r["n_removed"].mean() > 0
    assert not r["removed"][:, 0].any()      # a lead is never dismissed


def test_no_sanction_in_camelot():
    kind = np.full((10, W.n), LIAR)
    r = run(W, A["Camelot 2.0"], 10, 2, Talk(audit_rate=1.0, tolerance=0.05), kind)
    assert r["n_removed"].sum() == 0


def test_liar_gains_nothing_under_shared_pay():
    o = league(W, "Camelot 2.0", "xscale", 20, 1, League(seasons=1, black0=0.5))
    assert o["premium"]["liar"] < 0.02


def test_free_rider_ahead_under_flat_wage():
    o = league(W, "Camelot 2.0", "flat wage", 20, 1, League(seasons=1, black0=0.5, fail_share=0.0))
    assert abs(o["premium"]["free-rider"] - 0.10) < 0.01
