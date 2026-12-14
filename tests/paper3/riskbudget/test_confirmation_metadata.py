"""Explanatory metadata in the committed pooled confirmation summary agrees with its computed counts."""
import json
from pathlib import Path

import pytest

RES = Path(__file__).resolve().parents[3] / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"


@pytest.mark.parametrize("pred,n_key", [("P1", "n"), ("P2", "n")])
def test_pooled4_ci_note_matches_counts(pred, n_key):
    p = json.loads((RES / "confirmation_summary_pooled4.json").read_text())["primary"][pred]
    n, g = p[n_key], p["n_groups"]
    if g <= 1:
        assert "one source group" in p["ci_note"]
    else:
        assert f"{n} qualifying pairs from {g} independent source groups" in p["ci_note"]


def test_pooled4_p2_counts():
    p2 = json.loads((RES / "confirmation_summary_pooled4.json").read_text())["primary"]["P2"]
    assert (p2["n"], p2["n_groups"]) == (4, 3)
    assert len(p2["values"]) == p2["n"]
