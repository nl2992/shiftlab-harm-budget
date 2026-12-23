"""Scenario set of the development grid (configs/tmlr_extension/development_grid.json), shared by the fair-comparator and calibration runners."""

import itertools

from shiftlab.harmbudget.riskbudget.harness_v3 import scarce_regimes
from shiftlab.harmbudget.simulation import Regime


def scenarios(grid: dict) -> dict:
    """id -> (Regime, explicit window or None)."""
    sc = scarce_regimes()
    g = grid["scenarios"]
    out = {}
    for r, d, p in itertools.product(g["base"]["r"], g["base"]["d"], g["base"]["paths"]):
        rid = f"sc_r{r}_d{d}_{p}"
        out[rid] = (sc[rid], None)
    for rid in g["budget"]["from"]:
        for B in g["budget"]["B"]:
            reg = sc[rid]
            out[f"{rid}_B{B}"] = (Regime(f"{rid}_B{B}", reg.params, reg.costs, int(B)), None)
    for rid in g["dropout"]["from"]:
        reg = sc[rid]
        prm = {**reg.params, "delay": dict(g["dropout"]["delay"])}
        out[f"{rid}_drop30"] = (Regime(f"{rid}_drop30", prm, reg.costs, reg.B), int(g["dropout"]["window"]))
    return out
