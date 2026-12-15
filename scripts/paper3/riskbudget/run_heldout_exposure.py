"""B1: held-out exposure-map validation (configs/tmlr_extension/heldout_exposure_HV1.json).

3 families x (r x d x h x eta) = 243 cells x 50 seeds; arms never, wald_cut, full, paced, detpaced; same tape for every arm.
    .venv/bin/python scripts/paper3/riskbudget/run_heldout_exposure.py --workers 9
Output: outputs/paper3/riskbudget/tmlr_extension/heldout/runs.npz, cells.json
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import itertools
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_factorial import ARM_NAMES, FIELDS, K, arm_list  # noqa: E402
from run_fair_comparators import build  # noqa: E402

from shiftlab.paper3.contracts import Costs, ProblemSpec  # noqa: E402
from shiftlab.paper3.riskbudget.harness import ROOT  # noqa: E402
from shiftlab.paper3.riskbudget.heldout_families import FAMILIES, heldout_tape, realised_eta  # noqa: E402
from shiftlab.paper3.riskbudget.metrics import harm_summary  # noqa: E402
from shiftlab.paper3.simulation import run_policy  # noqa: E402

TX = ROOT / "configs/tmlr_extension"
PROTO = TX / "heldout_exposure_HV1.json"
EXPECTED_SHA = "dce2f5dae23c0aad33ff5720a29514396ba26fd0fd021469e385a4ff28346b56"
OUT = ROOT / "outputs/paper3/riskbudget/tmlr_extension/heldout"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
T = 2000


def cells(p):
    g = p["grid"]
    out = []
    for fam, r, d, h, eta in itertools.product(FAMILIES, g["r"], g["d"], g["h"], g["eta_nominal"]):
        out.append({"id": f"{fam}_r{r:g}_d{d}_h{h}_eta{eta:g}", "family": fam, "r": r, "d": d, "h": h, "x": r * d / h, "eta_nominal": eta, "B": round(0.4 * r * T)})
    return out


def _task(args):
    i, c, seed = args
    tape = heldout_tape(c["family"], c["id"], c["r"], c["d"], c["eta_nominal"], seed, T)
    spec = ProblemSpec(T=T, B=c["B"], costs=Costs(c_q=0.05, k=K), delay_known=None, delay_kind="dropout" if c["family"] != "F3_heavy_tailed" else "informative")
    eta = realised_eta(tape)
    rows = []
    for a in arm_list(c["h"]):
        rec = run_policy(build(a, T, c["d"]), tape, spec, seed)
        act = np.asarray(rec.a, int)
        prev = np.r_[0, act[:-1]]
        rows.append([rec.J, float(tape.ell[:, 0].sum()), harm_summary(tape, rec, K)["sup_harm"], float(rec.ledger["n_queries"]),
                     float(((act == 1) & (prev == 0)).sum()), float(((act == 0) & (prev == 1)).sum()), float(act.mean()), eta])  # fmt: skip
    return i, seed, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--n-seeds", type=int, default=50)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    got = hashlib.sha256(PROTO.read_bytes()).hexdigest()
    if got != EXPECTED_SHA:
        sys.exit(f"protocol sha256 {got} != frozen {EXPECTED_SHA}")
    p = json.loads(PROTO.read_text())
    cs = cells(p)
    lo = json.loads((TX / "seed_registry.json").read_text())["blocks"]["ext_heldout_exposure"][0]
    seeds = list(range(lo, lo + (2 if a.smoke else a.n_seeds)))
    if a.smoke:
        cs = cs[::27]
    res = np.full((len(cs), len(seeds), len(ARM_NAMES), len(FIELDS)), np.nan)
    si = {s: j for j, s in enumerate(seeds)}
    tasks = [(i, c, s) for i, c in enumerate(cs) for s in seeds]
    t0 = time.time()
    print(f"{len(cs)} cells x {len(seeds)} seeds x {len(ARM_NAMES)} arms", flush=True)
    with Pool(a.workers, maxtasksperchild=500) as pool:
        for n, (i, s, rows) in enumerate(pool.imap_unordered(_task, tasks, chunksize=8)):
            res[i, si[s]] = np.array(rows, float)
            if (n + 1) % 1000 == 0:
                print(f"{n + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    out = OUT.with_name(OUT.name + "_smoke") if a.smoke else OUT
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "runs.npz", X=res, seeds=seeds, arms=ARM_NAMES, fields=FIELDS)
    (out / "cells.json").write_text(json.dumps(cs, indent=1))
    if not a.smoke:
        rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "workstream": "F3_tmlr_ext", "stage": "heldout_exposure_HV1",
               "config": {"protocol_sha256": got, "cells": len(cs), "arms": ARM_NAMES, "seeds": [seeds[0], seeds[-1]]}, "wall_clock_s": time.time() - t0}  # fmt: skip
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
