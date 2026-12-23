"""F3 v2 comparison harness (spec 03F section 6): arms, tuning space, per-tape runners.

v1 arm definitions in ``harness.py`` are untouched; this module adds the ``f3v2`` arm type and
the v2 arm list. Frozen tuned configs are read from ``outputs/harmbudget/riskbudget/tuning_v2``.
"""

from __future__ import annotations

import json
import time

import numpy as np

from ..joint.harness import make_policy
from ..simulation import (
    SimulationEvaluator,
    generate_tape,
    load_regimes,
    make_spec,
    run_policy,
)
from .harness import FIELDS, ROOT, all_regimes, make_arm, tuned
from .metrics import harm_summary
from .shield_v2 import RiskBudgetShieldV2

T_DEFAULT = 300
RS_V2 = (8, 10, 12, 15, 20, 30, 45)
TUNE_DIR = ROOT / "outputs" / "harmbudget" / "riskbudget" / "tuning_v2"
DELTA = 0.05
FIELDS_V2 = FIELDS + ("n_blind", "n_sampled", "n_pi1", "mean_pi")
DIAG = (
    "n_forced_rollbacks",
    "n_vetoed_promotions",
    "rode_out",
    "I_max",
    "n_blind",
    "n_sampled",
    "n_pi1",
    "mean_pi",
)


# ------------------------------------------------------------------------------------------
# configs
# ------------------------------------------------------------------------------------------
def _wald(lam, gamma, stop) -> dict:
    return {
        "kind": "wald",
        "params": {"lam": lam, "gamma": gamma, "acq": "paced", "stop": stop},
        "name": "wald_cut",
    }


def default_v2_config() -> dict:
    """Config 0: tuned wald_cut inner + documented shield defaults."""
    p = tuned("wald_cut")["params"]
    return {
        "inner": {"lam": p["lam"], "gamma": p["gamma"], "stop": p["stop"]},
        "shield": {
            "label_reserve_frac": 0.25,
            "pi_min": 0.5,
            "blind_margin": None,
            "default_window": 10,
        },
    }


def default_v1_config() -> dict:
    p = tuned("wald_cut")["params"]
    return {
        "inner": {"lam": p["lam"], "gamma": p["gamma"], "stop": p["stop"]},
        "shield": {"label_reserve_frac": 0.25},
    }


def v2_arm(cfg: dict, R: float, name: str, **shield_override) -> dict:
    sh = {"delta": DELTA, **cfg["shield"], **shield_override}
    i = cfg["inner"]
    return {
        "name": name,
        "type": "f3v2",
        "inner": _wald(i["lam"], i["gamma"], i["stop"]),
        "R": R,
        "shield": sh,
    }


def v1_arm(cfg: dict, R: float, name: str) -> dict:
    i = cfg["inner"]
    return {
        "name": name,
        "type": "f3",
        "inner": _wald(i["lam"], i["gamma"], i["stop"]),
        "R": R,
        "shield": {"pi_menu": (1.0,), "delta": 0.0, **cfg["shield"]},
    }


def load_tuned(name: str) -> dict:
    d = json.loads((TUNE_DIR / f"{name}.json").read_text())
    return d["configs"][d["best"]]


