"""Worst-case reserve on the registered confirmation streams (no new runs).
The confirmation ran the reserve as a frozen arm (detpaced_wald_h14 / detpaced_wald_h50). This script reports, from the pooled summary, the share
of Wald's gain kept by the paced shield, full sampling and the reserve on every gainful stream-pair, for every condition and headroom.
    python scripts/harmbudget/riskbudget/analyze_confirmation_reserve.py
Writes study/results/riskbudget/confirmation_reserve.json, paper/manuscript/tables/tab_conf_reserve.tex and tables/conf_reserve_macros.tex."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
S = json.loads((ROOT / "outputs/harmbudget/riskbudget/tmlr_extension/confirmation_pooled4/_summary.json").read_text())["cells"]
TOL = 0.01  # shares within one point count as tied
out, rows_tex = {}, []
names = {"clean": "clean", "dropout_adverse": "adverse dropout", "delay_adverse": "adverse delay"}
tot = {"pairs": 0, "ahead": 0, "tied": 0, "behind": 0, "over": 0}
for key, c in S.items():
    G = [r for r in c["rows"] if r["gainful"]]
    if not G:
        continue
    cond, h = key.rsplit("_h", 1)
    d = [r["paced_wald_ret"] - r["detpaced_wald_ret"] for r in G]
    ahead, tied, behind = sum(x > TOL for x in d), sum(abs(x) <= TOL for x in d), sum(x < -TOL for x in d)
    over = sum(r[f"{a}_n_over"] for r in c["rows"] for a in ("paced_wald", "detpaced_wald", "full_wald"))
    out[key] = {"n_gainful": len(G), "paced_median": float(np.median([r["paced_wald_ret"] for r in G])), "reserve_median": float(np.median([r["detpaced_wald_ret"] for r in G])),
                "full_median": float(np.median([r["full_wald_ret"] for r in G])), "paced_minus_reserve_median": float(np.median(d)), "paced_ahead": ahead, "tied": tied, "paced_behind": behind,
                "max_gain_points": float(100 * max(d)), "runs_over_R_three_arms": int(over),
                "pairs": [{"name": r["name"], "group": r["group"], "x": r["x"], "paced": r["paced_wald_ret"], "reserve": r["detpaced_wald_ret"], "full": r["full_wald_ret"]} for r in G]}  # fmt: skip
    if key in ("clean_h14", "clean_h50"):
        for k, v in (("pairs", len(G)), ("ahead", ahead), ("tied", tied), ("behind", behind)):
            tot[k] += v
    tot["over"] += over
    pc = lambda v: f"{100 * v:.0f}"  # noqa: E731
    rows_tex.append(f"{names.get(cond, cond)} & {h} & {len(G)} & {pc(out[key]['paced_median'])}\\% & {pc(out[key]['full_median'])}\\% & {pc(out[key]['reserve_median'])}\\% & {ahead}/{tied}/{behind}\\\\")
out["clean_pooled"] = tot
(ROOT / "study/results/riskbudget/confirmation_reserve.json").write_text(json.dumps(out, indent=1))
T = ["\\begin{tabular}{llrrrrr}", "\\toprule", "Feedback & $h$ & Gainful pairs & Paced & Full & Reserve & Paced ahead/tied/behind\\\\", "\\midrule", *rows_tex, "\\bottomrule", "\\end{tabular}"]
(ROOT / "paper/manuscript/tables/tab_conf_reserve.tex").write_text("\n".join(T) + "\n")
c50 = out["clean_h50"]
M = {"CrAtLeast": str(tot["ahead"] + tot["tied"]), "CrPairsClean": str(tot["pairs"]), "CrAhead": str(tot["ahead"]), "CrTied": str(tot["tied"]), "CrBehind": str(tot["behind"]),
     "CrCleanFiftyPaced": f"{100 * c50['paced_median']:.0f}", "CrCleanFiftyDet": f"{100 * c50['reserve_median']:.0f}",
     "CrMaxGain": f"{c50['max_gain_points']:.0f}", "CrOver": str(tot["over"])}
(ROOT / "paper/manuscript/tables/conf_reserve_macros.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in M.items()))
for k, v in out.items():
    if k != "clean_pooled":
        print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items() if a != "pairs"})
print(tot, M)
