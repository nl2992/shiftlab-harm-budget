"""Stage 4: independent confirmation on the new streams (confirmation_protocol.json v2 + amendment A1).

Frozen arms only (frozen_method.json v2): never, wald_cut, and at h in {14, 50} the full shield, paced
shield, worst-case reserve (detpaced), naive stop-loss and the two recalibrated comparators. The selector
is scored in the analysis from the full / paced runs. 50 paired policy seeds per episode from the sealed
ext_confirmation block, offset 0, identical across arms; three feedback conditions.

    .venv/bin/python scripts/paper3/riskbudget/run_independent_validation.py --workers 9
Output: outputs/paper3/riskbudget/tmlr_extension/confirmation/<condition>__<stream-pair>.json
"""

import argparse
import datetime
import hashlib
import json
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from run_fair_comparators import FIELDS, arms, build, row  # noqa: E402

from shiftlab.paper3.riskbudget.harness import ROOT  # noqa: E402
from shiftlab.paper3.riskbudget.real_streams import corruption_rng, make_real_spec, make_real_tape  # noqa: E402

import os  # noqa: E402

DATA = Path(os.environ.get("CONF_DATA", ROOT / "data/confirmation_losses"))
CFG = ROOT / "configs/tmlr_extension"
OUT = Path(os.environ.get("CONF_RUN_OUT", ROOT / "outputs/paper3/riskbudget/tmlr_extension/confirmation"))
PAIRS = os.environ.get("CONF_PAIRS")  # e.g. "B": run only these model pairs (sensitivity runs)
STAGE = os.environ.get("CONF_STAGE", "independent_confirmation")
CONDS = tuple(os.environ.get("CONF_CONDITIONS", "clean,dropout_adverse,delay_adverse").split(","))
NATURAL = Path(os.environ.get("CONF_NATURAL_DIR", ROOT / "data/natural_delay"))  # natural_delay_ND1.json
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
FROZEN_ARMS = {"never", "wald_cut"} | {f"{a}_h{h}" for h in (14, 50) for a in ("full_wald", "paced_wald", "detpaced_wald", "stoploss", "stoploss_cal", "cusumrb_cal")}
EXPECTED_SHA = {"frozen_method.json": "be774cc3c9326f15ecdd7c3ea5ffd3af0dcdcbf01b2868ebe7363b00b4fb9edf",
                "confirmation_protocol.json": "78b5c52b24cad954c90b96e20aedba0117f6a4db3a534204dec8dce0d106bd94",
                "calibrated_comparators_ext.json": "f02525403b40cef875287deef8a219655f1eb693aae730cb229a84ede62e759c",
                "confirmation_amendment_A1.json": "a593a882777efbb637dd1b22838c5846b6d0f1061c4a9ec208127bf1f7cbe0ce"}  # fmt: skip

_A: list = []
_S: list = []


def _init(a, s):
    global _A, _S
    _A, _S = a, s


def _task(args):
    cond, name, ep, delay = args
    z = np.load(DATA / f"{name}.npz")
    dn = np.load(NATURAL / f"{name}.npz")["dnat"][ep] if cond == "natural" else None
    tape = make_real_tape(z["l0"][ep], z["l1"][ep], delay, cond, corruption_rng(name, ep, cond), delays=dn)
    spec = make_real_spec(delay, cond)
    return (cond, name, ep), [[row(build(a, 2000, delay), tape, spec, s) for s in _S] for a in _A]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=9)
    a = ap.parse_args()
    for f, h in EXPECTED_SHA.items():  # the frozen files must be exactly the logged ones
        got = hashlib.sha256((CFG / f).read_bytes()).hexdigest()
        if got != h:
            sys.exit(f"{f} sha256 {got} != logged {h}")
    arm_list = [x for x in arms() if x["name"] in FROZEN_ARMS]
    assert {x["name"] for x in arm_list} == FROZEN_ARMS, sorted(FROZEN_ARMS - {x["name"] for x in arm_list})
    lo = json.loads((CFG / "seed_registry.json").read_text())["blocks"][os.environ.get("CONF_SEED_BLOCK", "ext_confirmation")][0]
    off = int(os.environ.get("CONF_SEED_OFFSET", "0"))  # wave 2 (amendment A2): 50
    seeds = list(range(lo + off, lo + off + 50))
    stats = [s for s in json.loads((DATA / "stats.json").read_text()) if s["status"] == "built" and (PAIRS is None or s["pair"] in PAIRS)]
    if "natural" in CONDS:
        stats = [s for s in stats if (NATURAL / f"{s['name']}.npz").exists()]
    tasks = [(c, s["name"], e, s["delay"]) for c in CONDS for s in stats for e in range(s["K"])]
    OUT.mkdir(parents=True, exist_ok=True)
    names = [x["name"] for x in arm_list]
    (OUT / "_arms.json").write_text(json.dumps(arm_list, indent=1, default=float))
    t0, res = time.time(), {}
    print(f"{len(tasks)} tasks, {len(names)} arms, {len(seeds)} seeds", flush=True)
    with Pool(a.workers, initializer=_init, initargs=(arm_list, seeds), maxtasksperchild=50) as pool:
        for i, (key, rows) in enumerate(pool.imap_unordered(_task, tasks, chunksize=1)):
            res[key] = rows
            if (i + 1) % 100 == 0:
                print(f"{i + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    groups: dict = {}
    for (c, n, e), rows in res.items():
        groups.setdefault((c, n), {})[e] = rows
    for (c, n), d in groups.items():
        arr = np.array([d[k] for k in sorted(d)], float)  # (episode, arm, seed, field)
        body = {"key": [c, n], "arms": names, "index": sorted(d), "fields": {f: arr[..., i].transpose(1, 0, 2).tolist() for i, f in enumerate(FIELDS)}}
        (OUT / f"{c}__{n}.json").write_text(json.dumps(body))
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "git_sha": sha, "workstream": "F3_tmlr_ext", "stage": STAGE,
           "config": {"frozen_sha256": EXPECTED_SHA, "arms": names, "seeds": [seeds[0], seeds[-1]], "tasks": len(tasks),
                      "data_stats_sha256": hashlib.sha256((DATA / "stats.json").read_bytes()).hexdigest()},
           "wall_clock_s": time.time() - t0}  # fmt: skip
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
