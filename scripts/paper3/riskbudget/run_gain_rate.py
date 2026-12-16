"""K6: gain-rate study GR1 (configs/tmlr_extension/gain_rate_GR1.json).

10 (r, d, h) triples x 6 gain levels x 3 feedback mechanisms = 180 cells, 100 seeds each from ext_gain_rate; same tape for every arm.
    .venv/bin/python scripts/paper3/riskbudget/run_gain_rate.py --workers 8
Output: outputs/paper3/riskbudget/tmlr_extension/gain_rate/runs.npz, cells.json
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
from run_factorial import ARM_NAMES, K, arm_list  # noqa: E402
from run_fair_comparators import build  # noqa: E402

from shiftlab.paper3.contracts import Costs  # noqa: E402
from shiftlab.paper3.riskbudget.harness import ROOT  # noqa: E402
from shiftlab.paper3.riskbudget.metrics import harm_summary  # noqa: E402
from shiftlab.paper3.simulation import Regime, generate_tape, make_spec, run_policy  # noqa: E402

TX = ROOT / "configs/tmlr_extension"
PROTO, REG = TX / "gain_rate_GR1.json", TX / "regime_experiments.json"
OUT = ROOT / "outputs/paper3/riskbudget/tmlr_extension/gain_rate"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
FIELDS = ("J", "J_never", "sup_harm", "n_queries", "n_promotions", "n_rollbacks", "frac_time_deployed", "eta", "exposed_dis_first_spell")


def cells(p):
    out = []
    for tr, (gl, g), (fb, fv) in itertools.product(p["exposure_configurations"]["triples"], p["gain_rate"]["levels"].items(), p["feedback_mechanisms"].items()):
        r, d, h = tr["r"], tr["d"], tr["h"]
        out.append({"id": f"r{r:g}_d{d}_h{h}_{gl}_{fb}", "r": r, "d": d, "h": h, "x": r * d / h, "x_nominal": tr["x"], "gain_level": gl, "p": g["p"], "mu": g["mu"],
                    "feedback": fb, "delay": {**fv, "d": d}, "B": round(0.4 * r * 2000)})  # fmt: skip
    return out


_C: dict = {}


def _init():
    _C["base"] = json.loads(REG.read_text())["base"]


def _task(args):
    i, c, seed = args
    b = _C["base"]
    T = b["T"]
    reg = Regime(c["id"], {"r": c["r"], **{k: b[k] for k in ("e_both", "rho", "x_scale")}, "delay": c["delay"],
                           "path": {"type": "steps", "knots": [[0, c["p"]]]}}, Costs(c_q=b["c_q"], k=K), c["B"])  # fmt: skip
    tape, _ = generate_tape(reg, seed, T)
    spec = make_spec(reg, T)
    dis = np.asarray(tape.disagree, bool)
    eta = float(((np.arange(1, T + 1) + np.asarray(tape.delay))[dis] <= T).mean()) if dis.any() else 1.0
    rows = []
    for a in arm_list(c["h"]):
        rec = run_policy(build(a, T, c["d"]), tape, spec, seed)
        act = np.asarray(rec.a, int)
        prev = np.r_[0, act[:-1]]
        rb = np.flatnonzero((act == 0) & (prev == 1))
        stop = int(rb[0]) if len(rb) else T
        first_prom = np.flatnonzero((act == 1) & (prev == 0))
        exposed = float((dis[:stop] & (act[:stop] == 1)).sum()) if len(first_prom) else 0.0
        rows.append([rec.J, float(tape.ell[:, 0].sum()), harm_summary(tape, rec, K)["sup_harm"], float(rec.ledger["n_queries"]),
                     float(((act == 1) & (prev == 0)).sum()), float((rb).size), float(act.mean()), eta, exposed])  # fmt: skip
    return i, seed, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--n-seeds", type=int, default=100)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    p = json.loads(PROTO.read_text())
    cs = cells(p)
    lo = json.loads((TX / "seed_registry.json").read_text())["blocks"]["ext_gain_rate"][0]
    seeds = list(range(lo, lo + a.n_seeds))
    if a.dry:
        _init()
        t = time.time()
        print(len(cs), _task((0, cs[-1], seeds[0]))[2][3], f"{time.time() - t:.2f}s")
        return
    res = np.full((len(cs), len(seeds), len(ARM_NAMES), len(FIELDS)), np.nan)
    si = {s: j for j, s in enumerate(seeds)}
    tasks = [(i, c, s) for i, c in enumerate(cs) for s in seeds]
    t0 = time.time()
    print(f"{len(cs)} cells x {len(seeds)} seeds x {len(ARM_NAMES)} arms", flush=True)
    with Pool(a.workers, initializer=_init, maxtasksperchild=500) as pool:
        for n, (i, s, rows) in enumerate(pool.imap_unordered(_task, tasks, chunksize=8)):
            res[i, si[s]] = np.array(rows, float)
            if (n + 1) % 1000 == 0:
                print(f"{n + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "runs.npz", X=res, seeds=seeds, arms=ARM_NAMES, fields=FIELDS)
    (OUT / "cells.json").write_text(json.dumps(cs, indent=1))
    sha = hashlib.sha256(PROTO.read_bytes()).hexdigest()
    rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "workstream": "F3_tmlr_ext", "stage": "gain_rate_GR1",
           "config": {"protocol_sha256": sha, "cells": len(cs), "arms": ARM_NAMES, "seeds": [seeds[0], seeds[-1]]}, "wall_clock_s": time.time() - t0}  # fmt: skip
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
