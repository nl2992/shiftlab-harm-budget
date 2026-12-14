"""Analysis of FX1 (configs/tmlr_extension/factorial_FX1.json): F1-F5, selector v1 vs v2, (x, eta) map.
Output: results/riskbudget/factorial_summary.json
"""
import json

import numpy as np
from scipy.stats import spearmanr

from shiftlab.paper3.riskbudget.harness import ROOT

RUN = ROOT / "outputs/paper3/riskbudget/tmlr_extension/factorial"
OUT = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/factorial_summary.json"
SEL = json.loads((ROOT / "configs/tmlr_extension/selector_v2.json").read_text())
rng = np.random.default_rng(5313999000)


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    w = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [c - w, c + w]


def main():
    z = np.load(RUN / "runs.npz", allow_pickle=True)
    X, arms, fields = z["X"], list(z["arms"]), list(z["fields"])
    cs = json.loads((RUN / "cells.json").read_text())
    f = {k: i for i, k in enumerate(fields)}
    a = {k: i for i, k in enumerate(arms)}
    rows = []
    for i, c in enumerate(cs):
        J = X[i, :, :, f["J"]].mean(0)
        jn = J[a["never"]]
        R = 10 + c["h"]
        r = {**{k: c[k] for k in ("id", "r", "d", "h", "x", "feedback", "path")}, "eta": float(X[i, :, 0, f["eta"]].mean()),
             "wald_gain": float((jn - J[a["wald_cut"]]) / jn)}  # fmt: skip
        for arm in ("wald_cut", "full", "paced", "detpaced"):
            r[f"{arm}_normJ"] = float(J[a[arm]] / jn)
            r[f"{arm}_over"] = int((X[i, :, a[arm], f["sup_harm"]] > R + 1e-9).sum())
            r[f"{arm}_ret"] = float((jn - J[a[arm]]) / (jn - J[a["wald_cut"]])) if jn > J[a["wald_cut"]] else None
        r["gainful"] = r["wald_gain"] >= 0.05
        for v, emin in (("v1", None), ("v2", SEL["eta_min"])):
            pick = "paced" if (c["x"] <= 0.5 and (emin is None or r["eta"] >= emin)) else "full"
            r[f"sel_{v}"], r[f"sel_{v}_normJ"] = pick, r[f"{pick}_normJ"]
        rows.append(r)
    out = {"n_cells": len(rows), "n_runs_per_arm": int(X.shape[0] * X.shape[1])}
    fx = [r for r in rows if r["feedback"] == "fixed" and r["gainful"]]
    out["n_gainful_fixed"] = len(fx)
    for arm in ("paced", "full"):
        x = np.array([r["x"] for r in fx])
        L = np.array([1 - r[f"{arm}_ret"] for r in fx])
        rho = spearmanr(x, L).statistic
        bs = []
        for _ in range(5000):
            j = rng.integers(0, len(fx), len(fx))
            bs.append(spearmanr(x[j], L[j]).statistic)
        ret = 1 - L
        lo, hi = ret[x < 0.5], ret[x >= 1]
        X1 = np.c_[np.ones(len(x)), np.log(x)]
        X2 = np.c_[X1, np.log([r["r"] for r in fx]), np.log([r["d"] for r in fx])]
        r2 = lambda M: 1 - np.sum((L - M @ np.linalg.lstsq(M, L, rcond=None)[0]) ** 2) / np.sum((L - L.mean()) ** 2)  # noqa: E731
        out[f"F_{arm}"] = {"spearman_x_L": float(rho), "ci95": [float(np.nanquantile(bs, .025)), float(np.nanquantile(bs, .975))],
                           "median_ret_x_lt_05": float(np.median(lo)), "n_lt_05": int(len(lo)),
                           "median_ret_x_ge_1": float(np.median(hi)) if len(hi) else None, "n_ge_1": int(len(hi)),
                           "median_ret_05_1": float(np.median(ret[(x >= .5) & (x < 1)])),
                           "R2_logx": float(r2(X1)), "R2_logx_logr_logd": float(r2(X2))}  # fmt: skip
    # F4: paced-minus-full difference vs eta across feedback at matched (r, d, h, path)
    key = lambda r: (r["r"], r["d"], r["h"], r["path"])  # noqa: E731
    diff, eta = [], []
    for r in rows:
        diff.append(r["paced_normJ"] - r["full_normJ"])
        eta.append(r["eta"])
    out["F4"] = {"spearman_eta_paced_minus_full": float(spearmanr(eta, diff).statistic) * -1,
                 "note": "sign flipped: positive means the paced arm's extra cost grows as eta falls"}
    by_fb = {}
    for fb in ("fixed", "dropout30", "dropout_adverse60"):
        rr = [r for r in rows if r["feedback"] == fb]
        g = [r for r in rr if r["gainful"]]
        by_fb[fb] = {"eta": float(np.mean([r["eta"] for r in rr])), "n_gainful": len(g),
                     **{f"{arm}_normJ": float(np.mean([r[f"{arm}_normJ"] for r in rr])) for arm in ("wald_cut", "full", "paced", "detpaced")},
                     **{f"{arm}_ret_med_gainful": float(np.median([r[f"{arm}_ret"] for r in g])) if g else None for arm in ("full", "paced", "detpaced")}}  # fmt: skip
    out["by_feedback"] = by_fb
    # F5 safety
    n = X.shape[1]
    out["F5"] = {"full_over": int(sum(r["full_over"] for r in rows)), "detpaced_over": int(sum(r["detpaced_over"] for r in rows)),
                 "paced_over": int(sum(r["paced_over"] for r in rows)), "paced_cells_with_over": int(sum(r["paced_over"] > 0 for r in rows)),
                 "paced_max_rate": max(r["paced_over"] for r in rows) / n,
                 "paced_max_wilson_lo": float(max(wilson(r["paced_over"], n)[0] for r in rows)),
                 "wald_over": int(sum(r["wald_cut_over"] for r in rows)), "wald_cells_with_over": int(sum(r["wald_cut_over"] > 0 for r in rows)),
                 "runs_per_cell": n}  # fmt: skip
    # selector
    best = [min(r["full_normJ"], r["paced_normJ"]) for r in rows]
    out["selector"] = {"eta_min": SEL["eta_min"],
                       **{v: {"mean_normJ": float(np.mean([r[f"sel_{v}_normJ"] for r in rows])),
                              "share_cheaper_arm": float(np.mean([r[f"sel_{v}_normJ"] <= b + 1e-12 for r, b in zip(rows, best)])),
                              "by_feedback": {fb: float(np.mean([r[f"sel_{v}_normJ"] for r in rows if r["feedback"] == fb])) for fb in by_fb}}
                          for v in ("v1", "v2")},
                       "full_mean_normJ": float(np.mean([r["full_normJ"] for r in rows])), "paced_mean_normJ": float(np.mean([r["paced_normJ"] for r in rows])),
                       "oracle_mean_normJ": float(np.mean(best))}  # fmt: skip
    # (x, eta) map over gainful cells: median paced retention in bins
    grid = {}
    for xb, (xl, xh) in {"x<.5": (0, .5), ".5<=x<1": (.5, 1), "x>=1": (1, 1e9)}.items():
        for eb, (el, eh) in {"eta>=.8": (.8, 2), "eta<.8": (0, .8)}.items():
            g = [r for r in rows if r["gainful"] and xl <= r["x"] < xh and el <= r["eta"] < eh]
            grid[f"{xb}|{eb}"] = {"n": len(g), **{f"{arm}_ret_med": float(np.median([r[f"{arm}_ret"] for r in g])) if g else None for arm in ("full", "paced")}}
    out["map"] = grid
    out["cells"] = rows
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "cells"}, indent=1))


if __name__ == "__main__":
    main()
