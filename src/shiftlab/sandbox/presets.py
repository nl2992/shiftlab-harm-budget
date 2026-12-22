"""Presets: five adversarial stress tapes (protocol AT1) and six simulated scenarios (regime simulator).

Stress tapes come from ``shiftlab.harmbudget.riskbudget.adversarial_tapes.build_tape`` (deterministic, oblivious). Scenarios come
from the regime simulator ``shiftlab.harmbudget.simulation.generate_tape`` with the base settings of
``configs/tmlr_extension/regime_experiments.json``. The inner promotion rule is the frozen Wald-with-cutoff rule on
scenarios and a scripted proposal on stress tapes.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np

from shiftlab.harmbudget.riskbudget.adversarial_tapes import build_tape
from shiftlab.harmbudget.riskbudget.harness import ROOT
from shiftlab.harmbudget.simulation import Tape

REGIME_FILE = ROOT / "configs/tmlr_extension/regime_experiments.json"


@dataclass(frozen=True)
class Preset:
    name: str
    kind: str  # "stress" | "scenario"
    title: str
    blurb: str
    T: int
    d: int  # label delay in rounds
    k: float = 5.0
    c_q: float = 0.05
    stress: tuple | None = None  # (tape name, availability)
    scenario: dict | None = None  # path knots key and delay spec


_STRESS = [
    ("A_all_harm", "fixed_delay", "Every round harms", "The challenger is worse on every disagreement. Labels return after d rounds."),
    ("B_delayed_reversal", "fixed_delay", "Delayed reversal", "Benefit for the first third, then harm. The reversal is visible only after d rounds."),
    ("C_alternating", "fixed_delay", "Alternating gain and loss", "Gain and loss alternate every round; the inner rule always proposes the challenger."),
    ("D_late_deterioration", "adverse_dropout", "Late deterioration, bad labels lost", "Benefit for two thirds of the horizon, then harm. Labels showing harm never return."),
    ("E_sparse_bursts", "fixed_delay", "Sparse bursts", "Short bursts of disagreement, each as long as the delay, separated by quiet gaps."),
]
_SCEN = [
    ("persistent_benefit", "benstrong", {"kind": "fixed"}, "Persistent benefit", "The challenger is better on most disagreements throughout."),
    ("harmful_challenger", "harmful", {"kind": "fixed"}, "Harmful challenger", "The challenger is worse on most disagreements throughout."),
    ("benefit_then_reversal", "reversal", {"kind": "fixed"}, "Benefit, then reversal", "Good at first, then the challenger's advantage collapses."),
    ("late_benefit", "latebenefit", {"kind": "fixed"}, "Late benefit", "Neutral at first, then clearly better in the second half."),
    ("adverse_dropout", "benstrong", {"kind": "dropout_adverse", "p_drop": 0.6}, "Adverse label loss", "Persistent benefit, but 60% of the labels that would show harm never return."),
    ("independent_dropout", "benstrong", {"kind": "dropout", "p_drop": 0.3}, "Independent label loss", "Persistent benefit, but 30% of requested labels are lost at random."),
]

PRESETS: dict[str, Preset] = {}
for _n, _av, _t, _b in _STRESS:
    PRESETS[f"stress/{_n}"] = Preset(f"stress/{_n}", "stress", _t, _b, T=120, d=10, stress=(_n, _av))
for _n, _kn, _dl, _t, _b in _SCEN:
    PRESETS[f"scenario/{_n}"] = Preset(f"scenario/{_n}", "scenario", _t, _b, T=800, d=25, scenario={"knots": _kn, "delay": _dl})


def preset_names() -> list[str]:
    return list(PRESETS)


def base() -> dict:
    return json.loads(REGIME_FILE.read_text())["base"]


def stress_tape(p: Preset):
    """Returns (Tape for the simulation loop, scripted proposal, per-round gain z)."""
    name, av = p.stress
    g, z, delay, prop = build_tape(name, p.T, p.d, av)
    z_arr = np.array(z, float)
    g_arr = np.array(g, bool)
    # exposed round: z = +1 means the challenger is right (loss 0) and the incumbent wrong (loss 1); z = -1 the reverse.
    ell0 = np.where(g_arr & (z_arr > 0), 1.0, 0.0)
    ell1 = np.where(g_arr & (z_arr < 0), 1.0, 0.0)
    dl = np.array([p.T * 10 if v is None else int(v) for v in delay], int)  # a label that never returns
    tape = Tape(np.column_stack([ell0, ell1]), g_arr, np.zeros((p.T, 1)), dl, {"preset": p.name})
    return tape, np.array(prop, int), z_arr


def scenario_tape(p: Preset, seed: int):
    from shiftlab.harmbudget.contracts import Costs
    from shiftlab.harmbudget.simulation import Regime, generate_tape, make_spec

    b = base()
    r = 0.25
    delay = dict(p.scenario["delay"])
    delay["d"] = p.d
    B = int(round(0.4 * r * p.T))
    reg = Regime(p.name, {"r": r, **{k: b[k] for k in ("e_both", "rho", "x_scale")}, "delay": delay,
                          "path": {"type": "steps", "knots": b["paths"][p.scenario["knots"]]}}, Costs(c_q=p.c_q, k=p.k), B)  # fmt: skip
    tape, _truth = generate_tape(reg, seed, p.T)
    return tape, make_spec(reg, p.T), B
