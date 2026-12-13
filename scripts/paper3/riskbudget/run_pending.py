"""Run the pending-estimate comparator (protocol 05H). Post hoc.

Simulation on the confirmation seeds and the 14 real streams on the registered tapes, with the
reference arms re-run alongside for pairing. ``pend_one`` (q = 1) must equal the full-sampling
shield on every run; the script stops if it does not. Writes npz files to
outputs/paper3/riskbudget/pending_estimate/.

    PYTHONPATH=src OPENBLAS_NUM_THREADS=1 python scripts/paper3/riskbudget/run_pending.py
"""

import argparse
import json
import time
from multiprocessing import Pool

import numpy as np

from shiftlab.paper3.joint.harness import make_policy
from shiftlab.paper3.riskbudget.comparators_pending import PendingEstimate
from shiftlab.paper3.riskbudget.harness import ROOT, all_regimes
from shiftlab.paper3.riskbudget.harness_v2 import make_arm_v2
from shiftlab.paper3.riskbudget.metrics import harm_summary
from shiftlab.paper3.riskbudget.real_streams import (
    ARMS_FILE,
    CONDITIONS,
    HS,
    STREAMS,
    R_of,
    T as T_REAL,
    build_real_arms,
    corruption_rng,
    delay_of,
    load_stream,
    make_real_spec,
    make_real_tape,
)
from shiftlab.paper3.simulation import generate_tape, make_spec, run_policy, seeds_for

OUT = ROOT / "outputs" / "paper3" / "riskbudget" / "pending_estimate"
LEDGER = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl"
T_SIM, RS = 300, (12, 20, 30)
MODES = ("mean", "ucb", "one")
FIELDS = ("J", "J_never", "sup_harm")


def _src():
    return {a["name"]: a for a in json.loads(ARMS_FILE.read_text())["arms"]}


def sim_arms():
    src = _src()
    arms = [src["never"], src["wald_cut"]]
    arms += [src[f"{p}_R{R}"] for R in RS for p in ("f3_pi1", "stoploss")]
    inner = src["f3_pi1_R20"]["inner"]
    arms += [
        {"name": f"pend_{m}_R{R}", "type": "pending", "mode": m, "R": R, "inner": inner}
        for R in RS
        for m in MODES
    ]
    return arms


def real_arms():
    by = {a["name"]: a for a in build_real_arms()}
    arms = [by["never"], by["wald_cut"]]
    arms += [by[f"{p}_h{h}"] for h in HS for p in ("f3_pi1", "stoploss")]
    inner = by["f3_pi1_h14"]["inner"]
    arms += [
        {"name": f"pend_{m}_h{h}", "type": "pending", "mode": m, "R": R_of(h), "inner": inner}
        for h in HS
        for m in MODES
    ]
    return arms


def make(arm, T):
    if arm["type"] == "pending":
        return PendingEstimate(make_policy(arm["inner"], T), arm["R"], arm["mode"])
    return make_arm_v2(arm, T)


def row(arm, tape, spec, seed, T):
    rec = run_policy(make(arm, T), tape, spec, seed)
    sup = harm_summary(tape, rec, spec.costs.k)["sup_harm"]
    return float(rec.J), float(tape.ell[:, 0].sum()), float(sup)


_ARMS = _REG = None
_DATA: dict = {}


def _init(kind):
    global _ARMS, _REG
    _ARMS = sim_arms() if kind == "sim" else real_arms()
    _REG = all_regimes() if kind == "sim" else None


def _sim_task(args):
    rid, seed = args
    reg = _REG[rid]
    tape, _ = generate_tape(reg, seed, T_SIM)
    spec = make_spec(reg, T_SIM)
    return rid, seed, [row(a, tape, spec, seed, T_SIM) for a in _ARMS]


def _real_task(args):
    cond, stream, ep, seeds = args
    if stream not in _DATA:
        _DATA[stream] = load_stream(stream)
    l0, l1 = _DATA[stream]
    delay = delay_of(stream)
    tape = make_real_tape(l0[ep], l1[ep], delay, cond, corruption_rng(stream, ep, cond))
    spec = make_real_spec(delay, cond)
    out = [[row(a, tape, spec, s, T_REAL) for s in seeds] for a in _ARMS]
    return cond, stream, ep, out


def check_identity(names, data, suffix):
    """data[..., arm, field] -> q = 1 must reproduce the full-sampling shield exactly."""
    for tag in suffix:
        a, b = names.index(f"f3_pi1_{tag}"), names.index(f"pend_one_{tag}")
        assert np.array_equal(data[..., a, :], data[..., b, :]), f"q=1 differs from shield at {tag}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    seeds = seeds_for("confirmation", 1000, 500000)[: 5 if a.smoke else 1000]
    rids = list(all_regimes())
    names = [x["name"] for x in sim_arms()]
    sim = np.empty((len(rids), len(seeds), len(names), len(FIELDS)))
    pos = {s: i for i, s in enumerate(seeds)}
    with Pool(a.workers, initializer=_init, initargs=("sim",)) as pool:
        tasks = [(r, s) for r in rids for s in seeds]
        for rid, seed, rows in pool.imap_unordered(_sim_task, tasks, chunksize=20):
            sim[rids.index(rid), pos[seed]] = rows
    check_identity(names, sim, [f"R{R}" for R in RS])
    if not a.smoke:
        np.savez_compressed(OUT / "sim.npz", data=sim, arms=names, regimes=rids, fields=FIELDS)
    print(f"sim done {time.time() - t0:.0f}s", flush=True)

    names = [x["name"] for x in real_arms()]
    pseeds = seeds_for("dev", 20, 60000)[: 2 if a.smoke else 20]
    n_ep = {s: len(load_stream(s)[0]) for s in STREAMS}
    tasks = [
        (c, s, e, pseeds)
        for c in CONDITIONS
        for s in STREAMS
        for e in range(1 if a.smoke else n_ep[s])
    ]
    res = {}
    with Pool(a.workers, initializer=_init, initargs=("real",), maxtasksperchild=40) as pool:
        for c, s, e, out in pool.imap_unordered(_real_task, tasks, chunksize=1):
            res[(c, s, e)] = np.array(out).transpose(1, 0, 2)  # (seeds, arms, fields)
    arrays = {}
    for c in CONDITIONS:
        for s in STREAMS:
            eps = sorted(e for cc, ss, e in res if cc == c and ss == s)
            arrays[f"{c}|{s}"] = np.stack([res[(c, s, e)] for e in eps])  # (ep, seed, arm, field)
            check_identity(names, arrays[f"{c}|{s}"], [f"h{h}" for h in HS])
    if not a.smoke:
        np.savez_compressed(OUT / "real.npz", arms=names, fields=FIELDS, **arrays)
        with open(LEDGER, "a", encoding="utf-8") as f:
            rec = {
                "stage": "pending_estimate_posthoc",
                "workstream": "F3_riskbudget",
                "config": {"protocol": "05H", "sim_seeds": [seeds[0], seeds[-1]], "n": len(seeds)},
                "wall_clock_s": time.time() - t0,
            }
            f.write(json.dumps(rec) + "\n")
    print(f"all done {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
