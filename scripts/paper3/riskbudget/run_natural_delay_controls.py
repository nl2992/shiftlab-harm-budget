"""ND2 (C1): natural-delay controls. Replays the frozen arms on the ND1 pairs under three delay conditions:
natural (original release times), natural_perm (delays permuted within each episode) and natural_iid
(delays drawn i.i.d. from the pair's pooled empirical distribution). Everything else is held fixed.

    CONF_DATA=data/confirmation_losses_w2 .venv/bin/python scripts/paper3/riskbudget/run_natural_delay_controls.py --workers 9
Output: outputs/paper3/riskbudget/tmlr_extension/natural_delay_controls/<condition>__<pair>.json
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
from shiftlab.paper3.riskbudget.real_streams import make_real_spec, make_real_tape  # noqa: E402

DATA = ROOT / "data/confirmation_losses_w2"
NATURAL = ROOT / "data/natural_delay"
CFG = ROOT / "configs/tmlr_extension"
OUT = ROOT / "outputs/paper3/riskbudget/tmlr_extension/natural_delay_controls"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
CONDS = ("natural", "natural_perm", "natural_iid")
PAIRS = ("hotel_bookings__A", "hotel_bookings__B", "nyc_311_2024_03__A", "nyc_311_2024_03__B")
FROZEN_ARMS = {"never", "wald_cut"} | {f"{a}_h{h}" for h in (14, 50) for a in ("full_wald", "paced_wald", "detpaced_wald", "stoploss", "stoploss_cal", "cusumrb_cal")}
EXPECTED_SHA = {"frozen_method.json": "be774cc3c9326f15ecdd7c3ea5ffd3af0dcdcbf01b2868ebe7363b00b4fb9edf",
                "confirmation_protocol.json": "78b5c52b24cad954c90b96e20aedba0117f6a4db3a534204dec8dce0d106bd94",
                "calibrated_comparators_ext.json": "f02525403b40cef875287deef8a219655f1eb693aae730cb229a84ede62e759c",
                "confirmation_amendment_A1.json": "a593a882777efbb637dd1b22838c5846b6d0f1061c4a9ec208127bf1f7cbe0ce",
                "natural_delay_ND2.json": "90c6e5c6cc95f407498af6ec0cb44ddeafb49c32d87d407bfab8ea6ee5afe87e"}  # fmt: skip
_A: list = []
_S: list = []


def _init(a, s):
    global _A, _S
    _A, _S = a, s


def control_rng(name: str, ep: int, cond: str) -> np.random.Generator:
    h = hashlib.sha256(f"{name}|{ep}|{cond}".encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "big"))


def delays_for(cond: str, name: str, ep: int, dnat_all: np.ndarray) -> np.ndarray:
    d = dnat_all[ep]
    if cond == "natural":
        return d
    rng = control_rng(name, ep, cond)
    if cond == "natural_perm":
        return rng.permutation(d)
    return rng.choice(dnat_all.ravel(), size=d.shape, replace=True)  # natural_iid


def _task(args):
    cond, name, ep, delay = args
    z = np.load(DATA / f"{name}.npz")
    dall = np.load(NATURAL / f"{name}.npz")["dnat"]
    dn = delays_for(cond, name, ep, dall)
    tape = make_real_tape(z["l0"][ep], z["l1"][ep], delay, "natural", np.random.default_rng(0), delays=dn)
    spec = make_real_spec(delay, "natural")
    return (cond, name, ep), [[row(build(a, 2000, delay), tape, spec, s) for s in _S] for a in _A]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--smoke", action="store_true", help="2 episodes, 2 seeds: wiring check only")
    a = ap.parse_args()
    for f, h in EXPECTED_SHA.items():
        got = hashlib.sha256((CFG / f).read_bytes()).hexdigest()
        if got != h:
            sys.exit(f"{f} sha256 {got} != logged {h}")
    arm_list = [x for x in arms() if x["name"] in FROZEN_ARMS]
    assert {x["name"] for x in arm_list} == FROZEN_ARMS
    lo = json.loads((CFG / "seed_registry.json").read_text())["blocks"]["ext_natural_delay"][0]
    seeds = list(range(lo, lo + 50))
    stats = {s["name"]: s for s in json.loads((DATA / "stats.json").read_text())}
    if a.smoke:
        seeds = seeds[:2]
    tasks = [(c, n, e, stats[n]["delay"]) for c in CONDS for n in PAIRS for e in range(2 if a.smoke else stats[n]["K"])]
    out = OUT.with_name(OUT.name + "_smoke") if a.smoke else OUT
    out.mkdir(parents=True, exist_ok=True)
    names = [x["name"] for x in arm_list]
    (out / "_arms.json").write_text(json.dumps(arm_list, indent=1, default=float))
    t0, res = time.time(), {}
    print(f"{len(tasks)} tasks, {len(names)} arms, {len(seeds)} seeds", flush=True)
    with Pool(a.workers, initializer=_init, initargs=(arm_list, seeds), maxtasksperchild=50) as pool:
        for i, (key, rows) in enumerate(pool.imap_unordered(_task, tasks, chunksize=1)):
            res[key] = rows
            if (i + 1) % 40 == 0:
                print(f"{i + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    groups: dict = {}
    for (c, n, e), rows in res.items():
        groups.setdefault((c, n), {})[e] = rows
    for (c, n), d in groups.items():
        arr = np.array([d[k] for k in sorted(d)], float)
        body = {"key": [c, n], "arms": names, "index": sorted(d), "fields": {f: arr[..., i].transpose(1, 0, 2).tolist() for i, f in enumerate(FIELDS)}}
        (out / f"{c}__{n}.json").write_text(json.dumps(body))
    if not a.smoke:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "git_sha": sha, "workstream": "F3_tmlr_ext", "stage": "natural_delay_controls_ND2",
               "config": {"frozen_sha256": EXPECTED_SHA, "arms": names, "seeds": [seeds[0], seeds[-1]], "tasks": len(tasks), "conditions": list(CONDS)},
               "wall_clock_s": time.time() - t0}  # fmt: skip
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
