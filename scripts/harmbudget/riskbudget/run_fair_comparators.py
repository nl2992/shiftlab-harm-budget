"""TMLR extension Stage 3: matched-information comparator suite.

Every arm sees the same tape, R = 2k + h (k = 5), B = 200, declared delay and policy seeds.
Groups: formally safe (shield around wald_cut / gate_wald / cusum inner rules, full and paced,
plus the deterministic-reserve paced shield), calibrated (stop-loss margin and CUSUM rollback with
the margin / threshold frozen in configs/harmbudget/f3_calibrated_comparators_v1.json, transferred at
equal headroom: only h = 14 has a calibrated setting), budget-told heuristic (naive stop-loss),
unconstrained (never, wald_cut, gate_wald, cusum, cusum_rb_h8).

    .venv/bin/python scripts/harmbudget/riskbudget/run_fair_comparators.py real --workers 9
    .venv/bin/python scripts/harmbudget/riskbudget/run_fair_comparators.py sim --workers 9
Outputs: outputs/harmbudget/riskbudget/tmlr_extension/development/fair_{real,sim}/...
"""

import argparse
import copy
import datetime
import json
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from run_adaptive_pacing import scenarios

from shiftlab.harmbudget.joint.harness import make_policy
from shiftlab.harmbudget.riskbudget.comparators_cal import (
    CusumRollbackBudget,
    StopLossMargin,
)
from shiftlab.harmbudget.riskbudget.harness import ROOT
from shiftlab.harmbudget.riskbudget.harness_v2 import DIAG, make_arm_v2
from shiftlab.harmbudget.riskbudget.metrics import harm_summary
from shiftlab.harmbudget.riskbudget.real_streams import (
    corruption_rng,
    make_real_spec,
    make_real_tape,
)
from shiftlab.harmbudget.simulation import CONFIG_DIR, generate_tape, make_spec, run_policy

K, HS = 5.0, (14, 50)
SRC = {a["name"]: a for a in json.loads((CONFIG_DIR / "f3_confirmation_arms_v1.json").read_text())["arms"]}
_CAL_EXT = Path(__file__).resolve().parents[3] / "configs" / "tmlr_extension" / "calibrated_comparators_ext.json"
# recalibrated at T = 2000, k = 5, h in {14, 50} (calibrate_comparators_ext.py); the first run used the k = 3 file
CAL = json.loads(_CAL_EXT.read_text())["calibration"] if _CAL_EXT.exists() else {}
CAL_R_OF_H = {h: f"h{h}" for h in (14, 50) if f"h{h}" in CAL}
GRID = ROOT / "configs" / "tmlr_extension" / "development_grid.json"
SEEDS = ROOT / "configs" / "tmlr_extension" / "seed_registry.json"
OUT = ROOT / "outputs" / "harmbudget" / "riskbudget" / "tmlr_extension" / "development"
LEDGER = ROOT / "study/ledger/riskbudget.jsonl"
FIELDS = ("J", "J_never", "n_queries", "sup_harm", "frac_time_deployed", "n_forced_rollbacks", "n_vetoed_promotions")
GROUP = {"safe": "formally safe", "cal": "calibrated", "told": "told R, no guarantee", "free": "unconstrained"}


def arms() -> list[dict]:
    out = [{**copy.deepcopy(SRC[n]), "group": "free"} for n in ("never", "wald_cut", "gate_wald", "cusum", "cusum_rb_h8")]
    inners = {"wald": SRC["wald_cut"]["policy"], "gate": SRC["gate_wald"]["policy"], "cusum": SRC["cusum"]["policy"]}
    for h in HS:
        R = 2 * K + h
        for iname, ispec in inners.items():
            full = copy.deepcopy(SRC["f3_pi1_R20"])
            full.update(name=f"full_{iname}_h{h}", R=R, inner=copy.deepcopy(ispec), group="safe")
            paced = copy.deepcopy(SRC["f3v2d_R20"])
            paced.update(name=f"paced_{iname}_h{h}", R=R, inner=copy.deepcopy(ispec), group="safe")
            out += [full, paced]
        det = copy.deepcopy(SRC["f3v2d_R20"])
        det.update(name=f"detpaced_wald_h{h}", R=R, group="safe")
        det["shield"]["deterministic"] = True
        out.append(det)
        sl = copy.deepcopy(SRC["stoploss_R20"])
        sl.update(name=f"stoploss_h{h}", R=R, group="told")
        out.append(sl)
        if h in CAL_R_OF_H:
            c = CAL[CAL_R_OF_H[h]]
            out.append({"name": f"stoploss_cal_h{h}", "type": "cal", "kind": "stoploss_cal", "R": R, "v": c["stoploss_cal"]["chosen"], "group": "cal"})
            out.append({"name": f"cusumrb_cal_h{h}", "type": "cal", "kind": "cusumrb_cal", "R": R, "v": c["cusumrb_cal"]["chosen"], "group": "cal",
                        "note": "standard reached in calibration" if c["cusumrb_cal"]["standard_reached"] else "fallback: no threshold met the standard"})  # fmt: skip
    return out


