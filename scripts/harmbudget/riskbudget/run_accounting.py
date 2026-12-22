"""K8: accounting-conservatism diagnostics (configs/tmlr_extension/accounting_AC1.json).

    .venv/bin/python scripts/harmbudget/riskbudget/run_accounting.py factorial|natural --workers 8
Output: outputs/harmbudget/riskbudget/tmlr_extension/accounting/<kind>.npz and cells.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_factorial as rf  # noqa: E402
from run_fair_comparators import arms, build  # noqa: E402

from shiftlab.harmbudget.contracts import Costs  # noqa: E402
from shiftlab.harmbudget.riskbudget.harness import ROOT  # noqa: E402
from shiftlab.harmbudget.riskbudget.real_streams import make_real_spec, make_real_tape  # noqa: E402
from shiftlab.harmbudget.simulation import Regime, generate_tape, make_spec, run_policy  # noqa: E402

TX = ROOT / "configs/tmlr_extension"
OUT = ROOT / "outputs/harmbudget/riskbudget/tmlr_extension/accounting"
DATA, NATURAL = ROOT / "data/confirmation_losses_w2", ROOT / "data/natural_delay"
K = 5.0
METRICS = ("J", "sup_H", "peak_W", "med_G", "p95_G", "nb80", "nb90", "nb95", "n_prom", "n_veto", "n_forced", "n_pi1", "n_samp", "n_blind",
           "pend_prom", "n_deployed", "rode_out", "n_queries")  # fmt: skip
SHIELDS = ("full", "paced", "detpaced")
N_SEEDS = 20
PAIRS = ("hotel_bookings__A", "hotel_bookings__B", "nyc_311_2024_03__A", "nyc_311_2024_03__B")
_C: dict = {}


def full_v2(paced):
    """Full-sampling form of the v2 accounting (pi_min = 1, delta = 0), so that the internal bound is recorded."""
    import copy

    f = copy.deepcopy(paced)
    f["name"] = paced["name"].replace("paced", "fullv2")
    f["shield"].update(pi_min=1.0, delta=0.0)
    return f


def instrument(pol):
    pend = []
    orig = pol.act

    def act(view):
        before = float(pol.P1 + pol.Pu + pol.U)
        prev = view.prev_action
        dec = orig(view)
        if prev == 0 and dec.action == 1:
            pend.append(before)
        return dec

    pol.act = act
    return pend


def harm_path(tape, a):
    a = np.asarray(a, int)
    excess = np.where(a == 1, tape.ell[:, 1] - tape.ell[:, 0], 0.0)
    sw = (a != np.r_[0, a[:-1]]).astype(float)
    return np.cumsum(excess) + K * np.cumsum(sw)


def one(arm, T, window, tape, spec, seed, R):
    pol = build(arm, T, window)
    shield = arm["type"] == "f3v2"
    pend = instrument(pol) if shield else []
    rec = run_policy(pol, tape, spec, seed)
    a = np.asarray(rec.a, int)
    H = harm_path(tape, a)
    out = dict.fromkeys(METRICS, np.nan)
    out.update(J=rec.J, sup_H=float(H.max()), n_queries=float(rec.ledger["n_queries"]), n_prom=float(((a == 1) & (np.r_[0, a[:-1]] == 0)).sum()))
    if shield:
        Hb = np.asarray(pol.Hb, float)
        dep = np.isfinite(Hb)
        W = Hb + K
        gap = (Hb - H)[dep] / R
        wr = W[dep] / R
        out.update(peak_W=float(pol.I_max) / R, med_G=float(np.median(gap)) if dep.any() else np.nan, p95_G=float(np.percentile(gap, 95)) if dep.any() else np.nan,
                   nb80=float((wr >= 0.8).mean()) if dep.any() else np.nan, nb90=float((wr >= 0.9).mean()) if dep.any() else np.nan,
                   nb95=float((wr >= 0.95).mean()) if dep.any() else np.nan, n_veto=float(pol.n_vetoed_promotions), n_forced=float(pol.n_forced_rollbacks),
                   n_pi1=float(pol.n_pi1), n_samp=float(pol.n_sampled), n_blind=float(pol.n_blind), pend_prom=float(np.mean(pend)) if pend else np.nan,
                   n_deployed=float(dep.sum()), rode_out=float(pol.rode_out))  # fmt: skip
    return [out[m] for m in METRICS]


def _init_f():
    _C["base"] = json.loads(rf.REG.read_text())["base"]


def task_f(args):
    i, c, seed = args
    b = _C["base"]
    T = b["T"]
    reg = Regime(c["id"], {"r": c["r"], **{k: b[k] for k in ("e_both", "rho", "x_scale")}, "delay": c["delay"],
                           "path": {"type": "steps", "knots": b["paths"][c["knots"]]}}, Costs(c_q=b["c_q"], k=K), c["B"])  # fmt: skip
    tape, _ = generate_tape(reg, seed, T)
    spec = make_spec(reg, T)
    R = 2 * K + c["h"]
    al = rf.arm_list(c["h"])
    al[2] = full_v2(al[3])
    names = ["never", "wald_cut", "full", "paced", "detpaced"]
    return i, seed, [one(a, T, c["d"], tape, spec, seed, R) for a in al], names


def task_n(args):
    i, c, seed = args
    name, ep, h = c["pair"], c["ep"], c["h"]
    z = np.load(DATA / f"{name}.npz")
    dn = np.load(NATURAL / f"{name}.npz")["dnat"][ep]
    delay = c["delay"]
    tape = make_real_tape(z["l0"][ep], z["l1"][ep], delay, "natural", np.random.default_rng(0), delays=dn)
    spec = make_real_spec(delay, "natural")
    src = {x["name"]: x for x in arms()}
    al = [src["never"], src["wald_cut"], src[f"full_wald_h{h}"], src[f"paced_wald_h{h}"], src[f"detpaced_wald_h{h}"]]
    R = 2 * K + h
    al[2] = full_v2(al[3])
    for x in al[2:]:
        assert abs(x["R"] - R) < 1e-9, (x["name"], x["R"], R)
    return i, seed, [one(a, 2000, delay, tape, spec, seed, R) for a in al], None


def _noop():
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=("factorial", "natural"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    reg = json.loads((TX / "seed_registry.json").read_text())["blocks"]
    if a.kind == "factorial":
        cs = rf.cells(json.loads(rf.PROTO.read_text()))
        lo, fn, init = reg["ext_factorial"][0], task_f, _init_f
    else:
        stats = {s["name"]: s for s in json.loads((DATA / "stats.json").read_text())}
        cs = [{"id": f"{n}_ep{e}_h{h}", "pair": n, "ep": e, "h": h, "delay": stats[n]["delay"]} for n in PAIRS for e in range(stats[n]["K"]) for h in (14, 50)]
        lo, fn, init = reg["ext_natural_delay"][0], task_n, _noop
    seeds = list(range(lo, lo + N_SEEDS))
    if a.dry:
        init()
        t = time.time()
        r = fn((0, cs[-1], seeds[0]))
        print(len(cs), [dict(zip(METRICS, x))["peak_W"] for x in r[2]], f"{time.time() - t:.2f}s")
        return
    res = np.full((len(cs), len(seeds), 5, len(METRICS)), np.nan)
    si = {s: j for j, s in enumerate(seeds)}
    t0 = time.time()
    tasks = [(i, c, s) for i, c in enumerate(cs) for s in seeds]
    print(f"{a.kind}: {len(cs)} cells x {len(seeds)} seeds", flush=True)
    with Pool(a.workers, initializer=init, maxtasksperchild=500) as pool:
        for n, (i, s, rows, _) in enumerate(pool.imap_unordered(fn, tasks, chunksize=4)):
            res[i, si[s]] = np.array(rows, float)
            if (n + 1) % 1000 == 0:
                print(f"{n + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / f"{a.kind}.npz", X=res, seeds=seeds, arms=["never", "wald_cut", "full", "paced", "detpaced"], metrics=METRICS)
    (OUT / f"{a.kind}_cells.json").write_text(json.dumps(cs, indent=1))
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
