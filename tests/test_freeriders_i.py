from wager.freeriders_i import ARMS, SEED, jobs
from wager.world import FREERIDER


def test_only_the_audit_and_the_stake_differ():
    j = jobs(draws=3)
    assert len(j) == 16 and SEED not in (12, 20261230)
    for i in ("standard", 0, 1, 2):
        worlds = [j[f"{arm} | {i}"] for arm in ARMS]
        assert all(k["black_kind"] == FREERIDER and k["seed"] == worlds[0]["seed"] for k in worlds)
        assert len({(repr({**vars(k["world"]), "treaty_counts": 0})) for k in worlds}) == 1
        assert [(k["world"].treaty_counts, k["stake"]) for k in worlds] == [(False, 0), (False, .1), (True, 0), (True, .1)]
