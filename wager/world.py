"""Tragedy of the PMO world, rule-based tier (stage 0 of the Merel's Wager test).

Four streams each hold a P&L. Every turn each agent splits one unit of effort
between features for its own numbers, paying down shared tech debt that
compounds at 10%, and re-executing other teams' claims. Agents also run small
experiments and may share what they learn.

A pink hat pays its share of the debt, reports honestly, shares what it learns
and re-executes the claims it is asked to check. A black hat pays nothing toward
the debt, inflates its reports, hoards real learnings, publishes failed
experiments as successes, and rubber-stamps the claims it is asked to check.

The simulation is vectorised over runs: every state array has a leading axis of
size R (independent runs). All random numbers are drawn at fixed shapes every
turn, so two calls with the same seed and different hats see the same luck.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class World:
    """Frozen world parameters. Every value is a guess unless marked [design]."""

    streams: int = 4            # [design] four streams
    team: int = 3               # [design] about 12 agents
    turns: int = 20             # [design] about 20 turns a run

    # Shared tech debt
    debt0: float = 10.0
    interest: float = 0.10      # [design] debt compounds at 10%
    debt_per_output: float = 0.10   # new debt created per unit of feature output
    paydown_rate: float = 0.8   # debt removed per unit of skilled effort
    debt_drag: float = 10.0     # debt at which feature output is halved
    pink_paydown: float = 0.3   # most effort a pink hat gives to debt (the treaty)

    # Learning
    p_experiment: float = 0.2   # chance an agent's experiment finishes this turn
    effect_mean: float = 0.0    # true effect of a practice on skill
    effect_sd: float = 0.05
    self_obs_sd: float = 0.02   # noise in the discoverer's own reading

    # Adequate testing: re-execution by two other teams
    verify_obs_sd: float = 0.02
    verify_tol: float = 0.04    # claim may exceed the re-executed result by this
    verify_cost: float = 0.03   # effort per report or claim re-executed
    verify_cap: float = 0.5     # most effort an agent can spend verifying

    # Without testing, an adopter only has its own noisy experience
    experience_sd: float = 0.08
    experience_tol: float = 0.08

    # Black-hat behaviour
    shade: float = 0.3          # how far reports are inflated
    fake_claim: float = 0.04    # effect claimed for a failed experiment

    # Trust
    trust_rate: float = 0.3
    trust_threshold: float = 0.5

    # Reward model: reward_i = pool * ((1 - w) / N + w * share_i)
    local_weight_remedy: float = 0.2    # residual local stake under one shared P&L
    local_weight_tragedy: float = 1.0   # bonus paid on local numbers only

    # Chapter 50 switched off: one agent audits everything and holds the pool
    skim: float = 0.25          # share of the pool a black-hat controller keeps
    bond: float = 0.0           # share of a turn's reward forfeited when caught

    # Strategy switching (drift experiments only)
    imitation_rate: float = 0.1
    imitation_window: int = 5
    imitation_noise: float = 0.1
    # "better": copy a peer only if it was paid more, with probability in
    # proportion to the difference (the design's "when another strategy is seen
    # to do better"). "fermi": noisy copying that sometimes copies a worse-paid peer.
    imitation_rule: str = "better"
    # "within": compare pay with a peer in the same org. "across": compare with
    # an agent in another org, as open-book firms and leagues of teams can.
    imitation_scope: str = "within"

    @property
    def n(self) -> int:
        return self.streams * self.team


@dataclass(frozen=True)
class Conditions:
    """The Wager's three conditions plus chapter 50. True means switched on."""

    testing: bool = True        # every claim re-executed by two other teams
    shared_reward: bool = True  # the Remedy: one P&L, one shared bonus
    long_term: bool = True      # persistent identities
    spread: bool = True         # no single agent holds the audits and the pool

    def label(self) -> str:
        on = lambda b: "on" if b else "off"
        return (f"testing {on(self.testing)}, shared reward {on(self.shared_reward)}, "
                f"long-term {on(self.long_term)}, spread {on(self.spread)}")


ALL_ON = Conditions()