def build(arm: dict, T: int, window: int | None):
    a = copy.deepcopy(arm)
    if a["type"] == "cal":
        inner = make_policy(SRC["wald_cut"]["policy"], T)
        return StopLossMargin(inner, a["R"], a["v"]) if a["kind"] == "stoploss_cal" else CusumRollbackBudget(inner, a["v"], a["R"])
    if window is not None and a["type"] == "f3v2":
        a["shield"]["window"] = int(window)
    return make_arm_v2(a, T)


def row(pol, tape, spec, seed):
    rec = run_policy(pol, tape, spec, seed)
    r = {"J": rec.J, "J_never": float(tape.ell[:, 0].sum()), "n_queries": float(rec.ledger["n_queries"]),
         "frac_time_deployed": float(np.mean(rec.a)), **harm_summary(tape, rec, spec.costs.k)}  # fmt: skip
    for f in DIAG:
        if hasattr(pol, f):
            r[f] = float(getattr(pol, f))
    return [r.get(f) for f in FIELDS]


_A: list = []
_S: list = []
_SC: dict = {}
_CACHE: dict = {}


def _init(a, s, mode):
    global _A, _S, _SC
    _A, _S = a, s
    if mode == "sim":
        _SC = scenarios(json.loads(GRID.read_text()))


def _task_real(args):
    cond, stream, ep, delay = args
    if stream not in _CACHE:
        _CACHE.clear()
        d = np.load(ROOT / "data/screen100_losses" / f"{stream}.npz")
        _CACHE[stream] = (d["l0"], d["l1"])
    l0, l1 = _CACHE[stream]
    tape = make_real_tape(l0[ep], l1[ep], delay, cond, corruption_rng(stream, ep, cond))
    spec = make_real_spec(delay, cond)
    return (cond, stream, ep), [[row(build(a, 2000, delay), tape, spec, s) for s in _S] for a in _A]


def _task_sim(args):
    sid, seed = args
    reg, window = _SC[sid]
    tape, _ = generate_tape(reg, seed, 2000)
    spec = make_spec(reg, 2000)
    w = window if window is not None else spec.delay_known
    return (sid, seed), [[row(build(a, 2000, w), tape, spec, seed)] for a in _A]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("real", "sim"))
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--n-seeds", type=int, default=None)
    ap.add_argument("--only-group", default=None, help="run only arms of this group (e.g. cal); output dir gets a suffix")
    a = ap.parse_args()
    arm_list = arms()
    if a.only_group:
        arm_list = [x for x in arm_list if x["group"] == a.only_group]
    lo = json.loads(SEEDS.read_text())["blocks"]["ext_dev_screen"][0]
    out = OUT / (f"fair_{a.mode}" + (f"_{a.only_group}" if a.only_group else ""))
    out.mkdir(parents=True, exist_ok=True)
    (out / "_arms.json").write_text(json.dumps(arm_list, indent=1, default=float))
    names = [x["name"] for x in arm_list]
    t0 = time.time()
    if a.mode == "real":
        seeds = list(range(lo + 7000, lo + 7000 + (a.n_seeds or 5)))
        stats = [s for s in json.loads((ROOT / "data/screen100_losses/stats.json").read_text()) if s["status"] == "built"]
        tasks = [(c, s["name"], e, s["delay"]) for c in ("clean", "dropout_adverse", "delay_adverse") for s in stats for e in range(s["K"])]
        fn = _task_real
    else:
        seeds = list(range(lo + 8000, lo + 8000 + (a.n_seeds or 50)))
        tasks = [(sid, s) for sid in scenarios(json.loads(GRID.read_text())) for s in seeds]
        fn = _task_sim
    res = {}
    with Pool(a.workers, initializer=_init, initargs=(arm_list, seeds if a.mode == "real" else [], a.mode), maxtasksperchild=100) as pool:
        for i, (key, rows) in enumerate(pool.imap_unordered(fn, tasks, chunksize=1)):
            res[key] = rows
            if (i + 1) % 500 == 0:
                print(f"{i + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    # (unit, arm, seed/episode..., field) -> one file per condition|stream or scenario
    groups: dict = {}
    for key, rows in res.items():
        if a.mode == "real":
            groups.setdefault((key[0], key[1]), {})[key[2]] = rows
        else:
            groups.setdefault((key[0],), {})[key[1]] = rows
    for gkey, d in groups.items():
        arr = np.array([d[k] for k in sorted(d)], float)  # (episode|seed, arm, seed', field)
        body = {"key": list(gkey), "arms": names, "index": sorted(d),
                "fields": {f: arr[..., i].transpose(1, 0, 2).tolist() for i, f in enumerate(FIELDS)}}  # fmt: skip
        p = out / ("__".join(gkey) + ".json")
        p.write_text(json.dumps(body))
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "git_sha": sha, "git_dirty": True,
           "workstream": "F3_tmlr_ext", "stage": f"fair_comparators_{a.mode}" + (f"_{a.only_group}" if a.only_group else ""),
           "config": {"arms": names, "seeds": [seeds[0], seeds[-1]], "tasks": len(tasks), "workers": a.workers},
           "results": {"out": str(out.relative_to(ROOT))}, "wall_clock_s": time.time() - t0, "note": "TMLR extension Stage 3"}  # fmt: skip
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, default=float) + "\n")
    print(f"done {len(tasks)} tasks, {len(names)} arms in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
