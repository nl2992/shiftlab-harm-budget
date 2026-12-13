"""Risk-tolerance frontier (configs/tmlr_extension/risk_sens_RS1.json).

Paced shield at delta in {.01, .05, .10} next to every budget-respecting comparator, in four simulated
regimes at x = .5, h in {14, 50}; 2,000 seeds per cell from ext_risk_sens.
    .venv/bin/python scripts/paper3/riskbudget/run_risk_sens.py --workers 9
Output: outputs/paper3/riskbudget/tmlr_extension/risk_sens/runs.npz
"""
from __future__ import annotations

import argparse
import copy
import datetime
import hashlib
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_fair_comparators import arms, build  # noqa: E402

from shiftlab.paper3.contracts import Costs  # noqa: E402
from shiftlab.paper3.riskbudget.harness import ROOT  # noqa: E402
from shiftlab.paper3.riskbudget.metrics import harm_summary  # noqa: E402
from shiftlab.paper3.simulation import Regime, generate_tape, make_spec, run_policy  # noqa: E402

TX = ROOT / "configs/tmlr_extension"
PROTO, REG = TX / "risk_sens_RS1.json", TX / "regime_experiments.json"
OUT = ROOT / "outputs/paper3/riskbudget/tmlr_extension/risk_sens"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
REGIMES = {"stable_benefit": ("benstrong", "fixed"), "harmful_reversal": ("reversal", "fixed"),
           "adverse_delay": ("benweak", "delay_adverse400"), "adverse_dropout": ("benweak", "dropout_adverse60")}  # fmt: skip
DELTAS = (0.01, 0.05, 0.10)
FIELDS = ("J", "J_never", "sup_harm", "n_queries", "n_promotions", "n_rollbacks", "frac_time_deployed")
X = 0.5


def cells(base, e4):
    out = []
    for rg, (path, fb) in REGIMES.items():
        for h in (14, 50):
            d = max(1, round(X * h / base["r"]))
            dl = {"kind": "fixed", "d": d} if fb == "fixed" else {**e4[fb], "d": d}
            out.append({"id": f"{rg}_h{h}", "regime": rg, "h": h, "path": path, "d": d, "delay": dl})
    return out


def arm_list(h):
    src = {a["name"]: a for a in arms()}
    out = [copy.deepcopy(src["never"]), copy.deepcopy(src["wald_cut"]), copy.deepcopy(src[f"full_wald_h{h}"])]
    for dl in DELTAS:
        a = copy.deepcopy(src[f"paced_wald_h{h}"])
        a["name"], a["shield"]["delta"] = f"paced_d{dl:g}", dl
        out.append(a)
    out += [copy.deepcopy(src[f"{n}_h{h}"]) for n in ("detpaced_wald", "stoploss_cal", "cusumrb_cal")]
    for a in out:
        a["name"] = a["name"].replace(f"_h{h}", "")
    return out


ARM_NAMES = [a["name"] for a in arm_list(14)]
_C: dict = {}


def _init():
    _C["base"] = json.loads(REG.read_text())["base"]


def _task(args):
    i, cell, seed = args
    b = _C["base"]
    reg = Regime(cell["id"], {**{k: b[k] for k in ("r", "e_both", "rho", "x_scale")}, "delay": cell["delay"],
                              "path": {"type": "steps", "knots": b["paths"][cell["path"]]}}, Costs(c_q=b["c_q"], k=b["k"]), b["B"])  # fmt: skip
    tape, _ = generate_tape(reg, seed, b["T"])
    spec = make_spec(reg, b["T"])
    rows = []
    for a in arm_list(cell["h"]):
        rec = run_policy(build(a, b["T"], cell["d"]), tape, spec, seed)
        act = np.asarray(rec.a, int)
        prev = np.r_[0, act[:-1]]
        rows.append([rec.J, float(tape.ell[:, 0].sum()), harm_summary(tape, rec, b["k"])["sup_harm"], float(rec.ledger["n_queries"]),
                     float(((act == 1) & (prev == 0)).sum()), float(((act == 0) & (prev == 1)).sum()), float(act.mean())])  # fmt: skip
    return i, seed, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--n-seeds", type=int, default=2000)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    reg = json.loads(REG.read_text())
    cs = cells(reg["base"], reg["experiments"]["E4"]["feedback"])
    lo = json.loads((TX / "seed_registry.json").read_text())["blocks"]["ext_risk_sens"][0]
    seeds = list(range(lo, lo + a.n_seeds))
    if a.dry:
        _init()
        t = time.time()
        print(ARM_NAMES, _task((0, cs[0], seeds[0]))[2], f"{time.time() - t:.2f}s")
        return
    res = np.full((len(cs), len(seeds), len(ARM_NAMES), len(FIELDS)), np.nan)
    si = {s: j for j, s in enumerate(seeds)}
    tasks = [(i, c, s) for i, c in enumerate(cs) for s in seeds]
    t0 = time.time()
    print(f"{len(cs)} cells x {len(seeds)} seeds x {len(ARM_NAMES)} arms", flush=True)
    with Pool(a.workers, initializer=_init, maxtasksperchild=500) as pool:
        for n, (i, s, rows) in enumerate(pool.imap_unordered(_task, tasks, chunksize=8)):
            res[i, si[s]] = np.array(rows, float)
            if (n + 1) % 2000 == 0:
                print(f"{n + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "runs.npz", X=res, seeds=seeds, arms=ARM_NAMES, fields=FIELDS)
    (OUT / "cells.json").write_text(json.dumps(cs, indent=1))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "workstream": "F3_tmlr_ext", "stage": "risk_sensitivity",
           "config": {"protocol_sha256": sha(PROTO), "regime_cfg_sha256": sha(REG), "cells": len(cs), "arms": ARM_NAMES, "seeds": [seeds[0], seeds[-1]]},
           "wall_clock_s": time.time() - t0}  # fmt: skip
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
