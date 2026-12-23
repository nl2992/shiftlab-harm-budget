"""FX2: fresh-seed replication of the paced-versus-reserve comparison (configs/tmlr_extension/factorial_FX2_replication.json).

Same 324 cells, simulator and arm specifications as run_factorial.py (FX1); arms never, wald_cut, paced, detpaced; new seed block.
    PYTHONPATH=src python scripts/harmbudget/riskbudget/run_factorial_rep.py --workers 9
Output: outputs/harmbudget/riskbudget/tmlr_extension/factorial_rep/runs.npz, cells.json
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_factorial as rf  # noqa: E402

from shiftlab.harmbudget.contracts import Costs  # noqa: E402
from shiftlab.harmbudget.riskbudget.metrics import harm_summary  # noqa: E402
from shiftlab.harmbudget.simulation import Regime, generate_tape, make_spec, run_policy  # noqa: E402

TX = rf.TX
PROTO = TX / "factorial_FX2_replication.json"
OUT = rf.ROOT / "outputs/harmbudget/riskbudget/tmlr_extension/factorial_rep"
ARM_NAMES = ["never", "wald_cut", "paced", "detpaced"]
KEEP = [0, 1, 3, 4]  # indices into rf.arm_list: never, wald_cut, (full dropped), paced, detpaced
FIELDS = rf.FIELDS
K = rf.K


def _task(args):
    i, c, seed = args
    b = rf._C["base"]
    T = b["T"]
    reg = Regime(c["id"], {"r": c["r"], **{k: b[k] for k in ("e_both", "rho", "x_scale")}, "delay": c["delay"],
                           "path": {"type": "steps", "knots": b["paths"][c["knots"]]}}, Costs(c_q=b["c_q"], k=K), c["B"])  # fmt: skip
    tape, _ = generate_tape(reg, seed, T)
    spec = make_spec(reg, T)
    dis = np.asarray(tape.disagree, bool)
    eta = float(((np.arange(1, T + 1) + np.asarray(tape.delay))[dis] <= T).mean()) if dis.any() else 1.0
    arms = rf.arm_list(c["h"])
    rows = []
    for j in KEEP:
        rec = run_policy(rf.build(arms[j], T, c["d"]), tape, spec, seed)
        act = np.asarray(rec.a, int)
        prev = np.r_[0, act[:-1]]
        rows.append([rec.J, float(tape.ell[:, 0].sum()), harm_summary(tape, rec, K)["sup_harm"], float(rec.ledger["n_queries"]),
                     float(((act == 1) & (prev == 0)).sum()), float(((act == 0) & (prev == 1)).sum()), float(act.mean()), eta])  # fmt: skip
    return i, seed, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--n-seeds", type=int, default=100)
    ap.add_argument("--block", default="ext_factorial_rep")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--max-cells", type=int, default=0, help="smoke test only")
    a = ap.parse_args()
    p = json.loads((TX / "factorial_FX1.json").read_text())
    cs = rf.cells(p)
    if a.max_cells:
        cs = cs[:: max(1, len(cs) // a.max_cells)][: a.max_cells]
    lo = json.loads((TX / "seed_registry.json").read_text())["blocks"][a.block][0]
    seeds = list(range(lo, lo + a.n_seeds))
    res = np.full((len(cs), len(seeds), len(ARM_NAMES), len(FIELDS)), np.nan)
    si = {s: j for j, s in enumerate(seeds)}
    tasks = [(i, c, s) for i, c in enumerate(cs) for s in seeds]
    t0 = time.time()
    print(f"{len(cs)} cells x {len(seeds)} seeds x {len(ARM_NAMES)} arms (block {a.block})", flush=True)
    with Pool(a.workers, initializer=rf._init, maxtasksperchild=500) as pool:
        for n, (i, s, rows) in enumerate(pool.imap_unordered(_task, tasks, chunksize=8)):
            res[i, si[s]] = np.array(rows, float)
            if (n + 1) % 2000 == 0:
                print(f"{n + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "runs.npz", X=res, seeds=seeds, arms=ARM_NAMES, fields=FIELDS)
    (out / "cells.json").write_text(json.dumps(cs, indent=1))
    if not a.max_cells:
        sha = lambda q: hashlib.sha256(q.read_bytes()).hexdigest()  # noqa: E731
        rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "workstream": "F3_tmlr_ext", "stage": "factorial_FX2_replication",
               "config": {"protocol_sha256": sha(PROTO), "cells": len(cs), "arms": ARM_NAMES, "seeds": [seeds[0], seeds[-1]]},
               "wall_clock_s": time.time() - t0}  # fmt: skip
        with open(rf.LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