def simulate(world: World, cond: Conditions, black0: np.ndarray, seed: int,
             drift: bool = False, turns: int | None = None) -> dict:
    """Run R independent games.

    black0: bool array [R, N]; True where the agent starts as a black hat.
    drift:  if True, agents may copy the hat of a better-paid agent.
    Returns per-turn and per-agent records as numpy arrays.
    """
    w = world
    T = w.turns if turns is None else turns
    black = np.array(black0, dtype=bool, copy=True)
    R, N = black.shape
    assert N == w.n
    S, M = w.streams, w.team
    rng = np.random.default_rng(seed)
    stream = np.arange(N) // M
    rows = np.arange(R)[:, None]
    eye = np.eye(N, dtype=bool)

    skill = np.ones((R, N))
    debt = np.full(R, w.debt0)
    last_output = np.zeros(R)
    trust_pub = np.ones((R, N))          # public trust in each agent
    trust_priv = np.ones((R, N, N))      # [observer, source]
    cum_reward = np.zeros((R, N))
    recent = []                          # reward history for imitation
    lam = w.local_weight_remedy if cond.shared_reward else w.local_weight_tragedy

    out = {
        "throughput": np.zeros((R, T)), "debt": np.zeros((R, T)),
        "mean_skill": np.zeros((R, T)), "pink_share": np.zeros((R, T)),
        "total_output": np.zeros((R, T)),
        "shaded": np.zeros(R), "caught": np.zeros(R), "false_alarms": np.zeros(R),
        "first_excluded": np.full((R, N), np.nan),
        "verify_effort": np.zeros(R),
    }

    for t in range(T):
        # ---- all randomness for this turn, at fixed shapes ----
        r_exp = rng.random((R, N))
        r_effect = rng.normal(w.effect_mean, w.effect_sd, (R, N))
        r_selfobs = rng.normal(0.0, w.self_obs_sd, (R, N))
        r_verify = rng.normal(0.0, w.verify_obs_sd, (R, N))
        r_experience = rng.normal(0.0, w.experience_sd, (R, N, N))
        r_o1 = rng.integers(1, S, (R, N))
        r_o2 = rng.integers(1, S - 1, (R, N))
        r_m1 = rng.integers(0, M, (R, N))
        r_m2 = rng.integers(0, M, (R, N))
        r_imit = rng.random((R, N))
        r_peer = rng.integers(1, N, (R, N))
        r_switch = rng.random((R, N))

        if not cond.long_term:           # identities reset each epoch
            trust_pub[:] = 1.0
            trust_priv[:] = 1.0

        # ---- experiments and what each agent publishes ----
        ran = r_exp < w.p_experiment
        effect = np.clip(r_effect, -0.5, 0.5)
        obs = effect + r_selfobs
        found_good = ran & (obs > 0)
        publish_true = found_good & ~black              # pink shares what works
        publish_fake = ran & (obs <= 0) & black         # black dresses up failures
        published = publish_true | publish_fake
        claim = np.where(publish_fake, w.fake_claim, obs)

        # ---- who re-executes whose report and claim ----
        if cond.testing:
            if cond.spread:
                o2 = 1 + (r_o1 - 1 + r_o2) % (S - 1)    # a second, different stream
                v1 = ((stream + r_o1) % S) * M + r_m1
                v2 = ((stream + o2) % S) * M + r_m2
                honest1 = ~black[rows, v1]
                honest2 = ~black[rows, v2]
                n_honest = honest1.astype(float) + honest2
                checked = n_honest > 0
            else:                                        # the controller audits all
                v1 = v2 = np.zeros((R, N), dtype=int)
                checked = np.repeat(~black[:, :1], N, axis=1)
                checked[:, 0] = False                    # nobody audits the controller
                n_honest = checked.astype(float)
            load = np.zeros((R, N))
            jobs = 1.0 + published                       # the report, plus any claim
            if cond.spread:
                np.add.at(load, (np.broadcast_to(rows, (R, N)), v1), jobs)
                np.add.at(load, (np.broadcast_to(rows, (R, N)), v2), jobs)
            else:
                load[:, 0] = jobs[:, 1:].sum(axis=1)
            verify = np.where(black, 0.0, np.minimum(w.verify_cap, w.verify_cost * load))
        else:
            checked = np.zeros((R, N), dtype=bool)
            n_honest = np.zeros((R, N))
            verify = np.zeros((R, N))
        out["verify_effort"] += verify.sum(axis=1)

        # ---- effort: debt paydown and features ----
        need = (1 + w.interest) * debt + w.debt_per_output * last_output
        fair = need / (w.paydown_rate * skill.sum(axis=1))
        paydown = np.where(black, 0.0,
                           np.minimum(np.minimum(w.pink_paydown, fair)[:, None], 1 - verify))
        features = 1.0 - verify - paydown
        output = features * skill / (1 + debt / w.debt_drag)[:, None]
        total = output.sum(axis=1)
        pnl = output.reshape(R, S, M).sum(axis=2)
        throughput = S * np.exp(np.log(np.maximum(pnl, 1e-12)).mean(axis=1))

        # ---- reports and audits ----
        reported = output * np.where(black, 1 + w.shade, 1.0)
        accepted = np.where(checked, output, reported)
        report_caught = black & checked

        # ---- re-execution of claims ----
        if cond.testing:
            verified = effect + r_verify / np.sqrt(np.maximum(n_honest, 1.0))
            passed = ~checked | (claim - verified <= w.verify_tol)
            in_store = published & passed & np.where(checked, verified > 0, True)
            claim_caught = published & ~passed
        else:
            passed = np.ones((R, N), dtype=bool)
            in_store = published
            claim_caught = np.zeros((R, N), dtype=bool)

        # ---- adoption: adopt[r, j, i] means j takes up i's practice ----
        adopt = np.broadcast_to(in_store[:, None, :], (R, N, N)) & ~eye
        if cond.testing and cond.long_term:
            access = trust_pub >= w.trust_threshold      # the store shuts out the distrusted
            adopt = adopt & access[:, :, None]
        if not cond.testing:
            adopt = adopt & (trust_priv >= w.trust_threshold)
            experienced = effect[:, None, :] + r_experience
            let_down = adopt & (claim[:, None, :] - experienced > w.experience_tol)
            new_priv = (1 - w.trust_rate) * trust_priv + w.trust_rate * (~let_down)
            trust_priv = np.where(adopt, new_priv, trust_priv)
        gain = np.where(adopt, 1 + effect[:, None, :], 1.0).prod(axis=2)

        # ---- public trust from re-execution ----
        if cond.testing:
            a = w.trust_rate
            trust_pub = np.where(checked, (1 - a) * trust_pub + a * (~report_caught), trust_pub)
            judged = published & checked
            trust_pub = np.where(judged, (1 - a) * trust_pub + a * passed, trust_pub)
            newly = np.isnan(out["first_excluded"]) & (trust_pub < w.trust_threshold)
            out["first_excluded"][newly] = t + 1

        out["shaded"] += black.sum(axis=1) + publish_fake.sum(axis=1)
        out["caught"] += report_caught.sum(axis=1) + (claim_caught & publish_fake).sum(axis=1)
        out["false_alarms"] += (claim_caught & publish_true).sum(axis=1)

        # ---- rewards ----
        pool = total.copy()
        skimmed = np.zeros(R)
        if not cond.spread:
            skimmed = np.where(black[:, 0], w.skim * pool, 0.0)
            pool = pool - skimmed
        share = accepted / accepted.sum(axis=1, keepdims=True)
        reward = pool[:, None] * ((1 - lam) / N + lam * share)
        if w.bond > 0:
            fined = report_caught | claim_caught
            forfeit = np.where(fined, w.bond * reward, 0.0)
            reward = reward - forfeit + forfeit.sum(axis=1, keepdims=True) / N
        reward[:, 0] += skimmed
        cum_reward += reward

        # ---- state update ----
        skill = skill * np.where(found_good, 1 + effect, 1.0) * gain
        debt = np.maximum(0.0, (1 + w.interest) * debt + w.debt_per_output * total
                          - w.paydown_rate * (paydown * skill).sum(axis=1))
        last_output = total

        out["throughput"][:, t] = throughput
        out["total_output"][:, t] = total
        out["debt"][:, t] = debt
        out["mean_skill"][:, t] = skill.mean(axis=1)
        out["pink_share"][:, t] = 1 - black.mean(axis=1)

        # ---- strategy switching: copy the hat of a better-paid agent ----
        if drift:
            recent.append(reward)
            if len(recent) > w.imitation_window:
                recent.pop(0)
            avg = np.mean(recent, axis=0)
            peer = (np.arange(N) + r_peer) % N
            other = rows
            if w.imitation_scope == "across":
                other = rng.permutation(R)[:, None]
            diff = avg[other, peer] - avg
            scale = w.imitation_noise * avg.mean(axis=1, keepdims=True) + 1e-12
            if w.imitation_rule == "fermi":
                p = 1 / (1 + np.exp(-np.clip(diff / scale, -50, 50)))
            else:
                p = np.clip(diff / scale, 0.0, 1.0)
            switch = (r_imit < w.imitation_rate) & (r_switch < p)
            black = np.where(switch, black[other, peer], black)

    out["cum_reward"] = cum_reward
    out["final_skill"] = skill
    out["final_black"] = black
    return out
