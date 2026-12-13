"""Regression tests for the statistical corrections after the external review of 2026-12-13."""

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/paper3/riskbudget"))

from analyze_confirmation import wilson_hi, wilson_lo  # noqa: E402

RES = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/confirmation_summary.json"


def test_wilson_upper_bound_values():
    # zero violations: the upper bound, not the lower, is the informative one
    assert wilson_lo(0, 100) == 0.0
    assert math.isclose(wilson_hi(0, 100), 0.0370, abs_tol=5e-4)
    assert math.isclose(wilson_hi(0, 300), 0.0126, abs_tol=5e-4)
    for k, n in ((3, 50), (10, 1000), (0, 17100)):
        assert wilson_lo(k, n) <= k / n <= wilson_hi(k, n)


def test_p1_p2_reported_without_interval():
    p = json.loads(RES.read_text())["primary"]
    for key in ("P1", "P2"):
        assert p[key]["ci"] is None and "descriptive" in p[key]["ci_note"]
        assert p[key]["boot_conditional"]["n_valid"] < p[key]["boot_conditional"]["B"]  # resamples were dropped
    assert p["P1"]["k"] == p["P1"]["n"]
    assert p["P2"]["n_groups"] == 1


def test_p3_upper_bound_check_reported():
    p3 = json.loads(RES.read_text())["primary"]["P3"]
    assert p3["full_runs_over_R_all_cells"] == 0
    assert p3["selector_max_wilson_hi_all_cells"] <= 0.05 and p3["upper_bound_check"]


# ---- 1c: the selector's input is label-free prediction disagreement
import numpy as np  # noqa: E402
import pytest  # noqa: E402

from shiftlab.paper3.riskbudget.shield_selector import episode_features, features_from_disagreement  # noqa: E402


def test_zero_one_loss_disagreement_equals_prediction_disagreement():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, (4, 500))
    p0, p1 = rng.integers(0, 2, (4, 500)), rng.integers(0, 2, (4, 500))
    l0, l1 = (p0 != y).astype(int), (p1 != y).astype(int)
    assert np.array_equal(l0 != l1, p0 != p1)
    for e in range(4):
        assert episode_features(l0, l1, e, 100, 50, 200, 500) == features_from_disagreement(p0 != p1, e, 100, 50, 200, 500)


def test_episode_features_rejects_non_binary_loss():
    l0 = np.array([[0.2, 0.0], [0.5, 1.0]])
    with pytest.raises(ValueError):
        episode_features(l0, np.zeros_like(l0), 1, 10, 5.0, 10, 2)


def test_features_use_only_earlier_episodes():
    d = np.zeros((3, 10), dtype=np.int8)
    d[2] = 1  # the current episode's disagreement must not be read
    assert features_from_disagreement(d, 2, 10, 5.0, 10, 10).rho_hat == 0.0
    assert features_from_disagreement(d, 0, 10, 5.0, 10, 10).rho_hat is None


def test_confirmation_caches_store_prediction_disagreement():
    for f in sorted((ROOT / "data/confirmation_losses").glob("*.npz")):
        z = np.load(f)
        assert np.array_equal(z["disagree"].astype(bool), z["l0"] != z["l1"]), f.name
