"""Property tests of the shield's accounting invariants, driven on short scripted tapes (see exact.py)."""
import numpy as np
import pytest

from shiftlab.harmbudget.riskbudget.exact import K, Tape, factory, harm_path, random_tape, run_production

from _mutants import MUTANTS, mutant_factory
from shiftlab.harmbudget.riskbudget.exact import audit_decisions, enumerate_paths


def _tapes(n, T, seed):
    rng = np.random.default_rng(seed)
    return [random_tape(rng, T) for _ in range(n)]


def _all_harm(T, delay=2):
    return Tape((1,) * T, (-1.0,) * T, (delay,) * T, (1,) * T)


@pytest.mark.parametrize("tape", _tapes(40, 8, 1))
def test_pending_labels_are_booked_conservatively(tape):
    """A label that never returns cannot lower the booked bound: Hb dominates realised H whether or not labels arrive."""
    never = Tape(tape.g, tape.z, (None,) * tape.T, tape.prop)
    for tp in (tape, never):
        trace, sh = run_production(factory(7.0, 0.05, 1.0, ride_out=False), tp, K, 99, 2, ())
        H = harm_path(tp, trace, K)
        for r in trace:
            if r["a"] == 1:
                assert sh.Hb[r["t"] - 1] >= H[r["t"] - 1] - 1e-9


def test_unreturned_label_booked_at_one():
    tape = Tape((1,) * 4, (1.0,) * 4, (None,) * 4, (1,) * 4)  # gains, but the labels never return
    trace, sh = run_production(factory(8.0, 0.05, 1.0, ride_out=False), tape, K, 99, 2, ())
    assert sh.P1 == sum(r["q"] for r in trace if r["a"] == 1)
    assert sh.A1 == 0.0  # no credit without a released label


@pytest.mark.parametrize("tape", _tapes(40, 8, 2))
@pytest.mark.parametrize("R", [5.0, 7.0])
def test_rollback_fee_is_reserved_outside_ride_out(tape, R):
    """Under full sampling H_t + k <= R at every deployed round before ride-out latches (deterministic)."""
    trace, sh = run_production(factory(R, 0.05, 1.0, ride_out=False), tape, K, 99, 2, ())
    H = harm_path(tape, trace, K)
    for r in trace:
        if r["a"] == 1:
            assert H[r["t"] - 1] + K <= R + 1e-9


def test_switching_fees_charged_for_promotion_and_repeats():
    tape = Tape((0, 0, 0, 0, 0, 0), (0.0,) * 6, (1,) * 6, (1, 0, 1, 0, 1, 0))
    trace, sh = run_production(factory(20.0, 0.05, 1.0, ride_out=False), tape, K, 99, 2, ())
    acts = [r["a"] for r in trace]
    switches = sum(a != b for a, b in zip([0] + acts, acts))
    assert switches >= 4 and sh.N == switches
    assert harm_path(tape, trace, K)[-1] == pytest.approx(K * switches)


def test_full_sampling_has_zero_width():
    trace, sh = run_production(factory(9.0, 0.05, 1.0), _all_harm(6), K, 99, 2, ())
    assert sh.mix.D() == 0.0 and sh.n_sampled == 0 and sh.n_samp_g == 0


def test_blind_rounds_are_booked_not_observed():
    trace, sh = run_production(factory(9.0, 0.05, 1.0, ride_out=False), _all_harm(6), K, 0, 2, ())  # no labels at all
    assert sum(r["q"] for r in trace) == 0
    assert sh.A1 == 0.0 and sh.nb == sh.n_blind == sum(1 for r in trace if r["a"] == 1)


def test_unsettled_sampled_rounds_are_booked_at_one():
    tape = _all_harm(6, delay=1)
    trace, sh = run_production(factory(30.0, 0.05, 0.5, ride_out=False), tape, K, 1, 6, (1,) * 6)  # window = T: nothing settles; B = 1 forces pi < 1  # scarce labels force pi < 1
    assert any(r["draw"] is not None for r in trace) and sh.U >= 1
    assert sh._S() >= float(sh.U) - 1e-9  # every unsettled sampled round counts at its worst case of one unit


