"""Factorial exposure study FX1 (configs/tmlr_extension/factorial_FX1.json).

r x d x h x feedback x path = 3 x 4 x 3 x 3 x 3 = 324 cells, 100 seeds each from ext_factorial; same tape for every arm.
    .venv/bin/python scripts/paper3/riskbudget/run_factorial.py --workers 9
Output: outputs/paper3/riskbudget/tmlr_extension/factorial/runs.npz, cells.json
"""
from __future__ import annotations

import argparse
import copy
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
from run_fair_comparators import arms, build  # noqa: E402

from shiftlab.paper3.contracts import Costs  # noqa: E402
from shiftlab.paper3.riskbudget.harness import ROOT  # noqa: E402
from shiftlab.paper3.riskbudget.metrics import harm_summary  # noqa: E402
from shiftlab.paper3.simulation import Regime, generate_tape, make_spec, run_policy  # noqa: E402

TX = ROOT / "configs/tmlr_extension"
PROTO, REG = TX / "factorial_FX1.json", TX / "regime_experiments.json"
OUT = ROOT / "outputs/paper3/riskbudget/tmlr_extension/factorial"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
FIELDS = ("J", "J_never", "sup_harm", "n_queries", "n_promotions", "n_rollbacks", "frac_time_deployed", "eta")
ARM_NAMES = ["never", "wald_cut", "full", "paced", "detpaced"]
K = 5.0


def cells(p):
    f = p["factors"]
    out = []
    for r, d, h, fb, pth in itertools.product(f["r"], f["d"], f["h"], f["feedback"], f["path"]):
        out.append({"id": f"r{r:g}_d{d}_h{h}_{fb}_{pth}", "r": r, "d": d, "h": h, "x": r * d / h, "feedback": fb,
                    "delay": {**f["feedback"][fb], "d": d}, "path": pth, "knots": f["path"][pth], "B": round(0.4 * r * 2000)})  # fmt: skip
    return out


def arm_list(h):
    src = {a["name"]: a for a in arms()}
    hs = 14 if h == 14 else 50
    out = [copy.deepcopy(src["never"]), copy.deepcopy(src["wald_cut"]), copy.deepcopy(src[f"full_wald_h{hs}"]),
           copy.deepcopy(src[f"paced_wald_h{hs}"]), copy.deepcopy(src[f"detpaced_wald_h{hs}"])]  # fmt: skip
    for a in out[2:]:
        a["R"] = 2 * K + h
    out[3]["shield"]["delta"] = 0.05
    return out


_C: dict = {}


def _init():
    _C["base"] = json.loads(REG.read_text())["base"]


def _task(args):
    i, c, seed = args
    b = _C["base"]
    T = b["T"]
    reg = Regime(c["id"], {"r": c["r"], **{k: b[k] for k in ("e_both", "rho", "x_scale")}, "delay": c["delay"],
                           "path": {"type": "steps", "knots": b["paths"][c["knots"]]}}, Costs(c_q=b["c_q"], k=K), c["B"])  # fmt: skip
    tape, _ = generate_tape(reg, seed, T)
    spec = make_spec(reg, T)
    dis = np.asarray(tape.disagree, bool)
    eta = float(((np.arange(1, T + 1) + np.asarray(tape.delay))[dis] <= T).mean()) if dis.any() else 1.0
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
    ap.add_argument("--n-seeds", type=int, default=100)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    p = json.loads(PROTO.read_text())
    cs = cells(p)
    lo = json.loads((TX / "seed_registry.json").read_text())["blocks"]["ext_factorial"][0]
    seeds = list(range(lo, lo + a.n_seeds))
    if a.dry:
        _init()
        t = time.time()
        print(len(cs), _task((0, cs[-1], seeds[0]))[2], f"{time.time() - t:.2f}s")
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
    sha = lambda q: hashlib.sha256(q.read_bytes()).hexdigest()  # noqa: E731
    rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "workstream": "F3_tmlr_ext", "stage": "factorial_FX1",
           "config": {"protocol_sha256": sha(PROTO), "selector_v2_sha256": sha(TX / "selector_v2.json"), "cells": len(cs), "arms": ARM_NAMES,
                      "seeds": [seeds[0], seeds[-1]]}, "wall_clock_s": time.time() - t0}  # fmt: skip
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
