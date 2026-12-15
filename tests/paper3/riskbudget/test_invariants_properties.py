"""Property tests for the accounting invariants (ledger D2). Seeded random tapes, no extra dependency."""
import numpy as np
import pytest
from exact_ref import Tape, harm_path, random_tape, reference_state, run_production

from shiftlab.paper3.riskbudget.shield_v2 import RiskBudgetShieldV2

K = 2.0
SEEDS = range(40)


def mk(R, pi_min=1.0, delta=0.05, ride_out=False):
    return lambda inner: RiskBudgetShieldV2(inner, R, delta=delta, pi_min=pi_min, paced=True, ride_out=ride_out)


def booked(st):
    return st["nb"] + st["A1"] + st["P1"] + st["As"] + st["Pu"] + st["U"]


@pytest.mark.parametrize("seed", SEEDS)
def test_larger_budget_never_vetoes_first_proposal(seed):
    """With identical history up to the first proposal, a larger R accepts whatever a smaller R accepts."""
    rng = np.random.default_rng(seed)
    tape = random_tape(rng, 6)
    first = next((i for i, p in enumerate(tape.prop) if p == 1), None)
    if first is None:
        return
    acc = []
    for R in (3.0, 5.0, 8.0, 12.0):
        tr, _ = run_production(mk(R), tape, K, 99, 2, ())
        acc.append(tr[first]["a"])
    assert acc == sorted(acc), acc


@pytest.mark.parametrize("seed", SEEDS)
def test_unreturned_label_never_lowers_pending_booking(seed):
    """Same executed history, one label made permanent-missing: booked total cannot fall."""
    rng = np.random.default_rng(100 + seed)
    tape = random_tape(rng, 7)
    tr, _ = run_production(mk(10.0), tape, K, 99, 2, ())
    for s in range(tape.T):
        if tape.delay[s] is None:
            continue
        d = list(tape.delay)
        d[s] = None
        t2 = Tape(tape.g, tape.z, tuple(d), tape.prop)
        for t in range(1, tape.T + 1):
            assert booked(reference_state(t2, tr, t, K, 2, 0.05)) >= booked(reference_state(tape, tr, t, K, 2, 0.05)) - 1e-12


@pytest.mark.parametrize("seed", SEEDS)
def test_rollback_fee_is_reserved_at_every_deployed_round(seed):
    """Full sampling: at every deployed round outside ride-out, H_t + k <= R (so a rollback ends within R)."""
    rng = np.random.default_rng(200 + seed)
    tape = random_tape(rng, 8)
    for R in (4.0, 6.0, 9.0):
        tr, _ = run_production(mk(R, ride_out=False), tape, K, 99, 2, ())
        H = harm_path(tape, tr, K)
        for r, h in zip(tr, H):
            if r["a"] == 1:
                assert h + K <= R + 1e-9, (R, r["t"], h)
            assert h <= R + 1e-9


def test_unit_propensity_has_no_width():
    sh_tr = run_production(mk(10.0), Tape((1,) * 6, (-0.5,) * 6, (2,) * 6, (1,) * 6), K, 99, 2, ())[1]
    assert sh_tr.mix.D() == 0.0 and not np.any(sh_tr.mix.Psi)


def test_blind_rounds_are_booked_not_observed():
    """No labels: every deployed exposed round is blind, booked at 1, and none enters the observed sums."""
    tape = Tape((1,) * 6, (1.0,) * 6, (1,) * 6, (1,) * 6)  # challenger gains every round, but no label can be bought
    tr, sh = run_production(mk(9.0), tape, K, 0, 1, ())
    n_exposed = sum(1 for r in tr if r["a"] == 1)
    assert sh.A1 == 0.0 and sh.P1 == 0 and sh.As == 0.0
    assert sh.nb == n_exposed
    st = reference_state(tape, tr, 6, K, 1, 0.05)
    assert st["nb"] == sum(1 for r in tr[:5] if r["a"] == 1)


@pytest.mark.parametrize("seed", SEEDS)
def test_late_or_missing_label_cannot_change_earlier_decisions(seed):
    """Perturbing the outcome of any label released after round t0 (or never) leaves rounds <= t0 unchanged."""
    rng = np.random.default_rng(300 + seed)
    tape = random_tape(rng, 7)
    base, _ = run_production(mk(8.0, ride_out=bool(seed % 2)), tape, K, 99, 2, ())
    for t0 in range(1, tape.T):
        z = list(tape.z)
        for s, r in enumerate(base):
            rel = None if tape.delay[s] is None else (s + 1) + tape.delay[s]
            queried_late = r["q"] and (rel is None or rel > t0)
            if queried_late and (s + 1) > 0:
                z[s] = -z[s]  # flip the outcome of a label that has not arrived by t0
        # outcomes of rounds whose label is not released by t0 must not matter for rounds <= t0
        t2 = Tape(tape.g, tuple(z), tape.delay, tape.prop)
        alt, _ = run_production(mk(8.0, ride_out=bool(seed % 2)), t2, K, 99, 2, ())
        assert [r["a"] for r in alt[:t0]] == [r["a"] for r in base[:t0]], (seed, t0)
        assert [r["q"] for r in alt[:t0]] == [r["q"] for r in base[:t0]], (seed, t0)


def test_gains_have_the_right_sign():
    T = 8
    tape = Tape((1,) * T, (1.0,) * T, (1,) * T, (1,) * T)
    tr, sh = run_production(mk(7.0), tape, K, 99, 1, ())
    H = harm_path(tape, tr, K)
    assert all(r["a"] == 1 for r in tr)
    assert H[0] == K - 1.0 and H[-1] == K - T  # one fee, then a unit gain per exposed round
    assert sh.A1 < 0  # released gains are booked as negative harm


def test_unsettled_sampled_rounds_are_booked_at_one():
    """Regression tape found by mutation search: dropping the unsettled booking U makes the reference audit fail."""
    from exact_ref import enumerate_paths

    tape = Tape((1, 1, 1, 0, 1, 1, 1, 0), (0.3, 0.9, 0.9, 0.3, 0.9, -0.7, -0.7, 0.9), (1, 1, 1, 1, 1, 3, 3, 1), (1,) * 8)
    out = enumerate_paths(mk(8.0, pi_min=0.25, ride_out=False), tape, K, 2, 2, 0.05, 8.0)
    assert out["sampled"] and out["n_paths"] > 1
    assert out["discrepancies"] == [] and out["p_viol"] <= 0.05
