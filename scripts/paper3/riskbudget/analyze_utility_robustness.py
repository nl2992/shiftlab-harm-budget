"""K9 (plan T4): utility robustness on the 32 primary stream-pairs (clean, h=50, B=200; confirmation_summary_pooled4.json).
Post-hoc sensitivity of the gainful-pair definition (Wald gain >= 1%, 5% (registered), 10%, any positive gain), with
source-group and family counts and exact (Clopper-Pearson) group-level intervals. Re-analysis only; no new runs.
Writes results/riskbudget/utility_robustness.json, paper/f3_tmlr/UTILITY_ROBUSTNESS_REPORT.md, tables/utility_robustness_macros.tex."""
import json
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"
rows = json.loads((RES / "confirmation_summary_pooled4.json").read_text())["pairs_primary"]


def cp(k, n, a=0.05):
    lo = 0.0 if k == 0 else stats.beta.ppf(a / 2, k, n - k + 1)
    hi = 1.0 if k == n else stats.beta.ppf(1 - a / 2, k + 1, n - k)
    return float(lo), float(hi)


out = {"n_pairs": len(rows), "levels": {}}
for lab, thr in (("1pct", 0.01), ("5pct", 0.05), ("10pct", 0.10), ("positive", 1e-12)):
    g = [r for r in rows if r["wald_gain"] is not None and r["wald_gain"] >= thr]
    groups = sorted({r["group"] for r in g})
    ok = [gr for gr in groups if all(r["selector_normJ"] < 1 for r in g if r["group"] == gr)]
    lo, hi = cp(len(ok), len(groups)) if groups else (None, None)
    out["levels"][lab] = {
        "threshold": thr if lab != "positive" else 0.0, "pairs": len(g), "groups": len(groups), "families": len({r["family"] for r in g}),
        "selector_beats_never_pairs": int(sum(r["selector_normJ"] < 1 for r in g)), "groups_all_beat": len(ok), "group_cp95": [lo, hi], "group_cp95_onesided_lo": (float(stats.beta.ppf(0.05, len(ok), len(groups) - len(ok) + 1)) if ok else 0.0),
        "pair_cp95": list(cp(int(sum(r["selector_normJ"] < 1 for r in g)), len(g))) if g else None,
        "median_ret": float(np.median([r["selector_ret"] for r in g if r.get("selector_ret") is not None])) if g else None,
        "mean_normJ": float(np.mean([r["selector_normJ"] for r in g])) if g else None,
    }
(RES / "utility_robustness.json").write_text(json.dumps(out, indent=1))
M = {}
nm = {"1pct": "One", "5pct": "Five", "10pct": "Ten", "positive": "Pos"}
for k, v in out["levels"].items():
    t = nm[k]
    M.update({f"Ur{t}Pairs": str(v["pairs"]), f"Ur{t}Groups": str(v["groups"]), f"Ur{t}Fam": str(v["families"]), f"Ur{t}Beat": str(v["selector_beats_never_pairs"]),
              f"Ur{t}GroupsOk": str(v["groups_all_beat"]), f"Ur{t}GroupLo": f"{100 * v['group_cp95'][0]:.0f}", f"Ur{t}GroupLoOne": f"{100 * v['group_cp95_onesided_lo']:.0f}", f"Ur{t}MedRet": f"{100 * v['median_ret']:.0f}",
              f"Ur{t}MeanJ": f"{v['mean_normJ']:.2f}"})  # fmt: skip
(ROOT / "paper/f3_tmlr/tables/utility_robustness_macros.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in M.items()))
L = ["# Utility robustness (ledger K9, plan T4)", "", "Post-hoc sensitivity of the gainful-pair definition on the 32 primary stream-pairs; re-analysis of existing runs. Exact Clopper-Pearson 95% intervals at the source-group level (a one-sided 95% lower bound is given in the JSON; a group counts when the selector beats never switching on all its qualifying pairs).", "",
     "| Gain threshold | Pairs | Source groups | Families | Selector beats never (pairs) | Groups, all pairs beat | Group-level 95% CI | Mean J/J(never) | Median retained |", "|---|---|---|---|---|---|---|---|---|"]
for k, v in out["levels"].items():
    L.append(f"| {k} | {v['pairs']} | {v['groups']} | {v['families']} | {v['selector_beats_never_pairs']} | {v['groups_all_beat']} | [{v['group_cp95'][0]:.2f}, {v['group_cp95'][1]:.2f}] | {v['mean_normJ']:.2f} | {v['median_ret']:.2f} |")
(ROOT / "paper/f3_tmlr/UTILITY_ROBUSTNESS_REPORT.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
