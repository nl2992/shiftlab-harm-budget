"""Independent reference for the harm-budget accounting, plus exact coin-path enumeration (ledger D1).

Nothing here imports the production shield's accounting. The production class is only *driven*:
its query coin is replaced by a scripted draw so that every coin path of a short tape can be
enumerated and weighted exactly. The reference re-derives, from the tape and the executed history
alone, the quantity W_t of the manuscript (settlement check, Appendix v2) and the realised harm H_t.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..contracts import (
    Costs,
    Paper3Decision,
    Paper3Event,
    PolicyAdapter,
    PolicyView,
    ProblemSpec,
    ReleasedLabel,
)

INF = None  # a label that never returns


@dataclass(frozen=True)
class Tape:
    g: tuple  # disagreement flags, length T
    z: tuple  # gain of the challenger on each round (chi = -z on an exposed round), in [-1, 1]
    delay: tuple  # label delay per round (int >= 1) or None = never; may depend on z (outcome-dependent)
    prop: tuple  # inner rule's proposed action per round (0/1)

    @property
    def T(self) -> int:
        return len(self.g)


class _Inner(PolicyAdapter):
    name = "scripted"

    def __init__(self, prop):
        self.prop = prop

    def reset(self, spec, rng):
        pass

    def act(self, view):
        return Paper3Decision(int(self.prop[view.t - 1]), 0)


class _Draw:
    """Stands in for ``rng.random()``: ``draw < pi`` returns the forced bit and records pi."""

    def __init__(self, bit, log):
        self.bit, self.log = bit, log

    def __lt__(self, pi):
        self.log.append((float(pi), self.bit))
        return bool(self.bit)


class _ScriptedRng:
    def __init__(self, bits):
        self.bits, self.log = list(bits), []

    def random(self):
        i = len(self.log)
        bit = self.bits[i] if i < len(self.bits) else 0
        return _Draw(bit, self.log)


def run_production(make_shield, tape: Tape, k: float, B: int, w: int, bits):
    """Run the production shield on ``tape`` with forced coins; return the executed trace."""
    T = tape.T
    spec = ProblemSpec(T=T, B=B, costs=Costs(c_q=0.0, k=k), delay_known=w)
    sh = make_shield(_Inner(tape.prop))
    sh.reset(spec, np.random.default_rng(0))
    sh.rng = _ScriptedRng(bits)
    release_at: dict[int, list] = {}
    reqs, prev = 0, 0
    trace = []
    for t in range(1, T + 1):
        rel = tuple(release_at.pop(t, ()))
        view = PolicyView(t, Paper3Event(t, bool(tape.g[t - 1])), rel, prev, B - reqs, 0, None)
        n_before = len(sh.rng.log)
        dec = sh.act(view)
        draws = sh.rng.log[n_before:]
        q = int(dec.query)
        if q:
            reqs += 1
            d = tape.delay[t - 1]
            if d is not None and t + d <= T:
                z = tape.z[t - 1]
                release_at.setdefault(t + d, []).append(ReleasedLabel(t, t + d, max(0.0, z), max(0.0, -z)))
        trace.append(dict(t=t, a=int(dec.action), q=q, draw=draws[0] if draws else None, riding=sh.riding, lr=B - (reqs - q)))
        prev = int(dec.action)
    return trace, sh


def harm_path(tape: Tape, trace, k: float):
    """Realised H_t (excess loss on exposed rounds plus k per switch), from the definition."""
    H, a_prev, out = 0.0, 0, []
    for r in trace:
        a = r["a"]
        if a != a_prev:
            H += k
        if a == 1 and tape.g[r["t"] - 1]:
            H += -tape.z[r["t"] - 1]
        out.append(H)
        a_prev = a
    return np.array(out)


# --------------------------------------------------------------------------- independent W_t
def _psi(lam, pi):
    if pi >= 1.0:
        return 0.0
    r = 1.0 / pi - 1.0
    v1 = pi * math.exp(-lam * r) + (1 - pi) * math.exp(lam)
    v2 = pi * math.exp(lam * r) + (1 - pi) * math.exp(-lam)
    return max(math.log(max(v1, v2)), 0.0)


def _width(pis, delta, v_targets=(4.0, 16.0, 64.0, 256.0, 1024.0)):
    """Exact-coin union width D (Lemma 2) with the pathwise cap, over settled sampled rounds."""
    if not pis:
        return 0.0
    m = len(v_targets)
    L = math.log(m / delta)
    lams = [min(math.sqrt(2 * L / v), 2.0) for v in v_targets]
    d = min((L + sum(_psi(l, p) for p in pis)) / l for l in lams)
    cap = sum(max(1.0, 1.0 / p - 1.0) for p in pis)
    return min(d, cap)


def reference_state(tape: Tape, trace, t: int, k: float, w: int, delta: float):
    """Booking classes at the start of round t, rebuilt from the executed history only."""
    nb = A1 = P1 = As = Pu = 0.0
    U = n_samp = 0
    settled_pis = []
    N = 0
    a_prev = 0
    for r in trace[: t - 1]:
        if r["a"] != a_prev:
            N += 1
        a_prev = r["a"]
        s = r["t"]
        if not (r["a"] == 1 and tape.g[s - 1]):
            continue
        d = tape.delay[s - 1]
        released = bool(r["q"]) and d is not None and s + d <= t
        x = -tape.z[s - 1]
        if r["draw"] is not None:  # sampled round at rate pi
            pi = r["draw"][0]
            n_samp += 1
            if s + w <= t:
                settled_pis.append(pi)
                if r["q"]:
                    if released:
                        As += x / pi
                    else:
                        Pu += 1.0 / pi
            else:
                U += 1
        elif r["q"]:  # pi = 1
            if released:
                A1 += x
            else:
                P1 += 1
        else:
            nb += 1
    return dict(nb=nb, A1=A1, P1=P1, As=As, Pu=Pu, U=U, n_samp=n_samp, N=N, D=_width(settled_pis, delta))


def reference_W(st, k, prev, g, sampled: bool):
    fees = k * (st["N"] + (1 if prev == 0 else 0))
    w = fees + k + st["nb"] + st["A1"] + st["P1"]

    def S(extra):
        n = st["n_samp"] + extra
        return 0.0 if n == 0 else min(st["As"] + st["Pu"] + st["U"] + extra + st["D"], float(n))

    return w + (S(g) if sampled else S(0) + g)


def audit_decisions(tape: Tape, trace, k, R, w, delta, tol=1e-9):
    """Every deployed, non-ride-out round must satisfy the reference check W_ref <= R.

    Also: at the round where ride-out latches, the reference ride-out test must hold. Returns the list
    of discrepancies (empty when the production decisions are consistent with the reference)."""
    T, bad, prev, riding_prev = tape.T, [], 0, False
    for r in trace:
        t = r["t"]
        if r["a"] == 1 and not r["riding"]:
            st = reference_state(tape, trace, t, k, w, delta)
            sampled = r["draw"] is not None
            Wr = reference_W(st, k, prev, int(tape.g[t - 1]), sampled)
            if Wr > R + tol:
                bad.append(("W>R", t, Wr))
        if r["riding"] and not riding_prev:
            st = reference_state(tape, trace, t, k, w, delta)
            S = 0.0 if st["n_samp"] == 0 else min(st["As"] + st["Pu"] + st["U"] + st["D"], float(st["n_samp"]))
            lhs = k * st["N"] + st["nb"] + st["A1"] + st["P1"] + S + (T - t + 1)
            if lhs > R + tol:
                bad.append(("rideout>R", t, lhs))
        riding_prev, prev = r["riding"], r["a"]
    return bad


# --------------------------------------------------------------------------- exact enumeration
def enumerate_paths(make_shield, tape: Tape, k: float, B: int, w: int, delta: float, R: float):
    """Exact probability that sup_t H_t > R, by depth-first enumeration of every coin path."""
    p_viol, p_total, n_paths, max_sup, bad = 0.0, 0.0, 0, -np.inf, []
    max_sw, rode, blind, sampled = 0, False, False, False
    stack = [((), 1.0)]
    while stack:
        bits, pr = stack.pop()
        trace, sh = run_production(make_shield, tape, k, B, w, bits)
        used = [r["draw"] for r in trace if r["draw"] is not None]
        if len(used) > len(bits):  # a fresh coin was drawn at the first unforced position
            pi = used[len(bits)][0]
            for bit, pb in ((1, pi), (0, 1.0 - pi)):
                if pb > 0:
                    stack.append((bits + (bit,), pr * pb))
            continue
        n_paths += 1
        p_total += pr
        acts = [0] + [r["a"] for r in trace]
        max_sw = max(max_sw, sum(acts[i] != acts[i + 1] for i in range(len(acts) - 1)))
        rode |= any(r["riding"] for r in trace)
        sampled |= any(r["draw"] is not None for r in trace)
        blind |= any(r["a"] == 1 and tape.g[r["t"] - 1] and not r["q"] and r["draw"] is None and not r["riding"] for r in trace)
        H = harm_path(tape, trace, k)
        sup = float(H.max()) if len(H) else 0.0
        max_sup = max(max_sup, sup)
        if sup > R + 1e-9:
            p_viol += pr
        bad += audit_decisions(tape, trace, k, R, w, delta)
    assert abs(p_total - 1.0) < 1e-9, p_total
    return dict(p_viol=p_viol, n_paths=n_paths, max_sup=max_sup, discrepancies=bad, max_switches=max_sw, rode_out=rode, blind=blind, sampled=sampled)


def random_tape(rng, T: int) -> Tape:
    g = tuple(int(x) for x in rng.random(T) < rng.choice([0.5, 0.8, 1.0]))
    zs = [[-1, 1], [-1, -0.5, 0, 0.5, 1], [-1.0], [0.3, -0.7, 0.9]][int(rng.integers(4))]
    z = tuple(float(rng.choice(zs)) for _ in range(T))
    kind = rng.choice(["fixed", "var", "outcome", "never", "partial"])
    delay = []
    for i in range(T):
        if kind == "fixed":
            delay.append(2)
        elif kind == "var":
            delay.append(int(rng.integers(1, 4)))
        elif kind == "outcome":  # harmful rounds are released late (outcome-dependent, coin-independent)
            delay.append(3 if z[i] < 0 else 1)
        elif kind == "never":
            delay.append(None)
        else:
            delay.append(None if rng.random() < 0.4 else int(rng.integers(1, 4)))
    prop = tuple(int(x) for x in (rng.random(T) < rng.choice([0.7, 1.0])))
    u = rng.random()
    if u < 0.4:
        prop = (1,) * T
    elif u < 0.7:
        prop = tuple((i // 2 + 1) % 2 for i in range(T))  # 1,1,0,0,1,1,... repeated promotions
    return Tape(g, z, tuple(delay), prop)


# --------------------------------------------------------------------------- constants and exact width DP
from .bounds_v2 import CoinMixture  # noqa: E402
from .shield_v2 import RiskBudgetShieldV2  # noqa: E402

K = 2.0
DELTAS = (0.01, 0.05, 0.10)


def factory(R, delta, pi_min, paced=True, ride_out=True):
    return lambda inner: RiskBudgetShieldV2(inner, R, delta=delta, pi_min=pi_min, paced=paced, ride_out=ride_out)


def exact_violation_probability(pi, chi, delta, T, use_cap, scale=1.0):
    """Exact check of the anytime width (Lemma 2): constant propensity pi and constant chi, so
    M_n = chi * (n - j / pi) with j the number of queried rounds. P(exists n <= T: M_n > D_n) is an
    exact dynamic programme over (n, j), using the production CoinMixture for D_n."""
    cm = CoinMixture(delta, use_cap=use_cap, scale=scale)
    D = []
    for _ in range(T):
        cm.add(pi)
        D.append(cm.D())
    alive = {0: 1.0}
    p_viol = 0.0
    for n in range(1, T + 1):
        nxt = {}
        for j, p in alive.items():
            for dj, pb in ((1, pi), (0, 1 - pi)):
                nxt[j + dj] = nxt.get(j + dj, 0.0) + p * pb
        alive = {}
        for j, p in nxt.items():
            if chi * (n - j / pi) > D[n - 1] + 1e-12:
                p_viol += p
            else:
                alive[j] = p
    return p_viol
