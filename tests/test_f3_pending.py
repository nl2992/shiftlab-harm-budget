import json

import numpy as np

from shiftlab.paper3.joint.harness import make_policy
from shiftlab.paper3.riskbudget.comparators_pending import PendingEstimate, wilson_upper
from shiftlab.paper3.riskbudget.harness import all_regimes
from shiftlab.paper3.riskbudget.shield import RiskBudgetShield
from shiftlab.paper3.simulation import CONFIG_DIR, generate_tape, make_spec, run_policy

T = 300
_ARMS = json.loads((CONFIG_DIR / "f3_confirmation_arms_v1.json").read_text())["arms"]
INNER = next(a for a in _ARMS if a["name"] == "f3_pi1_R20")["inner"]


def test_q_one_reproduces_full_sampling_shield():
    regs = all_regimes()
    for rid in ("dropout_adverse", "expensive_switch", "bait_reversal"):
        spec = make_spec(regs[rid], T)
        for seed in range(5):
            tape, _ = generate_tape(regs[rid], seed, T)
            for R in (12, 20):
                a = run_policy(
                    RiskBudgetShield(make_policy(INNER, T), R, delta=0.0),
                    tape, spec, seed,
                )  # fmt: skip
                b = run_policy(
                    PendingEstimate(make_policy(INNER, T), R, "one"), tape, spec, seed
                )
                assert np.array_equal(a.a, b.a) and a.J == b.J


def test_estimates_are_bounded_and_ordered():
    assert wilson_upper(0, 0) == 1.0
    assert 0.2 < wilson_upper(2, 10) <= 1.0
    p = PendingEstimate(None, 20, "mean", name="m")
    u = PendingEstimate(None, 20, "ucb", name="u")
    for obj in (p, u):
        obj.n_lab, obj.n_bad = 40, 10
    assert p.q() == 0.0 <= u.q() <= 1.0