# ------------------------------------------------------------------------------------------
# arms
# ------------------------------------------------------------------------------------------
def build_arms_v2() -> list[dict]:
    wc = tuned("wald_cut")
    arms = [{"name": "never", "type": "policy", "policy": {"kind": "never"}}]
    for n in ("wald_cut", "cusum", "gate_wald"):
        arms.append({"name": n, "type": "policy", "policy": tuned(n)})
    for h in (2, 4, 8):
        arms.append({"name": f"cusum_rb_h{h}", "type": "cusum_rb", "inner": wc, "h": float(h)})
    for R in (8, 12, 20, 30):
        arms.append({"name": f"stoploss_R{R}", "type": "stoploss", "inner": wc, "R": R})
    c1, c2d = default_v1_config(), default_v2_config()
    for R in (8, 12, 20, 30):
        arms.append(v1_arm(c1, R, f"f3_pi1_R{R}"))
    c1t = load_tuned("f3v1_tuned")
    for R in (8, 12, 20, 30):
        arms.append(v1_arm(c1t, R, f"f3v1t_R{R}"))
    for R in (8, 12, 20, 30):
        arms.append(v2_arm(c2d, R, f"f3v2d_R{R}"))
    c2 = load_tuned("f3v2")
    for R in RS_V2:
        arms.append(v2_arm(c2, R, f"f3v2_R{R}"))
    # ablations at R=20 on the tuned config (c2) and on the sampling default (c2d)
    for tag, cfg in (("f3v2_R20", c2), ("f3v2d_R20", c2d)):
        arms.append(v2_arm(cfg, 20, f"{tag}_pi1fixed", paced=False, pi_min=1.0))
        arms.append(v2_arm(cfg, 20, f"{tag}_noride", ride_out=False))
        if cfg["shield"]["blind_margin"] is None:
            arms.append(v2_arm(cfg, 20, f"{tag}_blind8", blind_margin=8.0))
        else:
            arms.append(v2_arm(cfg, 20, f"{tag}_noblind", blind_margin=None))
        for pm in (0.25, 0.5):
            if pm != cfg["shield"]["pi_min"]:
                arms.append(v2_arm(cfg, 20, f"{tag}_pimin{pm:g}", pi_min=pm))
    return arms


def make_arm_v2(spec: dict, T: int):
    if spec["type"] == "f3v2":
        inner = make_policy(spec["inner"], T)
        return RiskBudgetShieldV2(inner, spec["R"], **spec["shield"], name=spec["name"])
    return make_arm(spec, T)


# ------------------------------------------------------------------------------------------
# dev_v2 runner (all 30 regimes, many seeds)
# ------------------------------------------------------------------------------------------
_REG = None
_ARMS = None


def _init():
    global _REG, _ARMS
    _REG, _ARMS = all_regimes(), build_arms_v2()


def _task(args):
    rid, seed, T = args
    reg = _REG[rid]
    tape, truth = generate_tape(reg, seed, T)
    spec = make_spec(reg, T)
    ev = SimulationEvaluator(tape, truth, spec.costs)
    rows = []
    for arm in _ARMS:
        pol = make_arm_v2(arm, T)
        rec = run_policy(pol, tape, spec, seed)
        e = ev.evaluate(rec)
        row = {k: float(e[k]) for k in FIELDS if k in e}
        row.update(harm_summary(tape, rec, spec.costs.k))
        row["frac_time_deployed"] = float(np.mean(rec.a))
        for k in DIAG:
            if hasattr(pol, k):
                row[k] = float(getattr(pol, k))
        rows.append(row)
    return rid, seed, rows


# ------------------------------------------------------------------------------------------
# tuning runner (24 original regimes, tuning seeds): arms are (spec) dicts
# ------------------------------------------------------------------------------------------
_TREG = None
_TARMS = None


def _tinit(arms):
    global _TREG, _TARMS
    _TREG, _TARMS = load_regimes(), arms


def _ttask(args):
    rid, seed, T = args
    reg = _TREG[rid]
    tape, truth = generate_tape(reg, seed, T)
    spec = make_spec(reg, T)
    ev = SimulationEvaluator(tape, truth, spec.costs)
    out = []
    for arm in _TARMS:
        t0 = time.time()
        pol = make_arm_v2(arm, T)
        rec = run_policy(pol, tape, spec, seed)
        e = ev.evaluate(rec)
        hs = harm_summary(tape, rec, spec.costs.k)
        out.append(
            {
                "J": float(e["J"]),
                "J_never": float(e["J_never"]),
                "n_queries": float(e["n_queries"]),
                "sup_harm": hs["sup_harm"],
                "n_sampled": float(getattr(pol, "n_sampled", 0)),
                "sec": time.time() - t0,
            }
        )
    return rid, seed, out


