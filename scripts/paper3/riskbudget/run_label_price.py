"""E1: label-price x budget sensitivity (configs/tmlr_extension/label_price_LP1.json).

54 held-out cells x 50 seeds x B in {60,120,200} x 5 arms, run at c_q = 0.05; other prices are exact re-pricings
(J + (c - .05) n_queries), verified on one cell by running the simulator at c_q = 0.01 and 0.50.
    .venv/bin/python scripts/paper3/riskbudget/run_label_price.py --workers 9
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
from shiftlab.paper3.riskbudget.heldout_families import heldout_tape, realised_eta  # noqa: E402
from shiftlab.paper3.riskbudget.metrics import harm_summary  # noqa: E402
from shiftlab.paper3.simulation import run_policy  # noqa: E402

TX = ROOT / "configs/tmlr_extension"
PROTO = TX / "label_price_LP1.json"
EXPECTED_SHA = "a9641275a73d8a53892b6d4b7ec5182509c2448d534d41c6dc9e87889d402ba9"
OUT = ROOT / "outputs/paper3/riskbudget/tmlr_extension/label_price"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
T = 2000


def cells(p):
    g = p["grid"]
    return [{"id": f"{fam}_r{r:g}_d{d}_h{h}_eta{e:g}", "family": fam, "r": r, "d": d, "h": h, "x": r * d / h, "eta_nominal": e}
            for fam, r, d, h, e in itertools.product(g["families"], g["r"], g["d"], g["h"], g["eta_nominal"])]  # fmt: skip


def run_cell(c, seed, B, c_q=0.05):
    tape = heldout_tape(c["family"], c["id"], c["r"], c["d"], c["eta_nominal"], seed, T)
    spec = ProblemSpec(T=T, B=B, costs=Costs(c_q=c_q, k=K), delay_known=None, delay_kind="dropout" if c["family"] != "F3_heavy_tailed" else "informative")
    eta = realised_eta(tape)
    rows = []
    for a in arm_list(c["h"]):
        rec = run_policy(build(a, T, c["d"]), tape, spec, seed)
        act = np.asarray(rec.a, int)
        prev = np.r_[0, act[:-1]]
        rows.append([rec.J, float(tape.ell[:, 0].sum()), harm_summary(tape, rec, K)["sup_harm"], float(rec.ledger["n_queries"]),
                     float(((act == 1) & (prev == 0)).sum()), float(((act == 0) & (prev == 1)).sum()), float(act.mean()), eta])  # fmt: skip
    return rows


def _task(args):
    i, c, seed, PB = args
    return i, seed, [run_cell(c, seed, B) for B in PB]


def verify(c, seed):
    """Re-pricing identity: queries identical and J(c) = J(.05) + (c - .05) n_queries at c = .01, .50."""
    base = np.array(run_cell(c, seed, 120, 0.05))
    for cq in (0.01, 0.50):
        alt = np.array(run_cell(c, seed, 120, cq))
        assert np.allclose(alt[:, 3], base[:, 3]), "query counts depend on c_q"
        assert np.allclose(alt[:, 0], base[:, 0] + (cq - 0.05) * base[:, 3], atol=1e-9), "J is not affine in c_q"
        assert np.allclose(alt[:, 2], base[:, 2]), "harm depends on c_q"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    got = hashlib.sha256(PROTO.read_bytes()).hexdigest()
    if got != EXPECTED_SHA:
        sys.exit(f"protocol sha256 {got} != frozen {EXPECTED_SHA}")
    p = json.loads(PROTO.read_text())
    PB = p["grid"]["B"]
    cs = cells(p)
    lo = json.loads((TX / "seed_registry.json").read_text())["blocks"]["ext_label_price"][0]
    seeds = list(range(lo, lo + (2 if a.smoke else p["grid"]["seeds_per_cell"])))
    if a.smoke:
        cs = cs[::9]
    verify(cs[0], seeds[0])
    verify(cs[len(cs) // 2], seeds[1])
    print("re-pricing identity verified", flush=True)
    res = np.full((len(cs), len(seeds), len(PB), len(ARM_NAMES), len(FIELDS)), np.nan)
    si = {s: j for j, s in enumerate(seeds)}
    tasks = [(i, c, s, PB) for i, c in enumerate(cs) for s in seeds]
    t0 = time.time()
    with Pool(a.workers, maxtasksperchild=200) as pool:
        for n, (i, s, rows) in enumerate(pool.imap_unordered(_task, tasks, chunksize=4)):
            res[i, si[s]] = np.array(rows, float)
            if (n + 1) % 300 == 0:
                print(f"{n + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    out = OUT.with_name(OUT.name + "_smoke") if a.smoke else OUT
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "runs.npz", X=res, seeds=seeds, arms=ARM_NAMES, fields=FIELDS, B=PB)
    (out / "cells.json").write_text(json.dumps(cs, indent=1))
    if not a.smoke:
        rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "workstream": "F3_tmlr_ext", "stage": "label_price_LP1",
               "config": {"protocol_sha256": got, "cells": len(cs), "arms": ARM_NAMES, "B": PB, "seeds": [seeds[0], seeds[-1]]}, "wall_clock_s": time.time() - t0}  # fmt: skip
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
