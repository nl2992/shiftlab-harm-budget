"""Analyse the risk-tolerance frontier (risk_sens_RS1.json): table, macros source and figure."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_confirmation import wilson_hi, wilson_lo  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "outputs/paper3/riskbudget/tmlr_extension/risk_sens"
OUT = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/risk_sens_summary.json"
LAB = {"never": "never", "wald_cut": "Wald with cutoff", "full_wald": "shield, full ($\\delta=0$)", "paced_d0.01": "shield, paced $\\delta=.01$",
       "paced_d0.05": "shield, paced $\\delta=.05$", "paced_d0.1": "shield, paced $\\delta=.10$", "detpaced_wald": "worst-case reserve",
       "stoploss_cal": "stop-loss, calibrated", "cusumrb_cal": "CUSUM rollback, calibrated"}  # fmt: skip


def main() -> None:
    z = np.load(RUN / "runs.npz", allow_pickle=True)
    X, arms, fields = z["X"], list(z["arms"]), list(z["fields"])
    cells = json.loads((RUN / "cells.json").read_text())
    fi = {f: i for i, f in enumerate(fields)}
    out = {}
    for c, cell in enumerate(cells):
        R = 10 + cell["h"]
        d = {}
        for a, name in enumerate(arms):
            J, Jn, sup = X[c, :, a, fi["J"]], X[c, :, a, fi["J_never"]], X[c, :, a, fi["sup_harm"]]
            n, over = len(sup), int((sup > R + 1e-9).sum())
            d[name] = {"J_over_Jnever": float(J.mean() / Jn.mean()), "viol": over / n, "wilson": [wilson_lo(over, n), wilson_hi(over, n)],
                       "q95": float(np.quantile(sup, .95)), "q99": float(np.quantile(sup, .99)), "labels": float(X[c, :, a, fi["n_queries"]].mean()),
                       "promotions": float(X[c, :, a, fi["n_promotions"]].mean()), "rollbacks": float(X[c, :, a, fi["n_rollbacks"]].mean()),
                       "deployed": float(X[c, :, a, fi["frac_time_deployed"]].mean())}  # fmt: skip
        out[cell["id"]] = d
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    for k, d in out.items():
        print(k, " ".join(f"{a}:{v['J_over_Jnever']:.3f}/{100 * v['viol']:.2f}%" for a, v in d.items()))
    # the figure is drawn by paper/f3_tmlr/figures/fig_risk_frontier.py from the summary written above



if __name__ == "__main__":
    main()
