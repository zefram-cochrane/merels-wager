"""Organization architectures in the moving-bottleneck world.

The world is `wager.bottleneck`. An architecture may set only four things:
who can read an open book, who meets whom for how long, who decides where an
agent works, and (not used at this stage) how people are paid. Agents here are
honest and rule-based, so this module tests communication structure, visibility,
decision rights and meeting cost, and nothing else.

What every agent can do, in every architecture:
  - measure the one constraint it owns, with noise;
  - see its own stream's value (so it can tell whether the bottleneck is one
    it knows about);
  - hold a belief about each constraint of its stream, with the cycle the
    reading was taken; trust in a reading fades with age;
  - spend its working hours as its share of the best plan for its beliefs,
    unless its architecture has somebody else decide.

What a meeting does: each pair that gets to talk (a "link") passes fresher
readings between teammates, teaches practices, and lets people in different
streams coordinate their changes for a few cycles. Coordination is carried
second-hand too. Hours in meetings come out of the same 8.

Every number in `Engine` and in the arms is a guess. They are swept, not trusted.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

from .bottleneck import Bottleneck, water_fill


@dataclass(frozen=True)
class Engine:
    """How talk works. All guesses; all swept."""

    rate: float = 4.0          # pairs one person can properly talk with per meeting hour
    book_hours: float = 0.25   # hours a cycle to read and post to an open book
    p_teach: float = 0.5       # chance a link passes on any one practice
    coord_life: int = 2        # cycles a coordination between two streams stays good
    trust_cycles: float = 3.0  # an old reading is trusted less: e-folding age in cycles
    audit_rate: float = 0.10   # testing: chance per cycle that an agent re-measures one claim it has seen
    audit_hours: float = 0.25
    tolerance: float = 0.35    # an audit gap above this is a catch
    impossible: float = 0.70   # a claim below this share of the stream's value cannot be true
    strikes: int = 2           # catches before someone is shut out
    forgive: float = 0.0       # if set, each catch lapses with chance 1/forgive per cycle
    second_opinion: bool = False   # a public shut-out needs live catches from two different people
    hours_scale: float = 1.0   # multiplies every meeting's hours
    equal_hours: float | None = None   # if set, every arm's meetings are scaled to this many hours per agent per cycle
    warmup: int = 10           # cycles left out of the averages


@dataclass(frozen=True)
class Meeting:
    members: tuple             # agent indices, or () for random sessions of the whole org
    hours: float               # per member (per spoke in a star; the hub pays for every spoke)
    period: int = 1
    offset: int = 0
    mode: str = "talk"         # "talk": everyone converses; "broadcast": speakers speak, all hear;
                               # "star": the first member talks with each other member one to one
    speakers: tuple = ()       # for broadcast
    standing: bool = False     # agreements made here hold until the next occurrence
    plan: bool = False         # members commit to a plan here
    sessions: int = 0          # for random sessions: sessions per round
    rounds: int = 1
    consent: bool = False      # decides by consent: one hostage-taker blocks its agreements


@dataclass(frozen=True)
class Arm:
    name: str
    book: bool = False
    meetings: tuple = ()
    directed: bool = False     # members work where their lead last told them
    commit: float = 0.0        # share of hours bound to the plan made at the last planning meeting
    ref: str = ""              # "full": full knowledge; "pooled": full knowledge and effort moves across streams
    note: str = ""


# ---------------------------------------------------------------- the arms
def arms(w: Bottleneck, commit: float = 0.5) -> dict:
    S, M = w.streams, w.team
    team = [tuple(range(s * M, (s + 1) * M)) for s in range(S)]
    cross = [tuple(s * M + i for s in range(S)) for i in range(M)]   # one from each stream
    leads = tuple(s * M for s in range(S))
    everyone = tuple(range(w.n))

    camelot = (tuple(Meeting(c, 0.5, consent=True) for c in cross)             # cross-team tables, every cycle
               + tuple(Meeting(t, 0.5, period=2, consent=True) for t in team)) # team tables, every other cycle
    hierarchy = (tuple(Meeting(t, 0.25, mode="star") for t in team)  # one-to-ones with the lead
                 + (Meeting(leads, 0.5),))                           # the leads' meeting
    safe = (tuple(Meeting(t, 0.75) for t in team)                    # team events
            + (Meeting(leads, 0.5),                                  # ART sync
               Meeting(everyone, 0.25, mode="broadcast",             # system demo
                       speakers=tuple(s * M + 2 for s in range(S))),
               Meeting(everyone, 1.6, period=5, standing=True, plan=True))   # PI planning
            + tuple(Meeting(c, 0.5, period=4, offset=2) for c in cross))     # communities of practice
    openspace = (tuple(Meeting(t, 0.5) for t in team)
                 + (Meeting((), 1.0, period=10, sessions=4, rounds=3),))     # the Open Space event
    council = tuple(s * M + i for s in range(S) for i in (0, 1))
    haud = (tuple(Meeting(t, 0.5, consent=True) for t in team)       # each nation's own council
            + tuple(Meeting(c, 0.5, period=2, consent=True) for c in cross)   # clans cut across the nations
            + (Meeting(council, 2.0, period=5, mode="broadcast",     # Grand Council: each speaks in turn
                       speakers=council, standing=True, consent=True),))

    out = {
        "Full knowledge": Arm("Full knowledge", ref="full"),
        "Full knowledge, effort moves across streams": Arm("Full knowledge, effort moves across streams", ref="pooled"),
        "No communication": Arm("No communication"),
        "Open book only": Arm("Open book only", book=True),
        "Camelot 2.0": Arm("Camelot 2.0", book=True, meetings=camelot),
        "Camelot 2.0, no book": Arm("Camelot 2.0, no book", meetings=camelot),
        "Command hierarchy": Arm("Command hierarchy", meetings=hierarchy, directed=True),
        "Command hierarchy + open book": Arm("Command hierarchy + open book", book=True, meetings=hierarchy, directed=True),
        "SAFe as published": Arm("SAFe as published", book=True, meetings=safe, commit=commit),
        "Open Space": Arm("Open Space", meetings=openspace),
        "Open Space + open book": Arm("Open Space + open book", book=True, meetings=openspace),
        "Haudenosaunee council": Arm("Haudenosaunee council", meetings=haud),
        "Haudenosaunee council + open book": Arm("Haudenosaunee council + open book", book=True, meetings=haud),
    }
    return out


NATIVE = ("Camelot 2.0", "Command hierarchy", "SAFe as published", "Open Space", "Haudenosaunee council")
WITH_BOOK = ("Camelot 2.0", "Command hierarchy + open book", "SAFe as published",
             "Open Space + open book", "Haudenosaunee council + open book")


def meeting_hours(w: Bottleneck, arm: Arm) -> float:
    """Average meeting hours per agent per cycle at scale 1, without the book."""
    total = 0.0
    for m in arm.meetings:
        if not m.members:
            person_hours = w.n * m.hours * m.rounds
        elif m.mode == "star":
            person_hours = 2 * (len(m.members) - 1) * m.hours
        else:
            person_hours = len(m.members) * m.hours
        total += person_hours / m.period
    return total / w.n


# ---------------------------------------------------------------- the engine
PINK, LIAR, FREERIDER, CARTEL, VETO = 0, 1, 2, 3, 4
LIE, SHIRK = 0.6, 0.5          # a liar reports 60% of its reading; a free-rider works half its hours


def run_arm(world: Bottleneck, arm: Arm, R: int, seed: int, eng: Engine = Engine(), kind=None,
            testing: bool = False) -> dict:
    """kind: [R, N] of PINK, LIAR, FREERIDER, CARTEL, VETO; None means everyone is honest."""
    w = world
    if kind is None:
        kind = np.zeros((R, world.n), dtype=int)
    liar, rider, cartel, veto = (kind == k for k in (LIAR, FREERIDER, CARTEL, VETO))
    credit = np.zeros((R, world.n))               # gain adopters saw from practices each agent taught
    NN = world.n
    mates = (np.arange(NN)[:, None] // world.team == np.arange(NN)[None, :] // world.team) & ~np.eye(NN, dtype=bool)
    caught = np.zeros((R, NN, NN), dtype=int)     # caught[i, j]: times i has caught j
    shut = np.zeros((R, NN, NN), dtype=bool)      # shut[i, j]: i has shut j out
    seen = np.zeros((R, NN, NN), dtype=bool)      # seen[i, j]: i saw j's claim this cycle
    shut_sum = np.zeros((R, NN)); own_c = world.owned().argmax(axis=1)
    own_sum = np.zeros((R, world.n)); value_sum = np.zeros((R, world.streams))
    S, C, M, N, T, P = w.streams, w.constraints, w.team, w.n, w.cycles, w.practices
    rng = np.random.default_rng(seed)             # the world: identical draws for every arm
    mrng = np.random.default_rng(seed + 7919)     # the talk
    own = w.owned()
    stream = np.arange(N) // M
    is_lead = (np.arange(N) % M) == 0
    rows = np.arange(R)[:, None]
    full = arm.ref in ("full", "pooled")

    scale = eng.hours_scale
    if eng.equal_hours is not None and arm.meetings:
        scale = eng.equal_hours / meeting_hours(w, arm)

    cap = np.full((R, S, C), w.start_capacity)
    leak = np.zeros((R, S, C), dtype=int)
    B = np.full((R, N, C), w.start_capacity)      # beliefs about the agent's own stream
    stamp = np.zeros((R, N, C))                   # cycle each belief was read
    cexp = np.full((R, N, S), -1.0)               # coordinated with stream s until this cycle
    cexp[:, np.arange(N), stream] = np.inf
    known = np.zeros((R, N, P), dtype=bool)
    D = np.full((R, N, C), 1.0 / C)               # the lead's last instruction
    plan = np.full((R, N, C), 1.0 / C)            # the last plan committed to
    p_effect = np.abs(rng.normal(0.0, w.practice_sd, (R, P)))
    p_finder = rng.integers(0, N, (R, P))
    p_cycle = rng.integers(0, T, (R, P))
    team_budget = M * w.hours * w.work_yield

    out = {k: np.zeros((R, T)) for k in ("throughput", "focus", "lost", "met", "coverage", "coordinated")}
    # one tracked collapse per stream at a time: how long news, response and recovery take
    pend = np.zeros((R, S), dtype=bool); p_cell = np.zeros((R, S), dtype=int)
    p_t = np.zeros((R, S)); p_pre = np.zeros((R, S))
    done = {k: np.zeros((R, S), dtype=bool) for k in ("news", "response", "recovery")}
    lag_sum = {k: 0.0 for k in done}; lag_n = {k: 0 for k in done}

    def trusted(Bv, st, v, t):
        """Beliefs as acted on: an old reading drifts toward 'could be the bottleneck'."""
        age = t - st
        fresh = age < 0.5
        located = (fresh & (Bv <= 1.10 * v[..., None])).any(axis=-1, keepdims=True)
        fade = np.where(located, 1.0, np.exp(-age / eng.trust_cycles))
        return np.maximum(v[..., None] + (Bv - v[..., None]) * fade, 0.01)

    def allocation(Bv, st, v, t):
        g = water_fill(trusted(Bv, st, v, t), np.full(Bv.shape[:-1], team_budget))
        return g / g.sum(axis=-1, keepdims=True)

    def hold(idx, h, mode, speakers, life, t, v, hrs, is_plan, consent=False):
        """One meeting. idx: [R, n] agent indices."""
        nonlocal B, stamp, cexp, known, D, plan
        n = idx.shape[1]
        st_g = stream[idx]                                       # [R, n]
        if mode == "talk":
            q = 1 - np.exp(-eng.rate * h / max(n - 1, 1))
            U = np.triu(mrng.random((R, n, n)) < q, 1)
            L = U | U.transpose(0, 2, 1)
            hrs[rows, idx] -= h
        elif mode == "broadcast":
            sp = np.isin(idx, speakers)                          # [R, n]
            q = 1 - np.exp(-eng.rate * h / max(len(speakers), 1))
            L = (mrng.random((R, n, n)) < q) & sp[:, None, :] & ~np.eye(n, dtype=bool)[None]
            hrs[rows, idx] -= h
        else:                                                    # star: first member is the hub
            q = 1 - np.exp(-eng.rate * h)
            spoke = mrng.random((R, n)) < q
            spoke[:, 0] = False
            L = np.zeros((R, n, n), dtype=bool)
            L[:, 0, :] = spoke; L[:, :, 0] = spoke
            hrs[rows, idx[:, 1:]] -= h
            hrs[rows, idx[:, :1]] -= h * (n - 1)
        if n * n * P:
            T_ = mrng.random((R, n, n, P)) < eng.p_teach
        # i receives from j when L[i, j]
        same = st_g[:, :, None] == st_g[:, None, :]
        r3, i3, j3 = np.arange(R)[:, None, None], idx[:, :, None], idx[:, None, :]
        sg = shut[r3, i3, j3]                                    # i has shut j out
        if testing:
            seen[r3, i3, j3] |= L & same
        gB, gs = B[rows, idx], stamp[rows, idx]                  # [R, n, C]
        cand = np.where((L & same & ~sg)[..., None], gs[:, None, :, :], -1.0)   # [R, i, j, C]
        j = cand.argmax(axis=2)                                  # [R, i, C]
        best = np.take_along_axis(cand, j[:, :, None, :], axis=2)[:, :, 0, :]
        heard = np.take_along_axis(gB, j, axis=1)
        upd = best > gs
        B[rows, idx] = np.where(upd, heard, gB)
        stamp[rows, idx] = np.where(upd, best, gs)
        if P:
            gk = known[rows, idx]
            kg = kind[rows, idx]                                 # who is willing to teach whom
            willing = (kg != FREERIDER)[:, None, :] & ((kg != CARTEL)[:, None, :] | (kg == CARTEL)[:, :, None])
            willing &= ~sg.transpose(0, 2, 1)                    # nobody teaches someone they have shut out
            offer = (L & willing)[..., None] & T_ & gk[:, None, :, :]             # [R, i, j, P]
            fresh_ = offer.any(axis=2) & ~gk                                       # [R, i, P]
            share = (offer & fresh_[:, :, None, :]) / np.maximum(offer.sum(axis=2, keepdims=True), 1)
            credit[rows, idx] += (share * p_effect[:, None, None, :]).sum(axis=(1, 3))
            known[rows, idx] = gk | fresh_
        gc = cexp[rows, idx]                                     # [R, n, S]
        oh = st_g[..., None] == np.arange(S)                     # [R, j, S]
        direct = (L[..., None] & oh[:, None, :, :]).any(axis=2)  # [R, i, S]
        relay = np.where(L[..., None], gc[:, None, :, :], -1.0).max(axis=2)
        relay = np.where(np.isinf(relay), -1.0, relay)           # a partner's own stream counts as direct
        agreed = np.maximum(gc, np.maximum(np.where(direct, t + life, -1.0), relay))
        if consent:                                              # a hostage-taker at the table blocks it
            agreed = np.where(veto[rows, idx].any(axis=1)[:, None, None], gc, agreed)
        cexp[rows, idx] = agreed
        if arm.directed and mode == "star":
            hub = idx[:, 0]
            a = allocation(B[np.arange(R), hub], stamp[np.arange(R), hub], v[np.arange(R), stream[hub]], t)
            D[rows, idx] = np.where(spoke[..., None], a[:, None, :], D[rows, idx])
        if is_plan:
            plan[rows, idx] = allocation(B[rows, idx], stamp[rows, idx], v[rows, st_g], t)

    for t in range(T):
        r_shock = rng.random((R, S)); r_where = rng.integers(0, C, (R, S)); r_kind = rng.random((R, S))
        r_read = rng.normal(0.0, w.read_noise, (R, N, C)); r_clash = rng.random((R, C))

        # ---- practices found ----
        found = p_cycle == t
        if full:
            known |= found[:, None, :]
        else:
            known[rows, p_finder, np.arange(P)[None, :]] |= found
        n_found = np.maximum((p_cycle <= t).sum(axis=1), 1)

        # ---- shocks: nobody is told ----
        pre = cap.min(axis=2)
        hit = r_shock < w.shock_rate
        cell = np.zeros((R, S, C), dtype=bool)
        np.put_along_axis(cell, r_where[..., None], True, axis=2)
        cell &= hit[..., None]
        is_leak = (r_kind < w.p_leak)[..., None]
        is_collapse = ((r_kind >= w.p_leak) & (r_kind < w.p_leak + (1 - w.p_leak) * 0.7))[..., None]
        cap = np.where(cell & ~is_leak, cap * np.where(is_collapse, w.collapse, w.windfall), cap)
        leak = np.where(cell & is_leak, w.leak_cycles, leak)
        v = cap.min(axis=2)                                       # [R, S] each stream's value
        tracked = hit & is_collapse[..., 0] & (np.take_along_axis(cap, r_where[..., None], axis=2)[..., 0] <= v * 1.001)
        pend = (pend & ~hit) | tracked
        p_cell = np.where(tracked, r_where, p_cell); p_t = np.where(tracked, t, p_t); p_pre = np.where(tracked, pre, p_pre)
        for k in done:
            done[k] &= ~hit

        # ---- what each agent learns for itself ----
        truth = cap[:, stream, :]                                 # [R, N, C]
        va = v[:, stream]                                         # [R, N]
        hrs = np.full((R, N), w.hours)
        if full:
            B, stamp = truth.copy(), np.full((R, N, C), float(t))
        else:
            reading = truth * (1 + r_read)
            reading = np.where(liar[..., None] & own[None], LIE * reading, reading)
            B = np.where(own[None], reading, B); stamp = np.where(own[None], float(t), stamp)
            if arm.book:                                          # everyone posts; everyone reads its stream's page
                first = own.reshape(S, M, C).argmax(axis=1)       # [S, C] who posts constraint c
                poster = (np.arange(S)[:, None] * M + first)      # [S, C]
                page = reading[:, poster, np.arange(C)[None, :]]  # [R, S, C]
                barred = shut[:, :, poster].any(axis=1)[:, stream, :]         # the poster is shut out: its page is ignored
                take = ~own[None] & ~barred
                B = np.where(take, page[:, stream, :], B); stamp = np.where(take | own[None], float(t), stamp)
                if testing:
                    seen |= mates[None]
                hrs -= eng.book_hours
            # ---- meetings ----
            for m in arm.meetings:
                if (t - m.offset) % m.period or t < m.offset:
                    continue
                h = m.hours * scale
                life = m.period if m.standing else eng.coord_life
                if m.members:
                    idx = np.broadcast_to(np.array(m.members)[None, :], (R, len(m.members)))
                    hold(idx, h, m.mode, m.speakers, life, t, v, hrs, m.plan, m.consent)
                else:                                             # random sessions of the whole org
                    for _ in range(m.rounds):
                        perm = mrng.permuted(np.broadcast_to(np.arange(N), (R, N)), axis=1)
                        for part in np.array_split(np.arange(N), m.sessions):
                            hold(perm[:, part], h, "talk", (), life, t, v, hrs, False)
            if testing:                                           # check the claims seen this cycle
                claim = reading[:, np.arange(N), own_c]           # [R, N] what each agent says its constraint reads
                catch = seen & (claim < eng.impossible * va)[:, None, :]
                pick = (mrng.random((R, N, N)) * seen).argmax(axis=2)             # one seen claim each
                audits = (mrng.random((R, N)) < eng.audit_rate) & seen.any(axis=2)
                tr = truth[rows, pick, own_c[pick]] * (1 + mrng.normal(0.0, w.read_noise, (R, N)))
                fail = audits & (np.abs(claim[rows, pick] - tr) > eng.tolerance * tr)
                hrs -= eng.audit_hours * audits
                catch[np.arange(R)[:, None], np.arange(N)[None, :], pick] |= fail
                if eng.forgive:
                    caught = mrng.binomial(caught, 1 - 1 / eng.forgive)
                caught += catch
                if arm.book:                                      # catches are public
                    out_ = caught.sum(axis=1) >= eng.strikes
                    if eng.second_opinion:
                        out_ &= (caught > 0).sum(axis=1) >= 2
                    shut = np.broadcast_to(out_[:, None, :], (R, N, N)) & ~np.eye(N, dtype=bool)
                else:
                    shut = caught >= eng.strikes
                seen[:] = False
                shut_sum += (shut & mates[None]).sum(axis=1) / (M - 1)
            hrs = np.maximum(hrs, 0.0)

        # ---- where each agent works ----
        skill = np.where(known, 1 + p_effect[:, None, :], 1.0).prod(axis=2)      # [R, N]
        if arm.ref == "pooled":
            budget = (hrs * skill).sum(axis=1) * w.work_yield
            gain = water_fill(cap.reshape(R, S * C), budget).reshape(R, S, C)
            work_share = gain / np.maximum(gain.sum(axis=2, keepdims=True), 1e-12)
            lost = np.zeros(R); coordinated = np.ones(R)
            a_eff = truth
        else:
            a = allocation(B, stamp, va, t)
            if arm.directed:
                a = np.where(is_lead[None, :, None], a, D)
            if arm.commit:
                a = arm.commit * plan + (1 - arm.commit) * a
            a = np.where(liar[..., None], own[None] / own.sum(axis=1)[None, :, None], a)
            worked = hrs * np.where(rider, 1 - SHIRK, 1.0)
            g = worked[..., None] * a * skill[..., None] * w.work_yield          # [R, N, C]
            busy = g.reshape(R, S, M, C).sum(axis=2) > 1e-9                      # [R, S, C]
            apart = (cexp < t) & (not full)                                         # [R, N, S]
            exposed = np.einsum("rns,rsc->rnc", apart, busy) > 0                 # works beside a stream it has not talked to
            coordinated = 1 - (g * exposed).sum(axis=(1, 2)) / g.sum(axis=(1, 2))
            if w.coupling_rule == "clash":
                clash = ((busy.sum(axis=1) >= 2) & (r_clash < w.coupling))[:, None, :] & exposed
                g2 = np.where(clash, (1 - w.clash_loss) * g, g)
                gain = g2.reshape(R, S, M, C).sum(axis=2)
            else:                                                                # v0.1: uncoordinated work takes from the others
                loose = (g * exposed).reshape(R, S, M, C).sum(axis=2)
                taken = w.coupling * (loose.sum(axis=1, keepdims=True) - loose) / max(S - 1, 1)
                g2 = g
                gain = g.reshape(R, S, M, C).sum(axis=2) - taken
            lost = 1 - g2.sum(axis=(1, 2)) / g.sum(axis=(1, 2))
            ws = (worked[..., None] * a).reshape(R, S, M, C).sum(axis=2)
            work_share = ws / np.maximum(ws.sum(axis=2, keepdims=True), 1e-12)
            a_eff = trusted(B, stamp, va, t)

        binding = cap <= v[..., None] * 1.10
        out["focus"][:, t] = (work_share * binding).sum(axis=2).mean(axis=1)
        out["lost"][:, t] = lost
        out["coordinated"][:, t] = coordinated
        out["met"][:, t] = 1 - hrs.mean(axis=1) / w.hours
        out["coverage"][:, t] = known.sum(axis=(1, 2)) / (N * n_found)

        # ---- news and response lags on tracked collapses ----
        if pend.any():
            tc = np.take_along_axis(cap, p_cell[..., None], axis=2)[..., 0]       # true capacity of the hit cell
            bel = np.take_along_axis(a_eff, p_cell[:, stream, None], axis=2)[..., 0].reshape(R, S, M)
            knows = (np.abs(bel - tc[..., None]) <= 0.25 * tc[..., None]).mean(axis=2) >= 0.5
            acts = np.take_along_axis(work_share, p_cell[..., None], axis=2)[..., 0] >= 0.30
            for k, ok in (("news", knows), ("response", acts)):
                new = pend & ok & ~done[k]
                lag_sum[k] += (t - p_t)[new].sum(); lag_n[k] += int(new.sum()); done[k] |= new

        # ---- the world moves ----
        wear = w.wear * np.where(leak > 0, 3.0, 1.0)
        cap = np.maximum(cap * (1 - wear) + gain, 0.01)
        leak = np.maximum(leak - 1, 0)
        value = cap.min(axis=2)
        value_sum += value
        own_sum += (cap[:, stream, :] * own[None]).sum(axis=2) / own.sum(axis=1)[None, :]
        out["throughput"][:, t] = S * np.exp(np.log(value).mean(axis=1))
        new = pend & (value >= 0.9 * p_pre) & ~done["recovery"]
        lag_sum["recovery"] += (t + 1 - p_t)[new].sum(); lag_n["recovery"] += int(new.sum()); done["recovery"] |= new

    out["lags"] = {k: (lag_sum[k] / lag_n[k] if lag_n[k] else float("nan")) for k in done}
    out["lag_counts"] = lag_n
    out["credit"], out["own_number"], out["stream_value"] = credit, own_sum / T, value_sum / T
    out["shut_share"] = shut_sum / T              # average share of teammates who had shut each agent out
    return out


def summary(res: dict, eng: Engine = Engine()) -> dict:
    s = slice(eng.warmup, None)
    return {
        "throughput": float(res["throughput"][:, s].mean()),
        "throughput_runs": res["throughput"][:, s].mean(axis=1),
        "focus": float(res["focus"][:, s].mean()),
        "work_lost": float(res["lost"][:, s].mean()),
        "coordinated": float(res["coordinated"][:, s].mean()),
        "meeting_share": float(res["met"][:, s].mean()),
        "practice_coverage": float(res["coverage"][:, s].mean()),
        "news_lag": res["lags"]["news"], "response_lag": res["lags"]["response"],
        "recovery": res["lags"]["recovery"],
    }


def compare(world: Bottleneck, R: int, seed: int, eng: Engine = Engine(), names=None, commit: float = 0.5) -> dict:
    """Every arm on the same worlds. 'share' is throughput as a share of full knowledge."""
    A = arms(world, commit)
    names = names or list(A)
    res = {n: summary(run_arm(world, A[n], R, seed, eng), eng) for n in names}
    top = res["Full knowledge"]["throughput"]
    for n in names:
        r = res[n]
        r["share"] = r["throughput"] / top
        r["run_sd"] = float(r.pop("throughput_runs").std() / top)
    return res
