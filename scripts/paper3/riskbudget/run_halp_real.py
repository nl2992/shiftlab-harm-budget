"""TMLR extension Stage 2: real-stream check of HALP arms on the screen100 development streams.

Arms are built with the real-stream conventions (R = 2k + h, k = 5, B = 200, window = declared delay).
Seeds: ext_dev_screen block, offset 5000 (5 seeds per episode). Clean condition unless --conditions.

    .venv/bin/python scripts/paper3/riskbudget/run_halp_real.py --arms <arms.json> --tag r2 --workers 9
"""

import argparse
import copy
import datetime
import json
import subprocess
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from shiftlab.paper3.riskbudget.adaptive_pacing import HALP_DIAG, make_halp_arm
from shiftlab.paper3.riskbudget.harness import ROOT
from shiftlab.paper3.riskbudget.harness_v2 import make_arm_v2
from shiftlab.paper3.riskbudget.metrics import harm_summary
from shiftlab.paper3.riskbudget.real_streams import (
    T,
    corruption_rng,
    make_real_spec,
    make_real_tape,
)
from shiftlab.paper3.simulation import run_policy

DATA = ROOT / "data" / "screen100_losses"
OUT = ROOT / "outputs" / "paper3" / "riskbudget" / "tmlr_extension" / "development"
SEEDS = ROOT / "configs" / "tmlr_extension" / "seed_registry.json"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
FIELDS = ("J", "J_never", "n_queries", "sup_harm", "frac_time_deployed", *HALP_DIAG)
_ARMS: list = []
_SEEDS: list = []
_CACHE: dict = {}


def _init(arms, seeds):
    global _ARMS, _SEEDS
    _ARMS, _SEEDS = arms, seeds


def _build(arm, delay):
    a = copy.deepcopy(arm)
    if a["type"] in ("f3v2", "halp"):
        a["shield"]["window"] = int(delay)
    return make_halp_arm(a, T) if a["type"] == "halp" else make_arm_v2(a, T)


def _task(args):
    cond, stream, ep, delay = args
    if stream not in _CACHE:
        _CACHE.clear()
        d = np.load(DATA / f"{stream}.npz")
        _CACHE[stream] = (d["l0"], d["l1"])
    l0, l1 = _CACHE[stream]
    tape = make_real_tape(l0[ep], l1[ep], delay, cond, corruption_rng(stream, ep, cond))
    spec = make_real_spec(delay, cond)
    out = []
    for arm in _ARMS:
        rows = []
        for s in _SEEDS:
            pol = _build(arm, delay)
            rec = run_policy(pol, tape, spec, s)
            r = {"J": rec.J, "J_never": float(tape.ell[:, 0].sum()), "n_queries": float(rec.ledger["n_queries"]),
                 "frac_time_deployed": float(np.mean(rec.a)), **harm_summary(tape, rec, spec.costs.k)}  # fmt: skip
            for f in HALP_DIAG:
                r[f] = float(getattr(pol, f)) if hasattr(pol, f) else None
            rows.append([r[f] for f in FIELDS])
        out.append(rows)
    return cond, stream, ep, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--conditions", default="clean")
    a = ap.parse_args()
    arms = json.loads(Path(a.arms).read_text())
    arms = [x for x in arms if x["type"] in ("f3v2", "halp", "f3", "policy")]
    lo = json.loads(SEEDS.read_text())["blocks"]["ext_dev_screen"][0]
    seeds = list(range(lo + 5000, lo + 5005))
    stats = [s for s in json.loads((DATA / "stats.json").read_text()) if s["status"] == "built"]
    conds = a.conditions.split(",")
    tasks = [(c, s["name"], e, s["delay"]) for c in conds for s in stats for e in range(s["K"])]
    t0 = time.time()
    res: dict = {}
    with Pool(a.workers, initializer=_init, initargs=(arms, seeds), maxtasksperchild=100) as pool:
        for i, (c, s, e, rows) in enumerate(pool.imap_unordered(_task, tasks, chunksize=1)):
            res.setdefault((c, s), {})[e] = rows
            if (i + 1) % 200 == 0:
                print(f"{i + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    out = OUT / f"halp_real_{a.tag}"
    out.mkdir(parents=True, exist_ok=True)
    names = [x["name"] for x in arms]
    for (c, s), eps in res.items():
        arr = np.array([eps[e] for e in sorted(eps)], float)  # (episode, arm, seed, field)
        body = {"stream": s, "condition": c, "arms": names, "seeds": seeds,
                "fields": {f: arr[..., i].transpose(1, 0, 2).tolist() for i, f in enumerate(FIELDS)}}  # fmt: skip
        (out / c).mkdir(exist_ok=True)
        (out / c / f"{s}.json").write_text(json.dumps(body))
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "git_sha": sha, "git_dirty": True,
           "workstream": "F3_tmlr_ext", "stage": f"halp_real_{a.tag}",
           "config": {"arms": names, "seeds": [seeds[0], seeds[-1]], "conditions": conds, "streams": len(stats)},
           "results": {"out": str(out.relative_to(ROOT))}, "wall_clock_s": time.time() - t0, "note": "TMLR extension Stage 2"}  # fmt: skip
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, default=float) + "\n")
    print(f"done {len(tasks)} tasks in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
