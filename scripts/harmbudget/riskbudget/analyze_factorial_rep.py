"""FX2 analysis (configs/tmlr_extension/factorial_FX2_replication.json): paced shield versus the worst-case reserve on fresh seeds.
    python scripts/harmbudget/riskbudget/analyze_factorial_rep.py [--runs DIR] [--tag rep]
Writes study/results/riskbudget/reserve_replication.json and paper/manuscript/tables/replication_macros.tex.
With --runs pointing at the FX1 runs it reproduces the published post hoc numbers (a fidelity check of this script)."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reproduce_reserve_intervals import intervals  # noqa: E402

DEFAULT_RUNS = ROOT / "outputs/harmbudget/riskbudget/tmlr_extension/factorial_rep"
ap = argparse.ArgumentParser()
ap.add_argument("--runs", default=str(DEFAULT_RUNS))
ap.add_argument("--no-write", action="store_true", help="print only")
a = ap.parse_args()
RUN = Path(a.runs)
z = np.load(RUN / "runs.npz", allow_pickle=True)
X, arms, fields = z["X"], list(z["arms"]), list(z["fields"])
cs = json.loads((RUN / "cells.json").read_text())
f, ai = {k: i for i, k in enumerate(fields)}, {k: i for i, k in enumerate(arms)}
rows = []
for i, c in enumerate(cs):
    J = X[i, :, :, f["J"]].mean(0)
    jn, jw = J[ai["never"]], J[ai["wald_cut"]]
    R = 10 + c["h"]
    r = {"h": c["h"], "r": c["r"], "x": c["x"], "fb": c["feedback"], "gain": (jn - jw) / jn}
    for arm in ("paced", "detpaced"):
        r[f"{arm}_ret"] = (jn - J[ai[arm]]) / (jn - jw) if jn - jw > 0 else np.nan
        r[f"{arm}_over"] = int((X[i, :, ai[arm], f["sup_harm"]] > R + 1e-9).sum())
    r["runs"] = X.shape[1]
    rows.append(r)
G = [r for r in rows if r["gain"] >= 0.05 and r["x"] < 0.5]
diff = [r["paced_ret"] - r["detpaced_ret"] for r in G]
med, cell_ci, grp_ci, ng = intervals(diff, [(r["r"], r["h"]) for r in G])
strata = {}
for fb in ("fixed", "dropout30", "dropout_adverse60"):
    for h in (14, 50, 100):
        s = [r for r in G if r["fb"] == fb and r["h"] == h]
        if s:
            strata[f"{fb}|{h}"] = {"n": len(s), "paced": float(np.median([r["paced_ret"] for r in s])), "reserve": float(np.median([r["detpaced_ret"] for r in s])),
                                   "diff": float(np.median([r["paced_ret"] - r["detpaced_ret"] for r in s]))}  # fmt: skip
ge = {("fixed", 14), ("fixed", 50), ("dropout30", 50), ("dropout30", 100), ("dropout_adverse60", 14), ("dropout_adverse60", 50), ("dropout_adverse60", 100)}
tested = {k: v for k, v in strata.items() if v["n"] >= 5}
R2 = {k: (v["diff"] >= 0.10) == ((k.split("|")[0], int(k.split("|")[1])) in ge) for k, v in tested.items()}
over_p = [r["paced_over"] / r["runs"] for r in rows]
out = {"n_gainful_lt05": len(G), "median_diff": med, "cell_ci": cell_ci, "grouped_ci": grp_ci, "n_groups": ng,
       "share_paced_ge_reserve": float(np.mean([d >= 0 for d in diff])),
       "paced_median": float(np.median([r["paced_ret"] for r in G])), "reserve_median": float(np.median([r["detpaced_ret"] for r in G])),
       "R1_lower_bound_above_zero": bool(grp_ci[0] > 0), "strata": strata, "R2_by_stratum": R2, "R2_all": bool(all(R2.values())),
       "reserve_runs_above_R": int(sum(r["detpaced_over"] for r in rows)), "paced_max_cell_exceed_rate": float(max(over_p)),
       "R3_safety": bool(sum(r["detpaced_over"] for r in rows) == 0 and max(over_p) <= 0.05), "runs_per_arm": int(X.shape[0] * X.shape[1])}
print(json.dumps({k: v for k, v in out.items() if k != "strata"}, indent=1))
for k, v in strata.items():
    print(f"{k:22s} n={v['n']:3d} paced {100 * v['paced']:4.0f}% reserve {100 * v['reserve']:4.0f}% diff {100 * v['diff']:+4.0f}")
if not a.no_write and Path(a.runs) == DEFAULT_RUNS:
    (ROOT / "study/results/riskbudget/reserve_replication.json").write_text(json.dumps(out, indent=1))
    pc = lambda v: f"{100 * v:.0f}"  # noqa: E731
    M = {"RpN": str(len(G)), "RpPaced": pc(out["paced_median"]), "RpDet": pc(out["reserve_median"]), "RpDiff": pc(med), "RpGLo": pc(grp_ci[0]), "RpGHi": pc(grp_ci[1]),
         "RpNGroups": str(ng), "RpShare": pc(out["share_paced_ge_reserve"]), "RpOver": str(out["reserve_runs_above_R"]), "RpPacedMax": f"{out['paced_max_cell_exceed_rate']:.2f}".lstrip("0"), "RpRuns": f"{out['runs_per_arm']:,}".replace(",", "{,}")}
    (ROOT / "paper/manuscript/tables/replication_macros.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in M.items()))
