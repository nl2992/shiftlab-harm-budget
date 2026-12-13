"""Extended per-pair metrics for a confirmation wave (8/10 programme, plan 1.5).

Per (condition, h, pair) and arm: max sup harm, runs over R with Wilson 95% interval, mean J/J(never),
J relative to the best arm that kept the budget in that cell, labels bought, forced rollbacks, share of
time deployed; per pair: share of episodes where the challenger is harmful (sum l1 > sum l0).
    CONF_DATA=... CONF_RUN_OUT=... CONF_EXT_NAME=extended_w3.json .venv/bin/python scripts/paper3/riskbudget/analyze_extended.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_confirmation import wilson_hi, wilson_lo  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / os.environ["CONF_DATA"]
RUN = ROOT / os.environ["CONF_RUN_OUT"]
OUT = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget" / os.environ.get("CONF_EXT_NAME", "extended.json")
CONDS = os.environ.get("CONF_CONDITIONS", "clean,dropout_adverse,delay_adverse").split(",")
BUDGET_ARMS = ("full_wald", "paced_wald", "detpaced_wald", "stoploss_cal", "cusumrb_cal")


def main() -> None:
    stats = [s for s in json.loads((DATA / "stats.json").read_text()) if s["status"] == "built"]
    res = {"pairs": {}, "cells": {}}
    for s in stats:
        z = np.load(DATA / f"{s['name']}.npz")
        res["pairs"][s["name"]] = {"group": s["group"], "family": s["family"], "K": s["K"],
                                   "share_harmful_episodes": float((z["l1"].sum(1) > z["l0"].sum(1)).mean())}  # fmt: skip
    for c in CONDS:
        for h in (14, 50):
            R = 10 + h
            cell = {}
            for s in stats:
                f = RUN / f"{c}__{s['name']}.json"
                if not f.exists():
                    continue
                b = json.loads(f.read_text())
                F = {k: np.array(v, float) for k, v in b["fields"].items()}  # (arm, episode, seed)
                ai = {a: i for i, a in enumerate(b["arms"])}
                Jn = F["J_never"][0].sum()
                per = {}
                for a in ["never", "wald_cut"] + [f"{x}_h{h}" for x in BUDGET_ARMS]:
                    i = ai[a]
                    sup = F["sup_harm"][i]
                    n, over = sup.size, int((sup > R + 1e-9).sum())
                    per[a] = {"J_over_Jnever": float(F["J"][i].sum() / Jn) if Jn > 0 else None, "max_sup_harm": float(sup.max()),
                              "runs_over_R": over, "runs": n, "wilson": [wilson_lo(over, n), wilson_hi(over, n)],
                              "labels_per_episode": float(F["n_queries"][i].mean()), "forced_rollbacks_per_episode": float(np.nanmean(F["n_forced_rollbacks"][i])),
                              "time_deployed": float(F["frac_time_deployed"][i].mean())}  # fmt: skip
                kept = [a for a in per if a.endswith(f"_h{h}") and per[a]["runs_over_R"] == 0 and per[a]["J_over_Jnever"] is not None]
                best = min((per[a]["J_over_Jnever"] for a in kept if not a.startswith(("full_wald", "paced_wald"))), default=None)
                for a in per:
                    per[a]["J_rel_best_other_budget_arm"] = (per[a]["J_over_Jnever"] / best) if best and per[a]["J_over_Jnever"] is not None else None
                cell[s["name"]] = per
            res["cells"][f"{c}_h{h}"] = cell
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(f"wrote {OUT}")
    for k, cell in res["cells"].items():
        for n, per in cell.items():
            p = per[f"paced_wald_h{k[-2:]}"]
            print(f"{k:22s} {n:24s} paced J/Jn {p['J_over_Jnever']:.3f} vs best other budget arm x{p['J_rel_best_other_budget_arm'] or float('nan'):.3f} "
                  f"over {p['runs_over_R']}/{p['runs']} maxH {p['max_sup_harm']:.1f} labels {p['labels_per_episode']:.0f} roll {p['forced_rollbacks_per_episode']:.2f} dep {p['time_deployed']:.2f}")


if __name__ == "__main__":
    main()
