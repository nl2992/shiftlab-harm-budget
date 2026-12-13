"""HALP (adaptive_pacing.py): reduction to v2, validity under aggressive factors, budget, edge cases."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent / "paper3" / "riskbudget"))
from test_shield import REGIMES, K, T, _inners, hand_spec, hand_tape

from shiftlab.paper3.baselines import AlwaysChallenger
from shiftlab.paper3.contracts import ProblemSpec
from shiftlab.paper3.riskbudget import harm_path, harm_summary
from shiftlab.paper3.riskbudget.adaptive_pacing import HALPShield
from shiftlab.paper3.riskbudget.shield_v2 import RiskBudgetShieldV2
from shiftlab.paper3.simulation import generate_tape, make_spec, run_policy, seeds_for

V3 = {"pi_min": 0.25, "label_reserve_frac": 0.25, "delta": 0.05, "v_targets": (4.0, 16.0, 64.0, 256.0, 1024.0, 4096.0)}
AGGRESSIVE = {"m_high": 2.0, "m_low": 0.5, "tau_s": 0.3, "tau_hi": 0.5}


@pytest.mark.parametrize("inner", ["always", "wald"])
def test_factor_one_reproduces_v2(inner):
    n = 0
    for rid in ("stationary_better", "abrupt_harmful", "bait_reversal", "label_dropout"):
        reg = REGIMES[rid]
        spec = make_spec(reg, T)
        for s in seeds_for("smoke", 5):
            tape, _ = generate_tape(reg, s, T)
            for R in (12, 30):
                a = run_policy(RiskBudgetShieldV2(_inners()[inner], R, **V3), tape, spec, s)
                b = run_policy(HALPShield(_inners()[inner], R, **V3), tape, spec, s)
                assert np.array_equal(a.a, b.a) and np.array_equal(a.q, b.q), (rid, s, R)
                n += 1
    assert n == 4 * 5 * 2


def _adv(name):
    rng = np.random.default_rng(0)
    dense = np.where(rng.random(T) < 0.5, -1.0, 0.0)
    bait = np.r_[np.ones(40), -np.ones(T - 40)]
    return {
        "all_harm_d3": hand_tape(-np.ones(T), 3),
        "dense_harm_d4": hand_tape(dense, 4),
        "bait_then_harm_d5": hand_tape(bait, 5),
        "bait_then_harm_d30": hand_tape(bait, 30),
    }[name]


def _cell(args):
    tname, B, pm, R, delta, n_seeds, halp = args
    tape = _adv(tname)
    spec = ProblemSpec(T=T, B=B, costs=hand_spec(B=B).costs, delay_known=5)
    viol = det_viol = inner_viol = samp = 0
    for s in range(n_seeds):
        sh = HALPShield(AlwaysChallenger(), R, delta=delta, pi_min=pm, window=6, **halp)
        rec = run_policy(sh, tape, spec, s)
        v = harm_summary(tape, rec, K)["sup_harm"] > R + 1e-9
        viol += v
        samp += sh.n_sampled > 0
        det_viol += v and sh.n_sampled == 0
        inner_viol += bool(np.any(harm_path(tape, rec, K) > sh.Hb + 1e-9))
    return args, viol, det_viol, inner_viol, samp


@pytest.mark.parametrize("halp", [AGGRESSIVE, {**AGGRESSIVE, "cong_thr": 0.25}, {"m_high": 1.0, "m_low": 0.25, "tau_s": 0.0, "tau_hi": 0.0}])
def test_aggressive_factors_keep_violation_rate(halp):
    """Same adversarial cells as the v2 test, delta = .1, 2000 seeds: rate <= delta + 3 se."""
    from multiprocessing import Pool

    delta, n_seeds = 0.1, 2000
    tol = 3 * np.sqrt(delta * (1 - delta) / n_seeds)
    cells = [
        ("all_harm_d3", 15, 0.25, 12, delta, n_seeds, halp),
        ("bait_then_harm_d5", 15, 0.5, 12, delta, n_seeds, halp),
        ("bait_then_harm_d30", 30, 0.25, 12, delta, n_seeds, halp),
        ("bait_then_harm_d5", 30, 0.25, 20, delta, n_seeds, halp),
        ("dense_harm_d4", 15, 0.25, 12, delta, n_seeds, halp),
    ]
    with Pool(5) as pool:
        res = pool.map(_cell, cells)
    sampled_any = 0
    for args, viol, det_viol, inner_viol, samp in res:
        assert det_viol == 0, args[:4]
        assert viol / n_seeds <= delta + tol, (args[:4], viol / n_seeds)
        assert inner_viol / n_seeds <= delta + tol, (args[:4], inner_viol / n_seeds)
        sampled_any += samp
    assert sampled_any > 0


@pytest.mark.parametrize("B", [0, 1, 6, 40])
def test_budget_never_exceeded_and_exhaustion_counted(B):
    for rid in ("stationary_better", "abrupt_harmful", "label_dropout"):
        reg = REGIMES[rid]
        spec = ProblemSpec(T=T, B=B, costs=reg.costs, delay_known=make_spec(reg, T).delay_known)
        for s in seeds_for("smoke", 4):
            tape, _ = generate_tape(reg, s, T)
            sh = HALPShield(_inners()["wald"], 20, **{**V3, **AGGRESSIVE})
            rec = run_policy(sh, tape, spec, s)
            assert rec.q.sum() <= B
            assert 0 <= sh.n_rollbacks_exhausted <= sh.n_forced_rollbacks


def test_edge_cases_deterministic_guarantee():
    """Zero headroom, k > budget, infinite delay, no / all disagreements: never above R (pi = 1 paths)."""
    for z, d in ((-np.ones(T), 3), (-np.ones(T), T + 1), (np.zeros(T), 3), (np.ones(T), 3), (np.r_[np.ones(20), -np.ones(T - 20)], 2)):
        tape = hand_tape(z, d)
        for R in (0.0, 2 * K, 2 * K + 1, 30.0):
            for B in (0, 5):
                spec = hand_spec(B=B)
                sh = HALPShield(AlwaysChallenger(), R, pi_min=1.0, **AGGRESSIVE)
                rec = run_policy(sh, tape, spec, 1)
                assert harm_summary(tape, rec, K)["sup_harm"] <= R + 1e-9, (R, B, d)
                if R < 2 * K:
                    assert rec.a.sum() == 0


def test_bad_parameters_rejected():
    with pytest.raises(ValueError):
        HALPShield(AlwaysChallenger(), 20, m_high=0.5)
    with pytest.raises(ValueError):
        HALPShield(AlwaysChallenger(), 20, m_low=1.5)