def test_late_or_missing_label_cannot_change_earlier_decisions():
    for tape in _tapes(40, 8, 3):
        for s in range(tape.T):
            late = list(tape.delay)
            late[s] = None
            alt = Tape(tape.g, tape.z, tuple(late), tape.prop)
            a = run_production(factory(7.0, 0.05, 1.0), tape, K, 99, 2, ())[0]
            b = run_production(factory(7.0, 0.05, 1.0), alt, K, 99, 2, ())[0]
            d = tape.delay[s]
            horizon = tape.T if d is None else s + 1 + d - 1  # rounds strictly before the original release
            assert [r["a"] for r in a[: min(horizon, tape.T)]] == [r["a"] for r in b[: min(horizon, tape.T)]]


def test_gains_have_the_right_sign():
    good = Tape((1,) * 5, (1.0,) * 5, (1,) * 5, (1,) * 5)
    trace, sh = run_production(factory(9.0, 0.05, 1.0, ride_out=False), good, K, 99, 2, ())
    assert harm_path(good, trace, K)[-1] == pytest.approx(K - 5.0)
    assert sh.A1 < 0  # released gains lower the booked harm


@pytest.mark.parametrize("tape", _tapes(25, 8, 4))
def test_label_usage_never_exceeds_budget(tape):
    for B in (0, 2, 3):
        for pi_min in (1.0, 0.5):
            trace, sh = run_production(factory(7.0, 0.05, pi_min), tape, K, B, 2, (1,) * 8)
            assert sum(r["q"] for r in trace) <= B


def test_ride_out_releases_rollback_reserve():
    """Once the shield rides out, the displayed bound drops the rollback fee (sandbox accounting)."""
    from shiftlab.sandbox import run
    from shiftlab.sandbox.config import RunConfig
    from shiftlab.sandbox.presets import PRESETS

    seen = False
    for name, h in ((n, h) for n in PRESETS for h in (14.0, 80.0, 400.0)):
        tr = run(RunConfig(name, "full", 1, h))
        R = tr.meta["R"]
        rows = tr.rows
        for i, r in enumerate(rows):
            if r["W"] == r["W"]:
                assert r["W"] <= R + 1e-6
            if r["riding"]:
                seen = True
                assert i == 0 or rows[i - 1]["riding"] or "ride_out" in r["events"]
        assert all(rows[i]["riding"] <= rows[i + 1]["riding"] for i in range(len(rows) - 1))  # persistent flag
    assert seen, "no preset enters ride-out; the check above would be vacuous"


def _detected(cls):
    for tape in _tapes(80, 6, 11):
        for R in (5.0, 7.0):
            for pi_min in (1.0, 0.5):
                for B in (0, 2, 99):
                    o = enumerate_paths(mutant_factory(cls, R, 0.05, pi_min), tape, K, B, 2, 0.05, R)
                    if o["discrepancies"] or o["max_sup"] > R + 1e-9:
                        return True
    return False


@pytest.mark.parametrize("name", list(MUTANTS))
def test_mutant_is_detected(name):
    """Removing a necessary accounting component must make the verification fail."""
    assert _detected(MUTANTS[name]), f"mutant {name!r} survived"
    assert not any(  # and the production shield passes the same battery
        enumerate_paths(factory(R, 0.05, p), tp, K, 99, 2, 0.05, R)["discrepancies"]
        for tp in _tapes(10, 6, 11) for R in (5.0, 7.0) for p in (1.0, 0.5))


def test_displayed_bound_drops_rollback_fee_exactly_in_ride_out(monkeypatch):
    """The sandbox's W is Hb + k in ordinary deployment and Hb alone once riding (the rollback reserve is released)."""
    from shiftlab.sandbox import engine
    from shiftlab.sandbox.config import RunConfig
    from shiftlab.sandbox.presets import PRESETS

    made = []
    orig = engine._Probe

    class Spy(orig):
        def __init__(self, pol, k):
            super().__init__(pol, k)
            made.append(self)

    monkeypatch.setattr(engine, "_Probe", Spy)
    checked_ride = checked_normal = 0
    for name in PRESETS:
        for h in (14.0, 400.0):
            tr = engine._execute(RunConfig(name, "full", 1, h))[2]
            probe = made[-1]
            Hb, k = probe.pol.Hb, probe.k
            for r in tr.rows:
                if r["W"] != r["W"]:
                    continue
                expect = Hb[r["t"] - 1] + (0.0 if r["riding"] else k)
                assert r["W"] == pytest.approx(expect)
                checked_ride += r["riding"]
                checked_normal += 1 - r["riding"]
    assert checked_ride > 0 and checked_normal > 0
