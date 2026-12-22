"""Analyse Stage 5 (run_regime_confirmation.py) against the registered hypotheses H1-H5 + safety.

    .venv/bin/python scripts/harmbudget/riskbudget/analyze_regime.py
Writes outputs/harmbudget/riskbudget/tmlr_extension/regime/{summary.json,scenario_table.csv}.
"""

import csv
import json

import numpy as np
from scipy.stats import spearmanr

from shiftlab.harmbudget.riskbudget.harness import ROOT

D = ROOT / "outputs" / "harmbudget" / "riskbudget" / "tmlr_extension" / "regime"
RHO_PRIOR, TAU_X = 0.118225, 0.5


def wilson_hi(k, n, z=1.96):
    """Upper 95% Wilson bound (post hoc diagnostic, review of 2026-12-13); the registered check used the lower bound."""
    if n == 0:
        return 1.0
    p = k / n
    den = 1 + z * z / n
    return (p + z * z / (2 * n) + z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / den


def wilson_lo(k, n, z=1.96):
    if n == 0:
        return 0.0
    p = k / n
    den = 1 + z * z / n
    return (p + z * z / (2 * n) - z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / den


def main():
    z = np.load(D / "runs.npz", allow_pickle=True)
    X, arms, fields = z["X"], list(z["arms"]), list(z["fields"])
    scs = json.loads((D / "scenarios.json").read_text())
    fi = {f: i for i, f in enumerate(fields)}
    ai = {a: i for i, a in enumerate(arms)}
    rows = []
    for s, sc in enumerate(scs):
        R = 2 * sc["k"] + sc["h"]
        J = X[s, :, :, fi["J"]].mean(0)
        sel = "paced" if RHO_PRIOR * sc["d"] / sc["h"] <= TAU_X else "full"
        Jn, Jw = J[ai["never"]], J[ai["wald_cut"]]
        gain = Jn - Jw
        r = {**{k: sc[k] for k in ("id", "exp", "x", "h", "path", "B", "k", "d", "feedback")}, "selector_pick": sel,
             "gainful": bool(gain >= 0.05 * Jn), "wald_gain_frac": float(gain / Jn)}  # fmt: skip
        for a in ("full", "paced", "wald_cut"):
            j = J[ai[a]]
            r[f"{a}_normJ"] = float(j / Jn)
            r[f"{a}_ret"] = float((Jn - j) / gain) if r["gainful"] else None
            r[f"{a}_labels"] = float(X[s, :, ai[a], fi["n_queries"]].mean())
            r[f"{a}_deployed"] = float(X[s, :, ai[a], fi["frac_time_deployed"]].mean())
            sup = X[s, :, ai[a], fi["sup_harm"]]
            r[f"{a}_n_over"] = int((sup > R + 1e-9).sum())
            r[f"{a}_n_runs"] = int(sup.size)
            if a != "wald_cut":
                r[f"{a}_forced_rb"] = float(np.nanmean(X[s, :, ai[a], fi["n_forced_rollbacks"]]))
        r["selector_ret"] = r[f"{sel}_ret"]
        r["selector_normJ"] = r[f"{sel}_normJ"]
        rows.append(r)
    with open(D / "scenario_table.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    S = {}
    e1 = [r for r in rows if r["exp"] == "E1" and r["gainful"]]
    for a in ("paced", "full", "selector"):
        xs, rs = [r["x"] for r in e1], [r[f"{a}_ret"] for r in e1]
        rho = spearmanr(xs, rs)[0]
        lo = [r[f"{a}_ret"] for r in e1 if r["x"] < 0.5]
        hi = [r[f"{a}_ret"] for r in e1 if r["x"] >= 0.5]
        S[f"E1_{a}"] = {"n_gainful": len(e1), "spearman_x_ret": float(rho), "median_ret_x_lt_0.5": float(np.median(lo)), "median_ret_x_ge_0.5": float(np.median(hi)),
                        "diff": float(np.median(lo) - np.median(hi)),
                        "by_x": {str(x): float(np.median([r[f"{a}_ret"] for r in e1 if r["x"] == x])) for x in sorted({r["x"] for r in e1})}}  # fmt: skip
    S["H1"] = {"stat": S["E1_paced"]["spearman_x_ret"], "threshold": -0.4, "supported": S["E1_paced"]["spearman_x_ret"] <= -0.4}
    S["H2"] = {"stat": S["E1_paced"]["diff"], "threshold": 0.15, "supported": S["E1_paced"]["diff"] >= 0.15}

    def penalty(a, x, h, p):
        get = {r["B"]: r for r in rows if r["exp"] == "E2" and r["x"] == x and r["h"] == h and r["path"] == p}
        if not (get[1000]["gainful"] and get[100]["gainful"]):
            return None
        return get[1000][f"{a}_ret"] - get[100][f"{a}_ret"]

    e2 = json.loads((ROOT / "configs/tmlr_extension/regime_experiments.json").read_text())["experiments"]["E2"]
    pen = {a: {(x, h, p): penalty(a, x, h, p) for x in e2["x"] for h in e2["h"] for p in e2["paths"]} for a in ("paced", "full")}
    lo_x = [v for (x, _, _), v in pen["paced"].items() if x == 0.25 and v is not None]
    hi_x = [v for (x, _, _), v in pen["paced"].items() if x == 2.0 and v is not None]
    d3 = float(np.median(hi_x) - np.median(lo_x)) if lo_x and hi_x else None
    S["H3"] = {"median_penalty_x0.25": float(np.median(lo_x)) if lo_x else None, "median_penalty_x2": float(np.median(hi_x)) if hi_x else None,
               "abs_diff": None if d3 is None else abs(d3), "threshold": 0.10, "supported": d3 is not None and abs(d3) >= 0.10,
               "n": [len(lo_x), len(hi_x)], "penalties_paced": {str(k): v for k, v in pen["paced"].items()}}  # fmt: skip
    dd = [pen["full"][k] - pen["paced"][k] for k in pen["full"] if pen["full"][k] is not None and pen["paced"][k] is not None]
    S["H5"] = {"median_full_minus_paced_penalty": float(np.median(dd)) if dd else None, "n": len(dd), "threshold": 0.05,
               "supported": bool(dd) and float(np.median(dd)) >= 0.05, "penalties_full": {str(k): v for k, v in pen["full"].items()}}  # fmt: skip
    e3 = json.loads((ROOT / "configs/tmlr_extension/regime_experiments.json").read_text())["experiments"]["E3"]
    rhos = []
    for x in e3["x"]:
        for h in e3["h"]:
            for p in e3["paths"]:
                g = sorted((r["k"], r["full_deployed"]) for r in rows if r["exp"] == "E3" and r["x"] == x and r["h"] == h and r["path"] == p)
                rhos.append(spearmanr([a for a, _ in g], [b for _, b in g])[0])
    rhos_ok = [v for v in rhos if not np.isnan(v)]
    S["H4"] = {"median_spearman_k_deployed": float(np.median(rhos_ok)) if rhos_ok else None, "n": len(rhos_ok), "n_nan_constant": len(rhos) - len(rhos_ok),
               "threshold": -0.4, "supported": bool(rhos_ok) and float(np.median(rhos_ok)) <= -0.4}  # fmt: skip
    saf = {}
    for a in ("full", "paced", "wald_cut"):
        over = [r[f"{a}_n_over"] for r in rows]
        n = rows[0][f"{a}_n_runs"]
        saf[a] = {"total_over": int(sum(over)), "runs": n * len(rows), "scenarios_with_over": int(sum(o > 0 for o in over)),
                  "max_rate": max(over) / n, "max_wilson_lo": max(wilson_lo(o, n) for o in over), "max_wilson_hi": max(wilson_hi(o, n) for o in over), "runs_per_scenario": n}  # fmt: skip
    S["safety"] = {**saf, "full_zero": bool(saf["full"]["total_over"] == 0), "paced_consistent": bool(saf["paced"]["max_wilson_lo"] <= 0.05),
                   "paced_upper_bound_ok": bool(saf["paced"]["max_wilson_hi"] <= 0.05)}
    e4 = {}
    for r in rows:
        if r["exp"] == "E4":
            e4.setdefault(r["feedback"], []).append(r)
    S["E4"] = {fb: {"paced_normJ": float(np.mean([r["paced_normJ"] for r in rs])), "full_normJ": float(np.mean([r["full_normJ"] for r in rs])),
                    "wald_normJ": float(np.mean([r["wald_cut_normJ"] for r in rs])), "wald_over": int(sum(r["wald_cut_n_over"] for r in rs)),
                    "paced_over": int(sum(r["paced_n_over"] for r in rs)), "full_over": int(sum(r["full_n_over"] for r in rs)),
                    "runs": int(sum(r["paced_n_runs"] for r in rs)),
                    "paced_ret_median": float(np.median([r["paced_ret"] for r in rs if r["gainful"]])) if any(r["gainful"] for r in rs) else None}
               for fb, rs in e4.items()}  # fmt: skip
    (D / "summary.json").write_text(json.dumps(S, indent=1, default=float))
    print(json.dumps({k: v for k, v in S.items() if k not in ("H3", "H5")}, indent=1, default=float))
    print("H3", {k: v for k, v in S["H3"].items() if k != "penalties_paced"})
    print("H5", {k: v for k, v in S["H5"].items() if k != "penalties_full"})


if __name__ == "__main__":
    main()
