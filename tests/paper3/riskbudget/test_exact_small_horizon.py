"""Exact small-horizon verification of the pathwise guarantee (ledger D1).

For every tape, all coin paths are enumerated and weighted exactly (no Monte Carlo):
  * P(sup_t H_t > R) <= delta for every enumerated configuration;
  * with full sampling (pi_min = 1) sup_t H_t <= R on every path;
  * the production decisions agree with an independently re-derived accounting (``exact_ref``).
"""
import numpy as np
import pytest
from exact_ref import Tape, enumerate_paths, random_tape

from shiftlab.paper3.riskbudget.shield_v2 import RiskBudgetShieldV2

K = 2.0
DELTAS = (0.01, 0.05, 0.10)


def factory(R, delta, pi_min, paced=True, ride_out=True):
    return lambda inner: RiskBudgetShieldV2(inner, R, delta=delta, pi_min=pi_min, paced=paced, ride_out=ride_out)


def sweep(n_tapes, T, seed=0, Rs=(5.0, 7.0, 10.0), pi_mins=(0.25, 0.5, 1.0), Bs=(0, 2, 99), ws=(1, 2, 3)):
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n_tapes):
        tape = random_tape(rng, T)
        for R in Rs:
            for pi_min in pi_mins:
                for delta in DELTAS if pi_min < 1.0 else (0.05,):
                    B, w, ride = int(rng.choice(Bs)), int(rng.choice(ws)), bool(rng.random() < 0.5)
                    out = enumerate_paths(factory(R, delta, pi_min, ride_out=ride), tape, K, B, w, delta, R)
                    rows.append(dict(R=R, pi_min=pi_min, delta=delta, B=B, w=w, T=T, ride_out_on=ride, **out))
    return rows


@pytest.mark.parametrize("T", [5, 8])
def test_violation_probability_and_decisions(T):
    rows = sweep(12 if T == 8 else 25, T, seed=T)
    assert len(rows) > 100
    for r in rows:
        if r["pi_min"] >= 1.0:
            assert r["max_sup"] <= r["R"] + 1e-9, r
        assert r["p_viol"] <= r["delta"] + 1e-12, r
        assert r["discrepancies"] == [], r


def test_all_harm_tape_attains_budget_exactly_under_full_sampling():
    T = 8
    tape = Tape((1,) * T, (-1.0,) * T, (None,) * T, (1,) * T)
    out = enumerate_paths(factory(7.0, 0.05, 1.0, ride_out=False), tape, K, 99, 1, 0.05, 7.0)
    assert out["n_paths"] == 1 and out["p_viol"] == 0.0
    assert out["max_sup"] <= 7.0 + 1e-9 and out["max_sup"] >= 7.0 - 1.0  # holds h = R - 2k = 3 rounds, then rolls back


# ---------------------------------------------------------------------------------------------
# Exact check of the anytime width (Lemma 2) on horizons where the width is below the pathwise cap.
# Constant propensity pi and constant chi: M_n = chi * (n - j / pi) with j ~ number of queried rounds,
# so P(exists n <= T: M_n > D_n) is an exact dynamic programme over (n, j). Uses the production
# CoinMixture for D_n.
from math import comb  # noqa: E402,F401

from shiftlab.paper3.riskbudget.bounds_v2 import CoinMixture  # noqa: E402


def exact_violation_probability(pi, chi, delta, T, use_cap, scale=1.0):
    cm = CoinMixture(delta, use_cap=use_cap, scale=scale)
    D = []
    for _ in range(T):
        cm.add(pi)
        D.append(cm.D())
    alive = {0: 1.0}  # j = number of queried rounds so far -> probability, not yet violated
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


@pytest.mark.parametrize("use_cap", [False, True])
def test_width_lemma_exact_dp(use_cap):
    worst = 0.0
    for delta in DELTAS:
        for pi in (0.25, 0.5, 0.75):
            for chi in (1.0, 0.5, -0.5, -1.0):
                p = exact_violation_probability(pi, chi, delta, 120, use_cap)
                assert p <= delta + 1e-12, (delta, pi, chi, p)
                worst = max(worst, p / delta)
    assert worst < 1.0


def test_width_dp_has_teeth():
    """Shrinking the width (diagnostic scale < 1 voids the guarantee) must be caught by the exact check."""
    caught = [
        exact_violation_probability(pi, chi, 0.05, 120, True, scale=0.3) > 0.05
        for pi in (0.25, 0.5)
        for chi in (1.0, -1.0)
    ]
    assert any(caught)
