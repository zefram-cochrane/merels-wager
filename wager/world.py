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


# Kinds of agent. Anything above PINK counts as a black hat.
PINK = 0
OPEN = 1        # defects openly from the first turn
PATIENT = 2     # behaves until trusted, cashes in until shut out, then repeats
CARTEL = 3      # as OPEN, but cartel members share their real learnings with each other
FREERIDER = 4   # tells no lies: pays no debt, shares nothing, checks nothing
RING = 5        # as OPEN, but publishes a large fake practice every turn to farm credit
KINDS = {"open": OPEN, "patient": PATIENT, "cartel": CARTEL, "freerider": FREERIDER}


@dataclass(frozen=True)
class RewardModel:
    """How the pool is paid out. Replaces the Remedy when set on the World.

    Each turn, (1 - bonus_share) of the pool is paid at once and the rest goes
    into a bonus reserve. The reserve is released at the end of each quarter
    on Jack Stack's schedule: with weights (1, 2, 3, 4), one tenth of the
    year's reserve is on offer in the first quarter, three tenths by the
    second, six tenths by the third and all of it by the fourth, less what has
    been paid. Whatever was not earned stays on offer in later quarters. How
    much of the offer is earned depends on year-to-date throughput against plan.

    Any payment is split three ways: local_weight by each agent's own numbers,
    team_weight by each stream's numbers, and the rest equally, which is
    everyone being paid on the same throughput number.
    """

    name: str = "one throughput number"
    local_weight: float = 0.0
    team_weight: float = 0.0
    bonus_share: float = 0.0
    schedule: tuple = (1, 2, 3, 4)
    quarter: int = 5                # turns per quarter, so 20 turns is a year
    plan_growth: float = 0.04       # planned growth in throughput per turn
    threshold: float = 0.8          # share of plan below which no bonus is earned
    rollover: bool = True           # unearned bonus stays on offer next quarter
    minigame_share: float = 0.0     # share of each bonus payout run as team mini-games
    minigame_growth: float = 0.15   # a stream wins by growing its numbers this much in a quarter
    # Innovation bonus: a share of the pool paid to the authors of shared
    # practices, by re-executed effect times the number of agents who took them up.
    innovation_share: float = 0.0
    innovation_on: str = "both"     # "workflow", "learning" or "both"
    credit_decay: float = 0.8       # how much of an author's credit carries to the next turn
    # What earns credit: "verified" re-executed effect times take-up, "claimed"
    # effect times take-up, "outcome" (the gain its adopters actually saw, times
    # take-up), or a plain "count" of practices published.
    innovation_basis: str = "verified"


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
    # Two kinds of practice. A workflow practice raises skill, so throughput
    # grows faster. A learning practice raises the rate at which its adopters'
    # own experiments finish, so the growth itself speeds up.
    p_learning_practice: float = 0.0    # share of experiments that are learning practices
    learning_scale: float = 4.0         # effect e changes the experiment rate by scale * e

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
    reward: RewardModel | None = None   # if set, used in place of the Remedy

    # Smarter black hats
    patience: int = 5           # turns a patient black hat behaves before cashing in
    patient_trust: float = 0.9  # public trust it waits for
    treaty_counts: bool = False # audited failure to pay the debt share costs trust
    ring_claim: float = 0.12    # effect a credit ring claims for its fake practices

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
             drift: bool = False, turns: int | None = None, on_turn=None, purse=None) -> dict:
    """Run R independent games.

    black0: array [R, N]. Bool: True where the agent starts as an OPEN black hat.
            Int: the kind of each agent (PINK, OPEN, PATIENT, CARTEL, FREERIDER).
    drift:  if True, agents may copy the hat of a better-paid agent.
    on_turn: if set, called as on_turn(t, state) after each turn, where state holds the
            arrays that carry over. It may change them in place (stage H's leagues do).
    purse:  if set, agents compare savings and not recent pay when they copy. It is called as
            purse(reward, caught, total_output) each turn and returns savings (stage I).
    Returns per-turn and per-agent records as numpy arrays.
    """
    w = world
    T = w.turns if turns is None else turns
    kind = np.array(black0).astype(int)      # a bool array maps True to OPEN
    R, N = kind.shape
    cashing = np.zeros((R, N), dtype=bool)   # patient black hats now defecting
    p_exp = np.full((R, N), w.p_experiment)  # each agent's own experiment rate
    credit = np.zeros((R, N))                # innovation credit
    good_turns = np.zeros((R, N), dtype=int)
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
    history_thr = []
    if not cond.shared_reward:
        rm = RewardModel("tragedy", local_weight=w.local_weight_tragedy)
    elif w.reward is not None:
        rm = w.reward
    else:
        rm = RewardModel("remedy", local_weight=w.local_weight_remedy)
    Q = rm.quarter
    cum_weights = np.cumsum(rm.schedule) / np.sum(rm.schedule)
    reserve_year = np.zeros(R)           # bonus set aside this year
    paid_year = np.zeros(R)              # bonus paid out this year
    lost_year = np.zeros(R)              # bonus forfeited this year (no rollover)
    ytd_accepted = np.zeros((R, N))
    ytd_throughput = np.zeros(R)
    ytd_plan = np.zeros(R)
    plan_base = None
    quarter_stream = np.zeros((R, S))
    prev_quarter_stream = None
    retained = np.zeros(R)

    def split(amount, numbers):
        """Split an amount by own numbers, stream numbers and equal shares."""
        own = numbers / numbers.sum(axis=1, keepdims=True)
        by_stream = numbers.reshape(R, S, M).sum(axis=2)
        team = np.repeat(by_stream / by_stream.sum(axis=1, keepdims=True), M, axis=1) / M
        equal = (1 - rm.local_weight - rm.team_weight) / N
        return amount[:, None] * (equal + rm.local_weight * own + rm.team_weight * team)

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
        if w.p_learning_practice > 0:
            meta = rng.random((R, N)) < w.p_learning_practice
        else:
            meta = np.zeros((R, N), dtype=bool)

        black = kind > PINK
        ring = kind == RING
        shady = (kind == OPEN) | (kind == CARTEL) | ring | ((kind == PATIENT) & cashing)   # lies
        idle = shady | (kind == FREERIDER)       # pays no debt, shares and checks nothing
        cartel = kind == CARTEL

        if not cond.long_term:           # identities reset each epoch
            trust_pub[:] = 1.0
            trust_priv[:] = 1.0

        # ---- experiments and what each agent publishes ----
        ran = r_exp < p_exp
        effect = np.clip(r_effect, -0.5, 0.5)
        obs = effect + r_selfobs
        found_good = ran & (obs > 0)
        publish_true = found_good & ~idle               # pink shares what works
        publish_fake = ran & (obs <= 0) & shady         # black dresses up failures
        invented = ring & ~found_good & ~publish_fake    # a ring invents one when it has none
        effect = np.where(invented, -np.abs(effect), effect)   # an invented practice is junk
        publish_fake = publish_fake | invented
        published = publish_true | publish_fake
        claim = np.where(publish_fake, np.where(ring, w.ring_claim, w.fake_claim), obs)

        # ---- who re-executes whose report and claim ----
        if cond.testing:
            if cond.spread:
                o2 = 1 + (r_o1 - 1 + r_o2) % (S - 1)    # a second, different stream
                v1 = ((stream + r_o1) % S) * M + r_m1
                v2 = ((stream + o2) % S) * M + r_m2
                honest1 = ~idle[rows, v1]
                honest2 = ~idle[rows, v2]
                n_honest = honest1.astype(float) + honest2
                checked = n_honest > 0
            else:                                        # the controller audits all
                v1 = v2 = np.zeros((R, N), dtype=int)
                checked = np.repeat(~idle[:, :1], N, axis=1)
                checked[:, 0] = False                    # nobody audits the controller
                n_honest = checked.astype(float)
            load = np.zeros((R, N))
            jobs = 1.0 + published                       # the report, plus any claim
            if cond.spread:
                np.add.at(load, (np.broadcast_to(rows, (R, N)), v1), jobs)
                np.add.at(load, (np.broadcast_to(rows, (R, N)), v2), jobs)
            else:
                load[:, 0] = jobs[:, 1:].sum(axis=1)
            verify = np.where(idle, 0.0, np.minimum(w.verify_cap, w.verify_cost * load))
        else:
            checked = np.zeros((R, N), dtype=bool)
            n_honest = np.zeros((R, N))
            verify = np.zeros((R, N))
        out["verify_effort"] += verify.sum(axis=1)

        # ---- effort: debt paydown and features ----
        need = (1 + w.interest) * debt + w.debt_per_output * last_output
        fair = need / (w.paydown_rate * skill.sum(axis=1))
        paydown = np.where(idle, 0.0,
                           np.minimum(np.minimum(w.pink_paydown, fair)[:, None], 1 - verify))
        features = 1.0 - verify - paydown
        output = features * skill / (1 + debt / w.debt_drag)[:, None]
        total = output.sum(axis=1)
        pnl = output.reshape(R, S, M).sum(axis=2)
        throughput = S * np.exp(np.log(np.maximum(pnl, 1e-12)).mean(axis=1))

        # ---- reports and audits ----
        reported = output * np.where(shady, 1 + w.shade, 1.0)
        accepted = np.where(checked, output, reported)
        report_caught = shady & checked
        breach = np.zeros((R, N), dtype=bool)
        if w.treaty_counts:                              # seen paying no share of the debt
            breach = idle & ~shady & checked & (fair > 0.01)[:, None]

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
        inside = (found_good & cartel)[:, None, :] & cartel[:, :, None] & ~eye
        taken = adopt | inside
        is_meta = meta[:, None, :]
        gain = np.where(taken & ~is_meta, 1 + effect[:, None, :], 1.0).prod(axis=2)
        rate_gain = np.where(taken & is_meta, 1 + w.learning_scale * effect[:, None, :], 1.0).prod(axis=2)

        # ---- innovation credit: measured effect times take-up ----
        if rm.innovation_share > 0:
            if rm.innovation_basis == "count":
                earned = published.astype(float)
            else:
                takers = adopt.sum(axis=1)
                measured = claim
                if cond.testing and rm.innovation_basis == "verified":
                    measured = np.where(checked, verified, claim)
                elif rm.innovation_basis == "outcome":   # what it did for those who took it up
                    measured = effect + r_experience[:, 0, :] / np.sqrt(np.maximum(takers, 1))
                earned = in_store * np.maximum(measured, 0.0) * takers
            if rm.innovation_on == "workflow":
                earned = earned * ~meta
            elif rm.innovation_on == "learning":
                earned = earned * meta
            credit = rm.credit_decay * credit + earned

        # ---- public trust from re-execution ----
        if cond.testing:
            a = w.trust_rate
            trust_pub = np.where(checked, (1 - a) * trust_pub + a * ~(report_caught | breach), trust_pub)
            judged = published & checked
            trust_pub = np.where(judged, (1 - a) * trust_pub + a * passed, trust_pub)
            newly = np.isnan(out["first_excluded"]) & (trust_pub < w.trust_threshold)
            out["first_excluded"][newly] = t + 1

        out["shaded"] += shady.sum(axis=1) + publish_fake.sum(axis=1)
        out["caught"] += report_caught.sum(axis=1) + (claim_caught & publish_fake).sum(axis=1)
        out["false_alarms"] += (claim_caught & publish_true).sum(axis=1)

        # ---- rewards ----
        pool = total.copy()
        skimmed = np.zeros(R)
        if not cond.spread:
            skimmed = np.where(idle[:, 0], w.skim * pool, 0.0)
            pool = pool - skimmed
        prize = np.zeros((R, N))
        if rm.innovation_share > 0:
            total_credit = credit.sum(axis=1, keepdims=True)
            shares = np.where(total_credit > 0, credit / np.maximum(total_credit, 1e-12), 1.0 / N)
            prize = rm.innovation_share * pool[:, None] * shares
            pool = (1 - rm.innovation_share) * pool
        reward = split((1 - rm.bonus_share) * pool, accepted) + prize
        if w.bond > 0:
            fined = report_caught | claim_caught
            forfeit = np.where(fined, w.bond * reward, 0.0)
            reward = reward - forfeit + forfeit.sum(axis=1, keepdims=True) / N
        reward[:, 0] += skimmed

        # ---- the bonus reserve and its quarterly release ----
        if rm.bonus_share > 0:
            k = t % (4 * Q)                              # turn within the year
            if k == 0:
                plan_base = throughput.copy() if t == 0 else recent_throughput.copy()
            reserve_year += rm.bonus_share * pool
            ytd_accepted += accepted
            ytd_throughput += throughput
            ytd_plan += plan_base * (1 + rm.plan_growth) ** (k + (0 if t == 0 else 1))
            quarter_stream += accepted.reshape(R, S, M).sum(axis=2)
            if (k + 1) % Q == 0:
                q = (k + 1) // Q                         # quarter just ended, 1 to 4
                on_offer = np.maximum(reserve_year * cum_weights[q - 1] - paid_year - lost_year, 0.0)
                done = ytd_throughput / ytd_plan
                earned = np.clip((done - rm.threshold) / (1 - rm.threshold), 0.0, 1.0)
                payout = earned * on_offer
                if not rm.rollover:
                    lost_year += on_offer - payout
                paid_year += payout
                won = np.zeros((R, N))
                if rm.minigame_share > 0:
                    if prev_quarter_stream is None:
                        prev_quarter_stream = Q * first_stream
                    hit = quarter_stream >= (1 + rm.minigame_growth) * prev_quarter_stream
                    prize = rm.minigame_share * payout / (S * M)
                    won = np.repeat(hit, M, axis=1) * prize[:, None]
                reward = reward + split(payout - won.sum(axis=1), ytd_accepted) + won
                prev_quarter_stream = quarter_stream.copy()
                quarter_stream[:] = 0.0
                if q == 4:                               # year end: the unearned bonus is kept
                    retained += reserve_year - paid_year
                    reserve_year[:] = 0.0; paid_year[:] = 0.0; lost_year[:] = 0.0
                    ytd_accepted[:] = 0.0; ytd_throughput[:] = 0.0; ytd_plan[:] = 0.0
        if t == 0:
            first_stream = accepted.reshape(R, S, M).sum(axis=2)
        history_thr.append(throughput)
        recent_throughput = np.mean(history_thr[-Q:], axis=0)
        cum_reward += reward

        # ---- state update ----
        skill = skill * np.where(found_good & ~meta, 1 + effect, 1.0) * gain
        p_exp = np.clip(p_exp * np.where(found_good & meta, 1 + w.learning_scale * effect, 1.0)
                        * rate_gain, 0.01, 0.9)
        debt = np.maximum(0.0, (1 + w.interest) * debt + w.debt_per_output * total
                          - w.paydown_rate * (paydown * skill).sum(axis=1))
        last_output = total

        out["throughput"][:, t] = throughput
        out["total_output"][:, t] = total
        out["debt"][:, t] = debt
        out["mean_skill"][:, t] = skill.mean(axis=1)
        out["pink_share"][:, t] = 1 - black.mean(axis=1)

        # ---- patient black hats: behave, cash in, get shut out, behave again ----
        waiting = (kind == PATIENT) & ~cashing
        good_turns = np.where(waiting, good_turns + 1, good_turns)
        start = waiting & (good_turns >= w.patience) & (trust_pub >= w.patient_trust)
        stop = cashing & (trust_pub < w.trust_threshold)
        cashing = (cashing | start) & ~stop
        good_turns = np.where(stop, 0, good_turns)

        # ---- strategy switching: copy the hat of a better-paid agent ----
        if drift:
            recent.append(reward)
            if len(recent) > w.imitation_window:
                recent.pop(0)
            avg = np.mean(recent, axis=0)
            if purse is not None:
                avg = purse(reward, report_caught | claim_caught | breach, total)
            peer = (np.arange(N) + r_peer) % N
            other = rows
            if w.imitation_scope == "across":
                other = rng.permutation(R)[:, None]
            elif w.imitation_scope == "both":            # half the time, look outside
                outside = rng.random((R, N)) < 0.5
                other = np.where(outside, rng.permutation(R)[:, None], rows)
            diff = avg[other, peer] - avg
            scale = w.imitation_noise * avg.mean(axis=1, keepdims=True) + 1e-12
            if w.imitation_rule == "fermi":
                p = 1 / (1 + np.exp(-np.clip(diff / scale, -50, 50)))
            else:
                p = np.clip(diff / scale, 0.0, 1.0)
            switch = (r_imit < w.imitation_rate) & (r_switch < p)
            changed = switch & (kind[other, peer] != kind)
            kind = np.where(switch, kind[other, peer], kind)
            cashing = cashing & ~changed
            good_turns = np.where(changed, 0, good_turns)

        if on_turn is not None:
            on_turn(t, {**({} if purse is None else {"savings": purse.savings}), "kind": kind, "skill": skill, "debt": debt, "last_output": last_output,
                        "trust_pub": trust_pub, "trust_priv": trust_priv, "p_exp": p_exp,
                        "cashing": cashing, "good_turns": good_turns, "recent": recent,
                        "throughput": history_thr})

    out["cum_reward"] = cum_reward
    out["retained"] = retained + reserve_year - paid_year    # bonus never paid out
    out["final_skill"] = skill
    out["final_black"] = kind > PINK
    out["final_kind"] = kind
    return out
