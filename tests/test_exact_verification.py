import numpy as np

from shiftlab.harmbudget.riskbudget.exact import DELTAS, K, enumerate_paths, exact_violation_probability, factory, random_tape


def test_coin_path_enumeration_has_no_discrepancies_and_respects_delta():
    rng = np.random.default_rng(2026)
    n = 0
    for _ in range(25):
        tape = random_tape(rng, 5)
        for R in (5.0, 7.0):
            for pi_min, delta in ((0.5, 0.05), (0.25, 0.10), (1.0, 0.05)):
                o = enumerate_paths(factory(R, delta, pi_min), tape, K, int(rng.choice((0, 2, 99))), 2, delta, R)
                assert not o["discrepancies"]
                assert o["p_viol"] <= delta + 1e-12
                if pi_min == 1.0:
                    assert o["max_sup"] <= R + 1e-9  # deterministic under full sampling
                n += 1
    assert n == 150


def test_exact_width_dp_stays_below_delta():
    for d in DELTAS:
        for pi in (0.25, 0.5):
            for chi in (1.0, -1.0):
                assert exact_violation_probability(pi, chi, d, 60, True) <= d + 1e-12


def test_diagnostic_width_scale_can_fail():
    assert max(exact_violation_probability(pi, c, 0.05, 120, True, scale=0.3) for pi in (0.25, 0.5) for c in (1.0, -1.0)) > 0.05
