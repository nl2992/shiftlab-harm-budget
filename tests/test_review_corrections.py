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
