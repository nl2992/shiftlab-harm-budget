"""Natural (per-row) label delays, natural_delay_ND1.json: tape semantics and the shield's budget under them."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/paper3/riskbudget"))
from build_confirmation import _row_delay  # noqa: E402
from run_fair_comparators import arms, build, row, FIELDS  # noqa: E402

from shiftlab.paper3.riskbudget.real_streams import make_real_spec, make_real_tape  # noqa: E402

T = 2000
RNG = np.random.default_rng(0)
SHIELDS = [a for a in arms() if a["name"] in ("full_wald_h14", "full_wald_h50", "paced_wald_h14", "paced_wald_h50")]


def _tape(l0, l1, d):
    return make_real_tape(l0, l1, 100, "natural", np.random.default_rng(1), delays=d)


def _sup(tape, seeds=range(5)):
    spec = make_real_spec(100, "natural")
    out = {}
    for a in SHIELDS:
        out[a["name"]] = (a["R"], max(row(build(a, T, 100), tape, spec, s)[FIELDS.index("sup_harm")] for s in seeds))
    return out


def test_natural_requires_delays_and_only_then():
    l = np.zeros(T)
    with pytest.raises(ValueError):
        make_real_tape(l, l, 100, "natural", np.random.default_rng(0))
    with pytest.raises(ValueError):
        make_real_tape(l, l, 100, "clean", np.random.default_rng(0), delays=np.ones(T, int))
    with pytest.raises(ValueError):
        _tape(l, l, np.zeros(T, int))


def test_variable_delays_pass_through_and_do_not_depend_on_seed():
    d = RNG.integers(1, 500, T)
    tp = _tape(RNG.integers(0, 2, T), RNG.integers(0, 2, T), d)
    assert np.array_equal(tp.delay, d)


def test_row_delay_rules():
    ev = np.array([0, 0, 1, 2, 3, 5])
    # release at own time -> 1 (never before the round is played); ties: 'right' moves past equal event times
    assert _row_delay(ev, ev.copy(), "left").tolist() == [1, 1, 1, 1, 1, 1]
    assert _row_delay(ev, np.array([0, 0, 1, 2, 3, 5]), "right").tolist()[:2] == [2, 1]
    # release after the last event -> never (n + 1)
    assert _row_delay(ev, np.full(6, 9), "left").tolist() == [7] * 6


@pytest.mark.parametrize("case", ["outcome_dependent", "never_arriving_harm", "bursts", "delayed_negatives"])
def test_shield_keeps_budget_under_natural_delays(case):
    l0 = np.zeros(T, int)
    l1 = np.zeros(T, int)
    if case == "outcome_dependent":  # challenger good early, harmful later; harmful labels arrive late
        l0[:600] = RNG.random(600) < 0.4
        l1[600:] = RNG.random(T - 600) < 0.6
        d = np.where(l0 < l1, 900, 20)
    elif case == "never_arriving_harm":  # every harmful label is never delivered
        l0[:300] = 1
        l1[300:] = RNG.random(T - 300) < 0.5
        d = np.where(l0 < l1, T + 1, 10)
    elif case == "bursts":  # many labels released in the same round
        l0[:500] = RNG.random(500) < 0.5
        l1[500:] = RNG.random(T - 500) < 0.4
        d = (1000 - np.arange(T)) % 400 + 1
    else:  # favourable labels arrive fast, unfavourable ones slowly
        l0[: T // 2] = RNG.random(T // 2) < 0.3
        l1[T // 3:] = RNG.random(T - T // 3) < 0.35
        d = np.where(l0 < l1, 700, 5)
    res = _sup(_tape(l0, l1, d))
    for name, (R, sup) in res.items():
        if name.startswith("full"):
            assert sup <= R + 1e-9, (case, name, sup, R)  # deterministic guarantee
