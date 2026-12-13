"""TMLR extension Stage 5: operating-regime experiments E1-E4 (configs/tmlr_extension/regime_experiments.json).

Each scenario fixes (r, d, h, k, B, path, feedback); arms never, wald_cut, full and paced shields at
R = 2k + h, all on the same tape and seed. Seeds: ext_confirmation offset 500000 (after freeze v2).

    .venv/bin/python scripts/paper3/riskbudget/run_regime_confirmation.py --workers 9
Output: outputs/paper3/riskbudget/tmlr_extension/regime/runs.npz + scenarios.json
"""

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

sys.path.insert(0, str(Path(__file__).parent))
from run_fair_comparators import FIELDS, SRC, row

from shiftlab.paper3.contracts import Costs
from shiftlab.paper3.riskbudget.harness import ROOT
from shiftlab.paper3.riskbudget.harness_v2 import make_arm_v2
from shiftlab.paper3.simulation import Regime, generate_tape, make_spec

CFG = ROOT / "configs" / "tmlr_extension" / "regime_experiments.json"
SEEDS = ROOT / "configs" / "tmlr_extension" / "seed_registry.json"
OUT = ROOT / "outputs" / "paper3" / "riskbudget" / "tmlr_extension" / "regime"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
ARMS = ("never", "wald_cut", "full", "paced")


def scenario_list(cfg: dict) -> list[dict]:
    b, ex, out = cfg["base"], cfg["experiments"], []

    def add(exp, x, h, path, B=None, k=None, fb="fixed"):
        k = float(k if k is not None else b["k"])
        d = max(1, round(x * h / b["r"]))
        dl = {"kind": "fixed", "d": d}
        if fb != "fixed":
            dl = {**ex["E4"]["feedback"][fb], "d": d}
        out.append({"id": f"{exp}_x{x}_h{h}_{path}_B{B or b['B']}_k{k:g}_{fb}", "exp": exp, "x": x, "h": h, "path": path,
                    "B": int(B or b["B"]), "k": k, "d": d, "feedback": fb, "delay": dl})  # fmt: skip

    for x in ex["E1"]["x"]:
        for h in ex["E1"]["h"]:
            for p in ex["E1"]["paths"]:
                add("E1", x, h, p)
    for B in ex["E2"]["B"]:
        for x in ex["E2"]["x"]:
            for h in ex["E2"]["h"]:
                for p in ex["E2"]["paths"]:
                    add("E2", x, h, p, B=B)
    for k in ex["E3"]["k"]:
        for x in ex["E3"]["x"]:
            for h in ex["E3"]["h"]:
                for p in ex["E3"]["paths"]:
                    add("E3", x, h, p, k=k)
    for fb in ex["E4"]["feedback"]:
        for x in ex["E4"]["x"]:
            for h in ex["E4"]["h"]:
                for p in ex["E4"]["paths"]:
                    add("E4", x, h, p, fb=fb)
    return out


def regime(sc: dict, base: dict) -> Regime:
    prm = {k: base[k] for k in ("r", "e_both", "rho", "x_scale")}
    prm.update(delay=sc["delay"], path={"type": "steps", "knots": base["paths"][sc["path"]]})
    return Regime(sc["id"], prm, Costs(c_q=base["c_q"], k=sc["k"]), sc["B"])


def arm_specs(sc: dict) -> list[dict]:
    R = 2 * sc["k"] + sc["h"]
    full = copy.deepcopy(SRC["f3_pi1_R20"])
    full.update(R=R)
    paced = copy.deepcopy(SRC["f3v2d_R20"])
    paced.update(R=R)
    paced["shield"]["window"] = int(sc["d"])
    return [copy.deepcopy(SRC["never"]), copy.deepcopy(SRC["wald_cut"]), full, paced]


_CFG: dict = {}


def _init():
    global _CFG
    _CFG = json.loads(CFG.read_text())


def _task(args):
    i, sc, seed = args
    reg = regime(sc, _CFG["base"])
    tape, _ = generate_tape(reg, seed, _CFG["base"]["T"])
    spec = make_spec(reg, _CFG["base"]["T"])
    return i, seed, [row(make_arm_v2(a, _CFG["base"]["T"]), tape, spec, seed) for a in arm_specs(sc)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--n-seeds", type=int, default=100)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    cfg = json.loads(CFG.read_text())
    scs = scenario_list(cfg)
    lo = json.loads(SEEDS.read_text())["blocks"]["ext_confirmation"][0] + 500000
    seeds = list(range(lo, lo + a.n_seeds))
    print(f"{len(scs)} scenarios x {len(seeds)} seeds; config sha256 {hashlib.sha256(CFG.read_bytes()).hexdigest()}")
    if a.dry:
        _init()
        t = time.time()
        print(_task((0, scs[0], seeds[0]))[2], f"{time.time() - t:.2f}s")
        return
    X = np.full((len(scs), len(seeds), len(ARMS), len(FIELDS)), np.nan)
    tasks = [(i, sc, s) for i, sc in enumerate(scs) for s in seeds]
    si = {s: j for j, s in enumerate(seeds)}
    t0 = time.time()
    with Pool(a.workers, initializer=_init, maxtasksperchild=500) as pool:
        for n, (i, s, rows) in enumerate(pool.imap_unordered(_task, tasks, chunksize=8)):
            X[i, si[s]] = np.array(rows, float)
            if (n + 1) % 2000 == 0:
                print(f"{n + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "runs.npz", X=X, seeds=seeds, arms=ARMS, fields=FIELDS)
    (OUT / "scenarios.json").write_text(json.dumps(scs, indent=1))
    rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "workstream": "F3_tmlr_ext", "stage": "regime_confirmation",
           "config": {"file": str(CFG.relative_to(ROOT)), "sha256": hashlib.sha256(CFG.read_bytes()).hexdigest(), "scenarios": len(scs),
                      "seeds": [seeds[0], seeds[-1]]}, "wall_clock_s": time.time() - t0}  # fmt: skip
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
