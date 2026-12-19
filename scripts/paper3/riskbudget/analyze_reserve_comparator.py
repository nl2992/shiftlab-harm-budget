"""K11 (plan T5): the worst-case reserve ("detpaced": every unqueried exposed round booked at one unit, never credited) as the
primary matched comparator, on the FX1 factorial tapes (same tapes, budget, delay, label budget and seeds for every arm).
Re-analysis of existing runs (post-hoc, labelled). Gainful cells = Wald gain >= 5%.
Writes results/riskbudget/reserve_comparator.json, paper/f3_tmlr/RESERVE_COMPARATOR_REPORT.md, tables/reserve_macros.tex, tables/tab_reserve.tex."""
import json
from pathlib import Path

import numpy as np

import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
RUN = ROOT / "outputs/paper3/riskbudget/tmlr_extension/factorial"
RES = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"
rng = np.random.default_rng(5313999001)
z = np.load(RUN / "runs.npz", allow_pickle=True)
X, arms, fields = z["X"], list(z["arms"]), list(z["fields"])
cs = json.loads((RUN / "cells.json").read_text())
f, a = {k: i for i, k in enumerate(fields)}, {k: i for i, k in enumerate(arms)}
rows = []
for i, c in enumerate(cs):
    J = X[i, :, :, f["J"]].mean(0)
    jn, jw = J[a["never"]], J[a["wald_cut"]]
    r = {"h": c["h"], "r": c["r"], "x": c["x"], "feedback": c["feedback"], "gain": (jn - jw) / jn, "R": 10 + c["h"]}
    for arm in ("full", "paced", "detpaced"):
        r[f"{arm}_ret"] = (jn - J[a[arm]]) / (jn - jw) if jn - jw > 0 else np.nan
        r[f"{arm}_J"] = J[a[arm]] / jn
        r[f"{arm}_q"] = X[i, :, a[arm], f["n_queries"]].mean()
        r[f"{arm}_over"] = int((X[i, :, a[arm], f["sup_harm"]] > r["R"] + 1e-9).sum())
    rows.append(r)
G = [r for r in rows if r["gain"] >= 0.05]
med = lambda v: float(np.median(v)) if len(v) else None  # noqa: E731


def boot(sel, key_a, key_b, B=5000):
    d = np.array([r[key_a] - r[key_b] for r in sel])
    if len(d) < 5:
        return None
    s = [np.median(rng.choice(d, len(d))) for _ in range(B)]
    return [float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))]


out = {"n_gainful": len(G), "table": {}}
for fb in ("fixed", "dropout30", "dropout_adverse60"):
    for h in (14, 50, 100):
        for lab, flt in (("x<.5", lambda r: r["x"] < 0.5), ("x>=.5", lambda r: r["x"] >= 0.5)):
            s = [r for r in G if r["feedback"] == fb and r["h"] == h and flt(r)]
            if not s:
                continue
            out["table"][f"{fb}|{h}|{lab}"] = {
                "n": len(s), "ret_paced": med([r["paced_ret"] for r in s]), "ret_full": med([r["full_ret"] for r in s]), "ret_det": med([r["detpaced_ret"] for r in s]),
                "paced_minus_det": med([r["paced_ret"] - r["detpaced_ret"] for r in s]), "ci": boot(s, "paced_ret", "detpaced_ret"),
                "J_paced": float(np.mean([r["paced_J"] for r in s])), "J_det": float(np.mean([r["detpaced_J"] for r in s])),
                "q_paced": float(np.mean([r["paced_q"] for r in s])), "q_det": float(np.mean([r["detpaced_q"] for r in s])), "q_full": float(np.mean([r["full_q"] for r in s])),
                "over": int(sum(r["paced_over"] + r["detpaced_over"] + r["full_over"] for r in s)),
            }  # fmt: skip
allover = int(sum(r[f"{x}_over"] for r in rows for x in ("full", "paced", "detpaced")))
lo = [r for r in G if r["x"] < 0.5]
out["pooled"] = {"n_lt05": len(lo), "ret_paced": med([r["paced_ret"] for r in lo]), "ret_det": med([r["detpaced_ret"] for r in lo]), "diff": med([r["paced_ret"] - r["detpaced_ret"] for r in lo]),
                 "diff_ci": boot(lo, "paced_ret", "detpaced_ret"), "share_paced_ge_det": float(np.mean([r["paced_ret"] >= r["detpaced_ret"] for r in lo])),
                 "q_ratio": float(np.mean([r["detpaced_q"] for r in lo]) / np.mean([r["paced_q"] for r in lo])), "over_all_cells": allover}  # fmt: skip
