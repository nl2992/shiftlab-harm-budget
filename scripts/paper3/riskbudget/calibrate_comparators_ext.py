"""TMLR extension: recalibrate the budget-aware comparators at the confirmation settings.

The original calibration (calibrate_comparators.py -> f3_calibrated_comparators_v1.json) used k = 3,
T = 300, R in {12, 20, 30} on 30 simulation regimes. The extension evaluates at k = 5, T = 2000,
R = 2k + h with h in {14, 50}; StopLossMargin's margin c is absolute, so the old values do not transfer.
Same procedure and standard: smallest c in {0..R} (stop-loss) and largest CUSUM threshold in
{.5,1,2,3,4,6,8,12} (cusumrb) with violation rate P(sup H > R) <= 0.05 in EVERY scenario of
configs/tmlr_extension/development_grid.json, on 100 ext_dev_validate seeds (offset 3000).
If none qualifies, the most conservative value is recorded as a fallback.

    .venv/bin/python scripts/paper3/riskbudget/calibrate_comparators_ext.py --workers 9
Writes configs/tmlr_extension/calibrated_comparators_ext.json (written once).
"""

import argparse
import datetime
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from run_adaptive_pacing import scenarios

from shiftlab.paper3.joint.harness import make_policy
from shiftlab.paper3.riskbudget.comparators_cal import (
    CusumRollbackBudget,
    StopLossMargin,
)
from shiftlab.paper3.riskbudget.harness import ROOT
from shiftlab.paper3.riskbudget.metrics import harm_summary
from shiftlab.paper3.simulation import CONFIG_DIR, generate_tape, make_spec, run_policy

K, HS, T, DELTA, EPS = 5.0, (14, 50), 2000, 0.05, 1e-9
HGRID = (0.5, 1, 2, 3, 4, 6, 8, 12)
INNER = next(a for a in json.loads((CONFIG_DIR / "f3_confirmation_arms_v1.json").read_text())["arms"] if a["name"] == "wald_cut")["policy"]
GRID_CFG = ROOT / "configs" / "tmlr_extension" / "development_grid.json"
SEEDS = ROOT / "configs" / "tmlr_extension" / "seed_registry.json"
OUT_CFG = ROOT / "configs" / "tmlr_extension" / "calibrated_comparators_ext.json"
OUT = ROOT / "outputs" / "paper3" / "riskbudget" / "tmlr_extension" / "development" / "calib_ext"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"


def grid():
    g = []
    for h in HS:
        R = 2 * K + h
        g += [("stoploss_cal", R, float(c)) for c in range(int(R) + 1)]
        g += [("cusumrb_cal", R, float(v)) for v in HGRID]
    return g


def build(kind, R, v):
    inner = make_policy(INNER, T)
    return StopLossMargin(inner, R, v) if kind == "stoploss_cal" else CusumRollbackBudget(inner, v, R)


_SC = _G = None


def _init():
    global _SC, _G
    _SC, _G = scenarios(json.loads(GRID_CFG.read_text())), grid()


def _task(args):
    sid, seed = args
    reg, _ = _SC[sid]
    tape, _ = generate_tape(reg, seed, T)
    spec = make_spec(reg, T)
    J, S = [], []
    for kind, R, v in _G:
        rec = run_policy(build(kind, R, v), tape, spec, seed)
        J.append(float(rec.J))
        S.append(harm_summary(tape, rec, spec.costs.k)["sup_harm"])
    return sid, seed, J, S


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--seeds", type=int, default=100)
    a = ap.parse_args()
    if OUT_CFG.exists():
        sys.exit(f"{OUT_CFG} exists; calibration is written once")
    lo = json.loads(SEEDS.read_text())["blocks"]["ext_dev_validate"][0] + 3000
    seeds = list(range(lo, lo + a.seeds))
    sids, g = list(scenarios(json.loads(GRID_CFG.read_text()))), grid()
    spec0 = make_spec(scenarios(json.loads(GRID_CFG.read_text()))[sids[0]][0], T)
    assert spec0.costs.k == K, spec0.costs.k
    ri, si = {r: i for i, r in enumerate(sids)}, {s: i for i, s in enumerate(seeds)}
    J = np.full((len(g), len(sids), len(seeds)), np.nan)
    S = np.full_like(J, np.nan)
    t0 = time.time()
    tasks = [(r, s) for r in sids for s in seeds]
    with Pool(a.workers, initializer=_init, maxtasksperchild=200) as pool:
        for n, (sid, s, j, sup) in enumerate(pool.imap_unordered(_task, tasks, chunksize=2)):
            J[:, ri[sid], si[s]], S[:, ri[sid], si[s]] = j, sup
            if (n + 1) % 400 == 0:
                print(f"{n + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "calib.npz", J=J, S=S, seeds=seeds, sids=sids)
    cfg = {"version": "tmlr_ext_calibrated_comparators_v1",
           "standard": {"violation_rate_max_every_scenario": DELTA, "seeds": [seeds[0], seeds[-1]], "T": T, "k": K,
                        "scenarios": len(sids), "grid": "configs/tmlr_extension/development_grid.json", "inner": "wald_cut",
                        "c_grid": "0..R, smallest meeting", "h_grid": list(HGRID), "h_rule": "largest meeting"},
           "calibration": {}}  # fmt: skip
    for h in HS:
        R, ent = 2 * K + h, {}
        for kind in ("stoploss_cal", "cusumrb_cal"):
            front = []
            for i in [i for i, x in enumerate(g) if x[0] == kind and x[1] == R]:
                viol = (S[i] > R + EPS).mean(1)
                w = int(np.argmax(viol))
                front.append({"value": g[i][2], "pooled_J": float(J[i].mean()), "worst_viol": float(viol[w]),
                              "worst_scenario": sids[w], "pooled_viol": float(viol.mean()), "meets": bool(viol.max() <= DELTA + EPS)})  # fmt: skip
            ok = [f for f in front if f["meets"]]
            if kind == "stoploss_cal":
                pick = min(ok, key=lambda f: f["value"]) if ok else max(front, key=lambda f: f["value"])
            else:
                pick = max(ok, key=lambda f: f["value"]) if ok else min(front, key=lambda f: f["value"])
            ent[kind] = {"chosen": pick["value"], "standard_reached": bool(ok), "chosen_stats": pick, "frontier": front}
        cfg["calibration"][f"h{h}"] = ent
    OUT_CFG.write_text(json.dumps(cfg, indent=1))
    chosen = {hk: {kk: (vv["chosen"], vv["standard_reached"]) for kk, vv in v.items()} for hk, v in cfg["calibration"].items()}
    rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "workstream": "F3_tmlr_ext", "stage": "calibrate_comparators_ext",
           "config": {"seeds": [seeds[0], seeds[-1]], "T": T, "k": K, "chosen": chosen}, "wall_clock_s": time.time() - t0}  # fmt: skip
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(chosen, indent=1))


if __name__ == "__main__":
    main()
