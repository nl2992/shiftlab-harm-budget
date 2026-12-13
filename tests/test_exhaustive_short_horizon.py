"""Exact violation probabilities at short horizons (TMLR extension, roadmap section 11.2).

For every paired-loss sequence z in {-1, 0, +1}^T and declared delays, enumerate every outcome of the
shield's query coins (each sampled round draws one coin with its own predictable pi) and sum the
probability mass of paths whose realised harm exceeds R. The guarantee requires this exact
probability to be at most delta on every tape. Run for the frozen v2 paced shield and HALP variants.
"""

import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent / "paper3" / "riskbudget"))
from test_shield import hand_tape

from shiftlab.paper3.baselines import AlwaysChallenger
from shiftlab.paper3.contracts import Costs, ProblemSpec
from shiftlab.paper3.riskbudget import harm_summary
from shiftlab.paper3.riskbudget.adaptive_pacing import HALPShield
from shiftlab.paper3.riskbudget.shield_v2 import RiskBudgetShieldV2
from shiftlab.paper3.simulation import run_policy

VT = (1.0, 4.0, 16.0)


class _Scripted:
    """Stands in for the shield's coin rng: returns the scripted bits, then 0 (no query)."""

    def __init__(self, bits):
        self.bits, self.i = bits, 0

    def random(self):
        b = self.bits[self.i] if self.i < len(self.bits) else 0
        self.i += 1
        return 0.0 if b else 1.0  # 0.0 < pi always queries; 1.0 < pi never (pi <= 1)


def _make(kind, R, delta, d):
    kw = {"delta": delta, "pi_min": 0.25, "window": d, "v_targets": VT}
    if kind == "v2":
        return RiskBudgetShieldV2(AlwaysChallenger(), R, **kw)
    if kind == "halp":
        return HALPShield(AlwaysChallenger(), R, m_high=2.0, m_low=0.5, tau_s=0.3, tau_hi=0.5, **kw)
    return HALPShield(AlwaysChallenger(), R, m_high=2.0, m_low=0.25, tau_s=0.5, tau_hi=0.5, cong_thr=0.25, **kw)


def _run(kind, tape, spec, R, delta, d, bits):
    sh = _make(kind, R, delta, d)
    orig = sh.reset

    def reset(spec_, rng):
        orig(spec_, rng)
        sh.rng = _Scripted(bits)

    sh.reset = reset
    rec = run_policy(sh, tape, spec, 0)
    return sh, rec


def exact_violation(kind, z, d, T, k, R, delta, B):
    tape = hand_tape(np.array(z, float), d, T=T)
    spec = ProblemSpec(T=T, B=B, costs=Costs(c_q=0.05, k=k, c_compute=0.0), delay_known=d)
    p_viol, p_tot, n_leaves, stack = 0.0, 0.0, 0, [()]
    while stack:
        bits = stack.pop()
        sh, rec = _run(kind, tape, spec, R, delta, d, bits)
        if sh.rng.i > len(bits):  # a coin beyond the prefix was drawn: branch on it
            stack += [bits + (0,), bits + (1,)]
            continue
        pr = 1.0
        for e in sh.rec.values():
            if e["pi"] < 1.0:
                pr *= e["pi"] if e["queried"] else 1.0 - e["pi"]
        n_leaves += 1
        p_tot += pr
        if harm_summary(tape, rec, k)["sup_harm"] > R + 1e-9:
            p_viol += pr
    assert abs(p_tot - 1.0) < 1e-9, p_tot
    return p_viol, n_leaves


def _sweep(args):
    kind, T, k, R, delta, B = args
    worst, n_tapes, branched = 0.0, 0, 0
    for z in itertools.product((-1, 0, 1), repeat=T):
        for d in (1, 3, T + 1):
            p, leaves = exact_violation(kind, z, d, T, k, R, delta, B)
            worst = max(worst, p)
            n_tapes += 1
            branched += leaves > 1
    return args, worst, n_tapes, branched


CASES = [(6, 1.0, 5.0, 0.2, 2), (7, 0.5, 5.0, 0.5, 2)]


@pytest.mark.parametrize("kind", ["v2", "halp", "halp_cong"])
def test_exact_violation_probability_at_most_delta(kind):
    from multiprocessing import Pool

    with Pool(2) as pool:
        res = pool.map(_sweep, [(kind, *c) for c in CASES])
    for (_, T, k, R, delta, B), worst, n_tapes, branched in res:
        print(f"[{kind}] T={T} k={k} R={R} delta={delta} B={B}: {n_tapes} tapes, {branched} with coins, max P(viol) = {worst:.4f}")
        assert branched > 0  # the sampled path is exercised
        assert worst <= delta + 1e-12, (kind, T, worst)
