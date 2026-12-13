"""TMLR extension Stage 2: HALP development runs on the synthetic grid (configs/tmlr_extension/development_grid.json).

    .venv/bin/python scripts/paper3/riskbudget/run_adaptive_pacing.py --round 1 --workers 9
    .venv/bin/python scripts/paper3/riskbudget/run_adaptive_pacing.py --round 2 --arms <json list of arm dicts> ...

Writes outputs/paper3/riskbudget/tmlr_extension/development/halp_r<round>/<scenario>.json with arrays
(arm, seed) per field, plus _arms.json, and a ledger row.
"""

import argparse
import copy
import datetime
import itertools
import json
import subprocess
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from shiftlab.paper3.riskbudget.adaptive_pacing import HALP_DIAG, make_halp_arm
from shiftlab.paper3.riskbudget.harness import ROOT
from shiftlab.paper3.riskbudget.harness_v2 import make_arm_v2
from shiftlab.paper3.riskbudget.harness_v3 import (
    _frozen_arm,
    load_frozen_v3,
    scarce_regimes,
    v3_arm,
)
from shiftlab.paper3.riskbudget.metrics import harm_summary
from shiftlab.paper3.simulation import Regime, generate_tape, make_spec, run_policy

GRID = ROOT / "configs" / "tmlr_extension" / "development_grid.json"
SEEDS = ROOT / "configs" / "tmlr_extension" / "seed_registry.json"
OUT = ROOT / "outputs" / "paper3" / "riskbudget" / "tmlr_extension" / "development"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
FIELDS = ("J", "J_never", "n_queries", "sup_harm", "frac_time_deployed", *HALP_DIAG)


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


def round1_arms(grid: dict) -> list[dict]:
    k = grid["k"]
    arms = [_frozen_arm("never"), _frozen_arm("wald_cut")]
    v3 = load_frozen_v3()
    paced_shield = copy.deepcopy(_frozen_arm("f3v2d_R20")["shield"])
    bases = {"paced": paced_shield, "v3": v3}
    for h in grid["hs"]:
        R = 2 * k + h
        arms.append(_frozen_arm("f3_pi1_R20", f"full_h{h}", R))
        arms.append(_frozen_arm("f3v2d_R20", f"paced_h{h}", R))
        arms.append(v3_arm(v3, R, f"v3_h{h}"))
        hv = grid["arms_per_h"]["halp_v1"]
        for base in hv["bases"]:
            for mh, ml, ts, th in itertools.product(hv["m_high"], hv["m_low"], hv["tau_s"], hv["tau_hi"]):
                arms.append(halp(bases[base], R, f"v1_{base}_mh{mh}_ml{ml}_ts{ts}_th{th}_h{h}",
                                 {"m_high": mh, "m_low": ml, "tau_s": ts, "tau_hi": th}))  # fmt: skip
        for base in grid["arms_per_h"]["halp_v2"]["bases"]:
            for lr in grid["arms_per_h"]["halp_v2"]["label_reserve_frac"]:
                sh = {**copy.deepcopy(bases[base]), "label_reserve_frac": lr}
                arms.append(halp(sh, R, f"v2_{base}_lr{lr}_h{h}", {}))
    return arms


def halp(shield: dict, R: float, name: str, params: dict) -> dict:
    inner = _frozen_arm("wald_cut")["policy"]
    return {"name": name, "type": "halp", "inner": inner, "R": R, "shield": copy.deepcopy(shield), "halp": params}


def build(arm: dict, T: int, window: int | None):
    a = copy.deepcopy(arm)
    if window is not None and a["type"] in ("f3v2", "halp"):
        a["shield"]["window"] = window
    return make_halp_arm(a, T) if a["type"] == "halp" else make_arm_v2(a, T)


_SC: dict = {}
_ARMS: list = []
_T = 0


def _init(grid, arms):
    global _SC, _ARMS, _T
    _SC, _ARMS, _T = scenarios(grid), arms, grid["T"]


def _task(args):
    sid, seed = args
    reg, window = _SC[sid]
    tape, _ = generate_tape(reg, seed, _T)
    spec = make_spec(reg, _T)
    rows = []
    for arm in _ARMS:
        pol = build(arm, _T, window)
        rec = run_policy(pol, tape, spec, seed)
        row = {"J": rec.J, "J_never": float(tape.ell[:, 0].sum()), "n_queries": float(rec.ledger["n_queries"]),
               "frac_time_deployed": float(np.mean(rec.a)), **harm_summary(tape, rec, spec.costs.k)}  # fmt: skip
        for f in HALP_DIAG:
            row[f] = float(getattr(pol, f)) if hasattr(pol, f) else None
        rows.append(row)
    return sid, seed, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--arms", help="JSON file with an arm list (round 2+); default: round-1 grid")
    ap.add_argument("--n-seeds", type=int, default=None)
    ap.add_argument("--seed-block", default="ext_dev_screen")
    ap.add_argument("--limit", type=int, default=0, help="smoke: first N scenarios")
    a = ap.parse_args()
    grid = json.loads(GRID.read_text())
    arms = json.loads(Path(a.arms).read_text()) if a.arms else round1_arms(grid)
    n = a.n_seeds or grid["n_seeds_round1"]
    lo = json.loads(SEEDS.read_text())["blocks"][a.seed_block][0]
    seeds = list(range(lo + 1000 * a.round, lo + 1000 * a.round + n))
    out = OUT / f"halp_r{a.round}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "_arms.json").write_text(json.dumps(arms, indent=1, default=float))
    sids = list(scenarios(grid))[: a.limit or None]
    names = [x["name"] for x in arms]
    t0 = time.time()
    with Pool(a.workers, initializer=_init, initargs=(grid, arms), maxtasksperchild=200) as pool:
        for sid in sids:
            path = out / f"{sid}.json"
            if path.exists():
                continue
            res = {s: rows for _, s, rows in pool.imap_unordered(_task, [(sid, s) for s in seeds], 1)}
            body = {"scenario": sid, "seeds": seeds, "arms": names,
                    "fields": {f: [[res[s][i][f] for s in seeds] for i in range(len(names))] for f in FIELDS}}  # fmt: skip
            path.write_text(json.dumps(body))
            print(f"{sid} done {time.time() - t0:.0f}s", flush=True)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "git_sha": sha, "git_dirty": True,
           "workstream": "F3_tmlr_ext", "stage": f"halp_round{a.round}",
           "config": {"grid": str(GRID.relative_to(ROOT)), "seeds": [seeds[0], seeds[-1]], "n_arms": len(arms),
                      "scenarios": len(sids), "workers": a.workers, "limit": a.limit},
           "results": {"out": str(out.relative_to(ROOT))}, "wall_clock_s": time.time() - t0, "note": "TMLR extension Stage 2"}  # fmt: skip
    if not a.limit:
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, default=float) + "\n")
    print(f"{len(sids)} scenarios x {n} seeds x {len(arms)} arms in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
