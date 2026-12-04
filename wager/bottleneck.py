"""The moving-bottleneck world, with no organization in it yet (world 3 of the design).

Each stream is a chain of five constraints. Value flows through the chain and is
capped by the tightest one, so only work on the bottleneck raises value. Capacity
wears away every cycle and shocks move the bottleneck without warning. Streams
share a platform: when two streams change the same constraint in the same cycle
without having coordinated, the changes may clash and the work is lost. Agents
also discover better practices, which help only those who come to know them.

Each agent reads only the two constraints it owns, with noise. Everything else it
knows must reach it from someone else. That gap is what an organization's
structure exists to close, and it is the only thing a topology will be allowed to
change. This module has no topology: it has the world, and two reference points
that every architecture will be judged between.

Vectorised over R independent runs, like the Tragedy world.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

CONSTRAINTS = ("Acquisition", "Activation", "Retention", "Referral", "Return")


@dataclass(frozen=True)
class Bottleneck:
    """World parameters. Every value is a guess unless marked [design]."""

    streams: int = 3            # [design]
    constraints: int = 5        # [design] the five on the game cards
    team: int = 6               # [design] 18 agents is the smallest full Camelot unit
    cycles: int = 60

    hours: float = 8.0          # every agent has the same hours each cycle
    start_capacity: float = 10.0
    wear: float = 0.08          # share of capacity lost each cycle
    work_yield: float = 0.2     # capacity added per hour of work

    read_noise: float = 0.10    # relative noise in an agent's reading of a constraint it owns
    owned_per_agent: int = 1    # how many constraints of its stream an agent measures directly

    # Dials from the design, each run at three settings
    shock_rate: float = 0.05    # chance per stream per cycle: calm 0.01, moderate 0.05, turbulent 0.15
    coupling: float = 0.25      # chance that uncoordinated work on the same constraint clashes: 0, 0.25, 0.5
    coupling_rule: str = "clash"  # "clash" (v0.2), or "spill" (v0.1: uncoordinated work takes a
                                  # share `coupling` of its gain from the other streams)

    # Practices: better ways of working, each found by one agent at some cycle
    practices: int = 20         # found per org over the run
    practice_sd: float = 0.03   # each raises its knower's work yield by about this much
    clash_loss: float = 0.5     # share of the work lost by each stream in a clash

    collapse: float = 0.3       # a collapse shock multiplies capacity by this
    windfall: float = 1.6       # a windfall shock multiplies capacity by this
    p_leak: float = 0.3         # share of shocks that are leaks: wear triples for a while
    leak_cycles: int = 8

    @property
    def n(self) -> int:
        return self.streams * self.team

    def owned(self) -> np.ndarray:
        """own[a, c]: agent a reads constraint c of its own stream. Each agent owns `owned_per_agent`."""
        own = np.zeros((self.n, self.constraints), dtype=bool)
        for a in range(self.n):
            i = a % self.team
            for k in range(self.owned_per_agent):
                own[a, (i + k) % self.constraints] = True
        return own


def water_fill(capacity: np.ndarray, budget: np.ndarray) -> np.ndarray:
    """Best use of a budget of capacity gain: raise the lowest constraints to a common level.

    capacity: [..., C]; budget: [...]. Returns the gain to give each constraint.
    """
    C = capacity.shape[-1]
    order = np.sort(capacity, axis=-1)
    csum = np.cumsum(order, axis=-1)
    k = np.arange(1, C + 1)
    level_k = (budget[..., None] + csum) / k              # level if the k lowest are filled
    nxt = np.concatenate([order[..., 1:], np.full(order.shape[:-1] + (1,), np.inf)], axis=-1)
    ok = level_k <= nxt
    first = ok.argmax(axis=-1)
    level = np.take_along_axis(level_k, first[..., None], axis=-1)
    return np.maximum(level - capacity, 0.0)


# Reference policies as three switches: does each stream see all its capacities,
# do streams coordinate their changes, and does a practice reach everyone at once.
POLICIES = {
    "oracle":       (True, True, True),
    "isolated":     (False, False, False),
    "sees only":    (True, False, False),
    "coordinates only": (False, True, False),
    "shares only":  (False, False, True),
    "random":       (None, False, False),
}


def run(world: Bottleneck, policy: str, R: int, seed: int) -> dict:
    """Run R worlds under a reference policy.

    policy "oracle":   every stream knows its true capacities and fills the lowest,
                       streams coordinate, and every practice is known to all at once.
    policy "isolated": nobody talks; each agent works on the lowest constraint it
                       can read, streams do not coordinate, and a practice stays
                       with whoever found it.
    policy "random":   each agent picks a constraint of its stream at random.
    """
    w = world
    sees, coordinates, shares = POLICIES[policy]
    S, C, M, N, T = w.streams, w.constraints, w.team, w.n, w.cycles
    rng = np.random.default_rng(seed)
    own = w.owned()                                        # [N, C]
    stream = np.arange(N) // M
    cap = np.full((R, S, C), w.start_capacity)
    leak = np.zeros((R, S, C), dtype=int)                  # cycles of leak left
    out = {"throughput": np.zeros((R, T)), "value": np.zeros((R, T, S)),
           "focus": np.zeros((R, T)), "shock": np.zeros((R, T, S), dtype=bool),
           "clashes": np.zeros((R, T))}
    rows = np.arange(R)[:, None]

    # Practices are drawn up front: who finds each one, when, and what it is worth.
    P = w.practices
    p_effect = np.abs(rng.normal(0.0, w.practice_sd, (R, P)))
    p_finder = rng.integers(0, N, (R, P))
    p_cycle = rng.integers(0, T, (R, P))
    known = np.zeros((R, N, P), dtype=bool)
    out["skill"] = np.zeros((R, T))

    for t in range(T):
        # ---- randomness at fixed shapes ----
        r_shock = rng.random((R, S))
        r_where = rng.integers(0, C, (R, S))
        r_kind = rng.random((R, S))
        r_read = rng.normal(0.0, w.read_noise, (R, N, C))
        r_pick = rng.random((R, N, C))
        r_clash = rng.random((R, C))

        # ---- practices found this cycle ----
        found = p_cycle == t                               # [R, P]
        if shares:
            known |= found[:, None, :]
        else:
            known[np.arange(R)[:, None], p_finder, np.arange(P)[None, :]] |= found
        skill = np.where(known, 1 + p_effect[:, None, :], 1.0).prod(axis=2)   # [R, N]
        out["skill"][:, t] = skill.mean(axis=1)

        # ---- shocks: nobody is told ----
        hit = r_shock < w.shock_rate
        cell = np.zeros((R, S, C), dtype=bool)
        np.put_along_axis(cell, r_where[..., None], True, axis=2)
        cell &= hit[..., None]
        is_leak = (r_kind < w.p_leak)[..., None]
        is_collapse = ((r_kind >= w.p_leak) & (r_kind < w.p_leak + (1 - w.p_leak) * 0.7))[..., None]
        cap = np.where(cell & ~is_leak, cap * np.where(is_collapse, w.collapse, w.windfall), cap)
        leak = np.where(cell & is_leak, w.leak_cycles, leak)
        out["shock"][:, t] = hit

        # ---- what each agent can see, and where it works ----
        true_own = cap[:, stream, :]                       # [R, N, C] its stream's capacities
        binding = true_own <= true_own.min(axis=2, keepdims=True) * 1.10
        if sees:
            budget = w.hours * w.work_yield * skill.reshape(R, S, M).sum(axis=2)
            gain = water_fill(cap, budget)                 # [R, S, C]
            hours_on = gain                                # in units of gain, for the focus measure
            near = cap <= cap.min(axis=2, keepdims=True) * 1.10
            focus = (hours_on * near).sum(axis=(1, 2)) / hours_on.sum(axis=(1, 2))
        else:
            if sees is None:
                score = r_pick
            else:
                reading = true_own * (1 + r_read)
                score = np.where(own[None], reading, np.inf)
            choice = score.argmin(axis=2)                  # [R, N]
            work = np.zeros((R, N, C))
            np.put_along_axis(work, choice[..., None], w.hours, axis=2)
            gain = (work * skill[..., None]).reshape(R, S, M, C).sum(axis=2) * w.work_yield
            focus = (work * binding).sum(axis=(1, 2)) / work.sum(axis=(1, 2))

        # ---- the world moves ----
        if not coordinates and w.coupling_rule == "clash": # uncoordinated streams may clash
            busy = (gain > 0).sum(axis=1)                  # streams changing each constraint
            clash = (busy >= 2) & (r_clash < w.coupling)   # [R, C]
            gain = np.where(clash[:, None, :], (1 - w.clash_loss) * gain, gain)
            out["clashes"][:, t] = clash.sum(axis=1)
        if not coordinates and w.coupling_rule == "spill":
            gain = gain - w.coupling * (gain.sum(axis=1, keepdims=True) - gain) / max(S - 1, 1)
        wear = w.wear * np.where(leak > 0, 3.0, 1.0)
        cap = np.maximum(cap * (1 - wear) + gain, 0.01)
        leak = np.maximum(leak - 1, 0)

        value = cap.min(axis=2)                            # each stream is capped by its bottleneck
        out["value"][:, t] = value
        out["throughput"][:, t] = S * np.exp(np.log(value).mean(axis=1))
        out["focus"][:, t] = focus
    return out