import csv  # paired cell-level results (gainful, x < .5), enough to recompute both intervals without the raw runs
with open(RES / "reserve_paired_cells.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["feedback", "r", "h", "x", "paced_retained", "reserve_retained"])
    for r in lo:
        w.writerow([r["feedback"], r["r"], r["h"], f'{r["x"]:.4f}', f'{r["paced_ret"]:.6f}', f'{r["detpaced_ret"]:.6f}'])
from reproduce_reserve_intervals import intervals  # same function the reviewer script uses

_, out["pooled"]["diff_ci"], out["pooled"]["grouped_ci"], out["pooled"]["n_groups"] = intervals([r["paced_ret"] - r["detpaced_ret"] for r in lo], [(r["r"], r["h"]) for r in lo])
fb = {k: [r for r in G if r["feedback"] == k and r["x"] < 0.5] for k in ("fixed", "dropout30", "dropout_adverse60")}
out["by_feedback_lt05"] = {k: {"n": len(v), "ret_paced": med([r["paced_ret"] for r in v]), "ret_det": med([r["detpaced_ret"] for r in v]), "ret_full": med([r["full_ret"] for r in v])} for k, v in fb.items()}
(RES / "reserve_comparator.json").write_text(json.dumps(out, indent=1))
P = out["pooled"]
pc = lambda v: f"{100 * v:.0f}"  # noqa: E731
M = {"RcN": str(P["n_lt05"]), "RcPaced": pc(P["ret_paced"]), "RcDet": pc(P["ret_det"]), "RcDiff": pc(P["diff"]), "RcDiffLo": pc(P["diff_ci"][0]), "RcDiffHi": pc(P["diff_ci"][1]),
     "RcDiffGLo": pc(P["grouped_ci"][0]), "RcDiffGHi": pc(P["grouped_ci"][1]), "RcNGroups": str(P["n_groups"]), "RcShare": pc(P["share_paced_ge_det"]), "RcQRatio": f"{P['q_ratio']:.2f}", "RcOver": str(P["over_all_cells"]), "RcRuns": f"{X.shape[0] * X.shape[1]:,}".replace(",", "{,}")}
for k, short in (("fixed", "Fixed"), ("dropout30", "Drop"), ("dropout_adverse60", "Adv")):
    v = out["by_feedback_lt05"][k]
    M.update({f"Rc{short}Paced": pc(v["ret_paced"]), f"Rc{short}Det": pc(v["ret_det"]), f"Rc{short}Full": pc(v["ret_full"]), f"Rc{short}N": str(v["n"])})
(ROOT / "paper/f3_tmlr/tables/reserve_macros.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in M.items()))
T = ["\\begin{tabular}{llrrrrr}", "\\toprule", "Feedback & Headroom $h$ & Cells & Paced & Full & Reserve & Paced$-$reserve\\\\", "\\midrule"]
nm = {"fixed": "fixed delay", "dropout30": "30\\% dropout", "dropout_adverse60": "adverse dropout"}
for fbk in ("fixed", "dropout30", "dropout_adverse60"):
    for h in (14, 50, 100):
        k = f"{fbk}|{h}|x<.5"
        if k in out["table"]:
            v = out["table"][k]
            T.append(f"{nm[fbk]} & {h} & {v['n']} & {pc(v['ret_paced'])}\\% & {pc(v['ret_full'])}\\% & {pc(v['ret_det'])}\\% & {100 * v['paced_minus_det']:+.0f} pts\\\\")
T += ["\\bottomrule", "\\end{tabular}"]
(ROOT / "paper/f3_tmlr/tables/tab_reserve.tex").write_text("\n".join(T) + "\n")
L = ["# Worst-case reserve as the primary matched comparator (ledger K11, plan T5)", "", "Re-analysis of the FX1 factorial runs (post-hoc; same tapes, budget, delay, label budget and seeds for every arm). Median share of Wald's gain kept on gainful cells with x < .5.", "", "| Feedback | h | cells | paced | full | reserve | paced - reserve (median, paired) |", "|---|---|---|---|---|---|---|"]
for k, v in out["table"].items():
    if k.endswith("x<.5"):
        L.append(f"| {k.split('|')[0]} | {k.split('|')[1]} | {v['n']} | {pc(v['ret_paced'])}% | {pc(v['ret_full'])}% | {pc(v['ret_det'])}% | {100 * v['paced_minus_det']:+.0f} pts |")
L += ["", f"Pooled over the {P['n_lt05']} gainful cells with x < .5: paced keeps {M['RcPaced']}% and the reserve {M['RcDet']}% of Wald's gain; paired median difference {M['RcDiff']} points (bootstrap 95% interval {M['RcDiffLo']} to {M['RcDiffHi']}); paced is at least as good on {M['RcShare']}% of cells. The reserve buys {M['RcQRatio']}x the labels of the paced shield. Runs above R over all cells and the three arms: {M['RcOver']}."]
(ROOT / "paper/f3_tmlr/RESERVE_COMPARATOR_REPORT.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
