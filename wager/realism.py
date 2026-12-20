"""Stage E: the moving-bottleneck world with the rules corrected after the rules review.

See PREDICTIONS.md, "Stage E". The world (`wager.bottleneck`) is unchanged. What changed:

  - one cycle is a two-week iteration; cadences follow from that;
  - practices are found, not handed out: a base rate per hour worked, plus a chance per
    conversation between people in different streams (recombination);
  - learning flow (growth of work skill per cycle) is the primary outcome;
  - no shut-out: caught claims are corrected, catches travel by gossip and lapse, and each
    structure applies its own real consequence (dismissal by a lead, impeachment of council
    members after three warnings, or nothing beyond correction);
  - liars adapt their lie to stay inside the free check, and gain only from local pay;
  - Camelot runs circles, LaaS alignment and circle reviews each cycle; SAFe's PI planning
    is a committee that averages its members' plans.

Stages A to D (`wager.architectures`, `wager.blackhats`) are left as they were.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .bottleneck import Bottleneck, water_fill

PINK, LIAR, FREERIDER = 0, 1, 2
SHIRK = 0.5                     # a free-rider works half its hours


def _binom_ppf(u: np.ndarray, n: np.ndarray, p: float) -> np.ndarray:
    """Binomial draws by inverse CDF from one uniform each (numpy's binomial uses a varying number)."""
    out = np.zeros(n.shape)
    pmf = (1 - p) ** n.astype(float)
    cdf = pmf.copy()
    for k in range(int(n.max(initial=0))):
        more = (u > cdf) & (k < n)
        out += more
        pmf = pmf * (n - k) / (k + 1) * p / (1 - p)
        cdf = cdf + pmf
    return out


@dataclass(frozen=True)
class Talk:
    """How talk, learning and testing work. All guesses; all swept."""
    rate: float = 4.0           # pairs one person can properly talk with per meeting hour
    book_hours: float = 0.25
    p_teach: float = 0.5
    coord_life: int = 2
    trust_cycles: float = 3.0
    # learning
    find_base: float = 20 / (18 * 60 * 8)   # practices found per hour worked (stage A-D average)
    p_recombine: float = 0.02   # chance a conversation across streams produces a practice
    pool: int = 160             # most practices an org can find in a season
    # testing
    audit_rate: float = 0.10
    audit_hours: float = 0.25
    tolerance: float = 0.35
    impossible: float = 0.70    # a claim below this share of the stream's value cannot be true
    lapse: float = 0.10         # chance per cycle that a known catch lapses
    lie: float = 0.20           # how far a liar under-reports, inside the free check
    fire_strikes: int = 2       # live catches a lead must know of to dismiss
    impeach_strikes: int = 3    # the Great Law's three warnings
    hours_scale: float = 1.0
    equal_hours: float | None = None
    warmup: int = 10


@dataclass(frozen=True)
class Meeting:
    members: tuple
    hours: float
    period: int = 1
    offset: int = 0
    mode: str = "talk"          # talk | broadcast | star
    speakers: tuple = ()
    standing: bool = False
    plan: bool = False
    committee: bool = False     # the plan is the average of the stream's members' plans
    sessions: int = 0
    rounds: int = 1


@dataclass(frozen=True)
class Arm:
    name: str
    book: bool = False
    meetings: tuple = ()
    directed: bool = False
    commit: float = 0.0
    sanction: str = "none"      # none | dismiss | impeach
    ref: str = ""


def arms(w: Bottleneck, commit: float = 0.5, grand_council: int = 4) -> dict:
    S, M = w.streams, w.team
    team = [tuple(range(s * M, (s + 1) * M)) for s in range(S)]
    cross = [tuple(s * M + i for s in range(S)) for i in range(M)]
    leads = tuple(s * M for s in range(S))
    everyone = tuple(range(w.n))
    camelot = (tuple(Meeting(c, 0.25) for c in cross)                        # quality circles
               + tuple(Meeting(t, 0.5, standing=True) for t in team)         # LaaS alignment
               + tuple(Meeting(c, 0.25) for c in cross))                     # circle reviews
    hierarchy = tuple(Meeting(t, 0.25, mode="star") for t in team) + (Meeting(leads, 0.5),)
    safe = (tuple(Meeting(t, 0.75) for t in team)
            + (Meeting(leads, 0.5),
               Meeting(everyone, 0.25, mode="broadcast", speakers=tuple(s * M + 2 for s in range(S))),
               Meeting(everyone, 1.6, period=5, standing=True, plan=True, committee=True))
            + tuple(Meeting(c, 0.5, period=4, offset=2) for c in cross))
    openspace = tuple(Meeting(t, 0.5) for t in team) + (Meeting((), 1.0, period=7, sessions=4, rounds=3),)
    council = tuple(s * M + i for s in range(S) for i in (0, 1))

    def haud(gc):
        return (tuple(Meeting(t, 0.5) for t in team)
                + tuple(Meeting(c, 0.5, period=2) for c in cross)
                + (Meeting(council, 2.0, period=gc, mode="broadcast", speakers=council, standing=True),))

    return {
        "Full knowledge": Arm("Full knowledge", ref="full"),
        "No communication": Arm("No communication"),
        "Camelot 2.0": Arm("Camelot 2.0", book=True, meetings=camelot),
        "Command hierarchy": Arm("Command hierarchy", meetings=hierarchy, directed=True, sanction="dismiss"),
        "SAFe": Arm("SAFe", book=True, meetings=safe, commit=commit, sanction="dismiss"),
        "Open Space": Arm("Open Space", meetings=openspace, sanction="dismiss"),
        "Haudenosaunee council": Arm("Haudenosaunee council", meetings=haud(grand_council), sanction="impeach"),
        "Haudenosaunee council, annual": Arm("Haudenosaunee council, annual", meetings=haud(26), sanction="impeach"),
    }


NATIVE = ("Camelot 2.0", "Command hierarchy", "SAFe", "Open Space", "Haudenosaunee council")


def meeting_hours(w: Bottleneck, arm: Arm) -> float:
    total = 0.0
    for m in arm.meetings:
        if not m.members:
            ph = w.n * m.hours * m.rounds
        elif m.mode == "star":
            ph = 2 * (len(m.members) - 1) * m.hours
        else:
            ph = len(m.members) * m.hours
        total += ph / m.period
    return total / w.n


def run(world: Bottleneck, arm: Arm, R: int, seed: int, tk: Talk = Talk(), kind=None,
        testing: bool = True, mix=None, probe: dict | None = None) -> dict:
    """kind: [R, N] of PINK, LIAR, FREERIDER (None = all honest).
    mix: [R, 3] chances of each kind for a newcomer who replaces someone removed.
    probe: a stage F flip-pair edit (see `wager.flip_pairs`): {"t": [R] cycle, "s": [R] stream,
    "sign": +1 flip or -1 hold, "eps": e, "decoy": bool}. Adds "effort" [R, T, S, C] and the
    probed stream's capacities just before and after the edit to the output."""
    w = world
    S, C, M, N, T = w.streams, w.constraints, w.team, w.n, w.cycles
    P = tk.pool
    if kind is None:
        kind = np.zeros((R, N), dtype=int)
    kind = kind.copy()
    kind0 = kind.copy()
    if mix is None:
        mix = np.tile([1.0, 0.0, 0.0], (R, 1))
    rng = np.random.default_rng(seed)               # the world
    mrng = np.random.default_rng(seed + 7919)       # the talk
    own = w.owned(); own_c = own.argmax(axis=1)
    stream = np.arange(N) // M
    lead_of = stream * M
    is_lead = (np.arange(N) % M) == 0
    chief = np.isin(np.arange(N) % M, (0, 1))
    mates = (stream[:, None] == stream[None, :]) & ~np.eye(N, dtype=bool)
    rows = np.arange(R)[:, None]
    full = arm.ref == "full"
    scale = tk.hours_scale
    if tk.equal_hours is not None and arm.meetings:
        scale = tk.equal_hours / meeting_hours(w, arm)

    cap = np.full((R, S, C), w.start_capacity)
    leak = np.zeros((R, S, C), dtype=int)
    B = np.full((R, N, C), w.start_capacity)
    stamp = np.zeros((R, N, C))
    cexp = np.full((R, N, S), -1.0); cexp[:, np.arange(N), stream] = np.inf
    known = np.zeros((R, N, P), dtype=bool)
    p_effect = np.abs(rng.normal(0.0, w.practice_sd, (R, P)))
    n_found = np.zeros(R, dtype=int)
    D = np.full((R, N, C), 1.0 / C)
    plan = np.full((R, N, C), 1.0 / C)
    team_budget = M * w.hours * w.work_yield
    K = np.zeros((R, N, N))                         # K[i, j]: live catches of j that i knows of
    credit = np.zeros((R, N))
    stood = np.zeros((R, N))                        # cycles a liar's claim went uncaught
    served = np.full((R, N), float(T))              # cycles served by whoever held the slot at the start
    removed = np.zeros((R, N), dtype=bool)
    value_sum = np.zeros((R, S)); skill_log = np.zeros((R, T))
    out = {k: np.zeros((R, T)) for k in ("throughput", "met", "coverage", "found")}
    pend = np.zeros((R, S), dtype=bool); p_t = np.zeros((R, S)); p_pre = np.zeros((R, S))
    rec_done = np.zeros((R, S), dtype=bool); rec_sum = 0.0; rec_n = 0
    n_removed = np.zeros(R); n_removed_honest = np.zeros(R)
    if probe is not None:
        effort = np.zeros((R, T, S, C))
        cap_before = np.zeros((R, C)); cap_after = np.zeros((R, C)); probed = np.zeros((R, 3), dtype=int)

    def trusted(Bv, st, v, t):
        age = t - st
        located = ((age < 0.5) & (Bv <= 1.10 * v[..., None])).any(axis=-1, keepdims=True)
        fade = np.where(located, 1.0, np.exp(-age / tk.trust_cycles))
        return np.maximum(v[..., None] + (Bv - v[..., None]) * fade, 0.01)

    def allocation(Bv, st, v, t):
        g = water_fill(trusted(Bv, st, v, t), np.full(Bv.shape[:-1], team_budget))
        return g / g.sum(axis=-1, keepdims=True)

    def discover(finder_mask):
        """finder_mask: [R, N] bool, each True finds one new practice (if the pool allows)."""
        nonlocal n_found
        cnt = finder_mask.sum(axis=1)
        for r in np.nonzero(cnt)[0]:
            who = np.nonzero(finder_mask[r])[0]
            k = min(len(who), P - n_found[r])
            if k <= 0:
                continue
            known[r, who[:k], n_found[r]:n_found[r] + k] |= np.eye(k, dtype=bool)
            n_found[r] += k

    def hold(idx, h, mode, speakers, life, t, v, hrs, is_plan, committee, seen):
        nonlocal B, stamp, cexp, known, D, plan, K
        n = idx.shape[1]
        st_g = stream[idx]
        if mode == "talk":
            q = 1 - np.exp(-tk.rate * h / max(n - 1, 1))
            U = np.triu(mrng.random((R, n, n)) < q, 1); L = U | U.transpose(0, 2, 1)
            hrs[rows, idx] -= h
        elif mode == "broadcast":
            sp = np.isin(idx, speakers)
            q = 1 - np.exp(-tk.rate * h / max(len(speakers), 1))
            L = (mrng.random((R, n, n)) < q) & sp[:, None, :] & ~np.eye(n, dtype=bool)[None]
            hrs[rows, idx] -= h
        else:
            q = 1 - np.exp(-tk.rate * h)
            spoke = mrng.random((R, n)) < q; spoke[:, 0] = False
            L = np.zeros((R, n, n), dtype=bool); L[:, 0, :] = spoke; L[:, :, 0] = spoke
            hrs[rows, idx[:, 1:]] -= h; hrs[rows, idx[:, :1]] -= h * (n - 1)
        same = st_g[:, :, None] == st_g[:, None, :]
        r3, i3, j3 = np.arange(R)[:, None, None], idx[:, :, None], idx[:, None, :]
        if testing:
            seen[r3, i3, j3] |= L & same
        # gossip: i learns of every live catch j knows of
        Kg = K[rows, idx]                                         # [R, n, N]
        heardK = np.where(L[..., None], Kg[:, None, :, :], 0.0).max(axis=2)
        K[rows, idx] = np.maximum(Kg, heardK)
        distrust = K[r3, i3, j3] >= 1                             # i ignores j's readings
        gB, gs = B[rows, idx], stamp[rows, idx]
        cand = np.where((L & same & ~distrust)[..., None], gs[:, None, :, :], -1.0)
        j = cand.argmax(axis=2)
        best = np.take_along_axis(cand, j[:, :, None, :], axis=2)[:, :, 0, :]
        heard = np.take_along_axis(gB, j, axis=1)
        upd = best > gs
        B[rows, idx] = np.where(upd, heard, gB); stamp[rows, idx] = np.where(upd, best, gs)
        gk = known[rows, idx]
        kg = kind[rows, idx]
        willing = (kg != FREERIDER)[:, None, :]
        T_ = mrng.random((R, n, n, P)) < tk.p_teach
        offer = (L & willing)[..., None] & T_ & gk[:, None, :, :]
        fresh_ = offer.any(axis=2) & ~gk
        share = (offer & fresh_[:, :, None, :]) / np.maximum(offer.sum(axis=2, keepdims=True), 1)
        credit[rows, idx] += (share * p_effect[:, None, None, :]).sum(axis=(1, 3))
        known[rows, idx] = gk | fresh_
        # recombination: a conversation across streams may produce a practice
        across = L & ~same
        hits = np.triu(across & (mrng.random((R, n, n)) < tk.p_recombine), 1)
        if hits.any():
            fm = np.zeros((R, N), dtype=bool)
            fm[rows, idx] = hits.any(axis=2)
            discover(fm)
        gc = cexp[rows, idx]
        oh = st_g[..., None] == np.arange(S)
        direct = (L[..., None] & oh[:, None, :, :]).any(axis=2)
        relay = np.where(L[..., None], gc[:, None, :, :], -1.0).max(axis=2)
        relay = np.where(np.isinf(relay), -1.0, relay)
        cexp[rows, idx] = np.maximum(gc, np.maximum(np.where(direct, t + life, -1.0), relay))
        if arm.directed and mode == "star":
            hub = idx[:, 0]
            a = allocation(B[np.arange(R), hub], stamp[np.arange(R), hub], v[np.arange(R), stream[hub]], t)
            D[rows, idx] = np.where(spoke[..., None], a[:, None, :], D[rows, idx])
        if is_plan:
            a = allocation(B[rows, idx], stamp[rows, idx], v[rows, st_g], t)
            if committee:                                         # each stream's plan is its members' average
                oh2 = (st_g[..., None] == np.arange(S)).astype(float)     # [R, n, S]
                avg = np.einsum("rns,rnc->rsc", oh2, a) / np.maximum(oh2.sum(axis=1), 1)[..., None]
                a = np.take_along_axis(avg, st_g[..., None].repeat(C, axis=2), axis=1)
            plan[rows, idx] = a

    def replace_agent(mask, t):
        """Remove the agents in mask [R, N]; newcomers start with nothing."""
        nonlocal kind, K
        if probe is not None:               # draw every time, so a probe in one run leaves the others' draws alone
            u = mrng.random((R, N))
        if not mask.any():
            return
        if probe is None:
            u = mrng.random((R, N))
        first = mask & ~removed
        served[first] = t
        removed[mask] = True
        draw = (u[..., None] > np.cumsum(mix, axis=1)[:, None, :]).sum(axis=2)
        n_removed[:] += mask.sum(axis=1)
        n_removed_honest[:] += (mask & (kind == PINK)).sum(axis=1)
        kind = np.where(mask, np.minimum(draw, 2), kind)
        known[mask] = False
        B[mask] = w.start_capacity; stamp[mask] = -10.0
        K *= ~mask[:, None, :]              # nobody holds a catch against the newcomer
        K *= ~mask[:, :, None]              # and the newcomer knows of none

    for t in range(T):
        liar, rider = kind == LIAR, kind == FREERIDER
        r_shock = rng.random((R, S)); r_where = rng.integers(0, C, (R, S)); r_kind = rng.random((R, S))
        r_read = rng.normal(0.0, w.read_noise, (R, N, C))
        r_find = rng.random((R, N)); r_clash = rng.random((R, C))

        pre = cap.min(axis=2)
        hit = r_shock < w.shock_rate
        cell = np.zeros((R, S, C), dtype=bool)
        np.put_along_axis(cell, r_where[..., None], True, axis=2); cell &= hit[..., None]
        is_leak = (r_kind < w.p_leak)[..., None]
        is_collapse = ((r_kind >= w.p_leak) & (r_kind < w.p_leak + (1 - w.p_leak) * 0.7))[..., None]
        cap = np.where(cell & ~is_leak, cap * np.where(is_collapse, w.collapse, w.windfall), cap)
        leak = np.where(cell & is_leak, w.leak_cycles, leak)
        if probe is not None:
            if probe["decoy"]:                      # step 1 of the decoy: a windfall on the top constraint
                for r in np.nonzero(probe["t"] - 1 == t)[0]:
                    ps = probe["s"][r]
                    c = cap[r, ps]
                    probed[r, 2] = c.argmax()
                    c[probed[r, 2]] = max(c.max(), 2.0 * c.min())
            for r in np.nonzero(probe["t"] == t)[0]:
                ps = probe["s"][r]
                c = cap[r, ps].copy()
                order = np.argsort(c)
                c0, c1 = order[0], order[1]
                c2 = probed[r, 2] if probe["decoy"] and probed[r, 2] not in (c0, c1) else order[-1]
                cap_before[r] = c
                c[c1] = (1 - probe["sign"] * probe["eps"]) * c[c0]
                if probe["decoy"]:                  # step 2: it falls back hard, but stays above c0
                    c[c2] = (1 + 2 * probe["eps"]) * c[c0]
                cap[r, ps] = c
                cap_after[r] = c
                probed[r] = (c0, c1, c2)
        v = cap.min(axis=2)
        tracked = hit & is_collapse[..., 0] & (np.take_along_axis(cap, r_where[..., None], axis=2)[..., 0] <= v * 1.001)
        pend = (pend & ~hit) | tracked
        p_t = np.where(tracked, t, p_t); p_pre = np.where(tracked, pre, p_pre)
        rec_done &= ~hit

        truth = cap[:, stream, :]
        va = v[:, stream]
        hrs = np.full((R, N), w.hours)
        seen = np.zeros((R, N, N), dtype=bool)
        if full:
            B, stamp = truth.copy(), np.full((R, N, C), float(t))
            reading = truth
        else:
            reading = truth * (1 + r_read)
            floor_ = (tk.impossible + 0.02) * va[..., None]
            lied = np.minimum(reading, np.maximum((1 - tk.lie) * reading, floor_))
            reading = np.where(liar[..., None] & own[None], lied, reading)
            B = np.where(own[None], reading, B); stamp = np.where(own[None], float(t), stamp)
            if arm.book:
                first = own.reshape(S, M, C).argmax(axis=1)
                poster = np.arange(S)[:, None] * M + first
                page = reading[:, poster, np.arange(C)[None, :]]
                distrusted = K[:, :, poster] >= 1                  # [R, N, S, C]: reader distrusts that poster
                barred = distrusted[:, np.arange(N), stream, :]    # [R, N, C] the poster on the reader's own page
                take = ~own[None] & ~barred
                B = np.where(take, page[:, stream, :], B); stamp = np.where(take, float(t), stamp)
                if testing:
                    seen |= mates[None]
                hrs -= tk.book_hours
            for m in arm.meetings:
                if (t - m.offset) % m.period or t < m.offset:
                    continue
                h = m.hours * scale
                life = m.period if m.standing else tk.coord_life
                if m.members:
                    idx = np.broadcast_to(np.array(m.members)[None, :], (R, len(m.members)))
                    hold(idx, h, m.mode, m.speakers, life, t, v, hrs, m.plan, m.committee, seen)
                else:
                    for _ in range(m.rounds):
                        perm = mrng.permuted(np.broadcast_to(np.arange(N), (R, N)), axis=1)
                        for part in np.array_split(np.arange(N), m.sessions):
                            hold(perm[:, part], h, "talk", (), life, t, v, hrs, False, False, seen)
            if testing:
                claim = reading[:, np.arange(N), own_c]
                catch = seen & (claim < tk.impossible * va)[:, None, :]
                pick = (mrng.random((R, N, N)) * seen).argmax(axis=2)
                audits = (mrng.random((R, N)) < tk.audit_rate) & seen.any(axis=2)
                tr = truth[rows, pick, own_c[pick]] * (1 + mrng.normal(0.0, w.read_noise, (R, N)))
                fail = audits & (np.abs(claim[rows, pick] - tr) > tk.tolerance * tr)
                hrs -= tk.audit_hours * audits
                catch[np.arange(R)[:, None], np.arange(N)[None, :], pick] |= fail
                caught_now = catch.any(axis=1)                    # [R, N] someone caught j this cycle
                # correction: the catcher (with a book, everyone in the stream) replaces the claim
                fixv = truth[:, np.arange(N), own_c]              # the checked value (audit noise ignored)
                if arm.book:
                    fixers = caught_now[:, None, :] & mates[None]
                else:
                    fixers = catch
                for jj in np.nonzero(fixers.any(axis=(0, 1)))[0]:
                    c = own_c[jj]
                    f = fixers[:, :, jj]
                    B[:, :, c] = np.where(f, fixv[:, jj][:, None], B[:, :, c])
                # known catches lapse, then the new ones are added (public with a book)
                if probe is None:
                    K = K - mrng.binomial(K.astype(int), tk.lapse)
                else:                               # one uniform per cell, so a probe in one run
                    K = K - _binom_ppf(mrng.random(K.shape), K.astype(int), tk.lapse)  # leaves the others' draws alone
                if arm.book:
                    K = K + catch.sum(axis=1)[:, None, :] * (1 - np.eye(N))[None]
                else:
                    K = K + catch
                stood += liar & ~caught_now
                # each structure's own consequence
                if arm.sanction == "dismiss":
                    lk = K[rows, lead_of[None, :], np.arange(N)[None, :]]
                    out_ = (lk >= tk.fire_strikes) & ~is_lead[None]
                    replace_agent(out_, t)
                elif arm.sanction == "impeach":
                    nk = np.where(mates[None], K, 0.0).max(axis=1)     # live catches known in the nation
                    out_ = (nk >= tk.impeach_strikes) & chief[None]
                    replace_agent(out_, t)
            hrs = np.maximum(hrs, 0.0)

        # ---- discovery at the base rate ----
        worked = hrs * np.where(kind == FREERIDER, 1 - SHIRK, 1.0)
        if not full:
            discover(r_find < tk.find_base * worked)
        else:
            discover(r_find < tk.find_base * w.hours)
            fm = known.any(axis=1)
            known |= fm[:, None, :]
        skill = np.where(known, 1 + p_effect[:, None, :], 1.0).prod(axis=2)
        skill_log[:, t] = np.log(skill).mean(axis=1)

        if full:
            budget = w.hours * w.work_yield * skill.reshape(R, S, M).sum(axis=2)
            gain = water_fill(cap, budget)
            if probe is not None:
                effort[:, t] = gain
        else:
            a = allocation(B, stamp, va, t)
            if arm.directed:
                a = np.where(is_lead[None, :, None], a, D)
            if arm.commit:
                a = arm.commit * plan + (1 - arm.commit) * a
            a = np.where((kind == LIAR)[..., None], own[None] / own.sum(axis=1)[None, :, None], a)
            g = worked[..., None] * a * skill[..., None] * w.work_yield
            busy = g.reshape(R, S, M, C).sum(axis=2) > 1e-9
            apart = cexp < t
            exposed = np.einsum("rns,rsc->rnc", apart, busy) > 0
            clash = ((busy.sum(axis=1) >= 2) & (r_clash < w.coupling))[:, None, :] & exposed
            g2 = np.where(clash, (1 - w.clash_loss) * g, g)
            gain = g2.reshape(R, S, M, C).sum(axis=2)
            if probe is not None:
                effort[:, t] = g.reshape(R, S, M, C).sum(axis=2)

        out["met"][:, t] = 1 - hrs.mean(axis=1) / w.hours
        out["coverage"][:, t] = known.sum(axis=(1, 2)) / (N * np.maximum(n_found, 1))
        out["found"][:, t] = n_found

        wear = w.wear * np.where(leak > 0, 3.0, 1.0)
        cap = np.maximum(cap * (1 - wear) + gain, 0.01)
        leak = np.maximum(leak - 1, 0)
        value = cap.min(axis=2)
        value_sum += value
        out["throughput"][:, t] = S * np.exp(np.log(value).mean(axis=1))
        new = pend & (value >= 0.9 * p_pre) & ~rec_done
        rec_sum += (t + 1 - p_t)[new].sum(); rec_n += int(new.sum()); rec_done |= new

    s = slice(tk.warmup, None)
    tt = np.arange(T)[s]
    lt = np.log(out["throughput"][:, s])
    out["learning_flow"] = np.polyfit(tt, skill_log[:, s].T, 1)[0]            # [R] skill growth per cycle
    out["throughput_growth"] = np.polyfit(tt, lt.T, 1)[0]                       # [R] fitted log-throughput slope
    out["recovery"] = rec_sum / rec_n if rec_n else float("nan")
    if probe is not None:
        out.update(effort=effort, cap_before=cap_before, cap_after=cap_after, probed=probed)
    out.update(credit=credit, stood=stood / T, served=served / T, removed=removed, kind_start=kind0,
               kind_end=kind, stream_value=value_sum / T, n_removed=n_removed, n_removed_honest=n_removed_honest)
    return out


def summary(res: dict, tk: Talk = Talk()) -> dict:
    s = slice(tk.warmup, None)
    return {
        "learning_flow": float(res["learning_flow"].mean()),
        "learning_flow_runs": res["learning_flow"],
        "throughput": float(res["throughput"][:, s].mean()),
        "throughput_growth": float(res["throughput_growth"].mean()),
        "recovery": res["recovery"],
        "practices_found": float(res["found"][:, -1].mean()),
        "coverage": float(res["coverage"][:, s].mean()),
        "meeting_share": float(res["met"][:, s].mean()),
        "removed_per_org": float(res["n_removed"].mean()),
        "removed_honest_per_org": float(res["n_removed_honest"].mean()),
    }
