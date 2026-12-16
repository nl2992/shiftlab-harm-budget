"""K6 analysis of the gain-rate study GR1 (configs/tmlr_extension/gain_rate_GR1.json).

Writes results/riskbudget/gain_rate_summary.json, paper/f3_tmlr/GAIN_RATE_REPORT.md and paper/f3_tmlr/tables/gain_rate_macros.tex.
    .venv/bin/python scripts/paper3/riskbudget/analyze_gain_rate.py
"""
import json
from math import log, sqrt
from pathlib import Path

import numpy as np
from scipy.stats import rankdata, spearmanr

ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "outputs/paper3/riskbudget/tmlr_extension/gain_rate"
RES = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"
Z = np.load(D / "runs.npz")
X, FIELDS, ARMS = Z["X"], list(Z["fields"]), list(Z["arms"])
cells = json.loads((D / "cells.json").read_text())
fi = {f: i for i, f in enumerate(FIELDS)}
ai = {a: i for i, a in enumerate(ARMS)}
rng0 = np.random.default_rng(5319000000 + 100)
n_seed = X.shape[1]

mu = np.array([c["mu"] for c in cells])
xr = np.array([c["x"] for c in cells])
eta = np.nanmean(X[:, :, ai["never"], fi["eta"]], axis=1)
h = np.array([c["h"] for c in cells], float)
d = np.array([c["d"] for c in cells], float)
trip = np.array([f"{c['r']:g}_{c['d']}_{c['h']}" for c in cells])
fb = np.array([c["feedback"] for c in cells])
J = lambda a: np.nanmean(X[:, :, ai[a], fi["J"]], axis=1)  # noqa: E731
Jn, Jw = J("never"), J("wald_cut")
gain = (Jn - Jw) / Jn
ARM = "paced"
ret = (Jn - J(ARM)) / np.where(Jn - Jw > 0, Jn - Jw, np.nan)
L = 1 - ret
ratio = {a: J(a) / Jn for a in ("wald_cut", "full", "paced", "detpaced")}


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n) - z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)
    return c


def design(model, idx, mu_vec):
    cols = [np.ones(len(idx))]
    lx, lh = np.log(xr[idx]), np.log(1 / h[idx])
    if model == "M1":
        cols += [lh]
    elif model in ("M2", "M3", "M4"):
        cols += [lx]
    if model in ("M3", "M4"):
        cols += [eta[idx]]
    if model == "M4":
        cols += [mu_vec[idx]]
    return np.column_stack(cols)


def loto(sel, model, mu_vec, groups):
    """Leave-one-group-out held-out absolute errors on the cells in ``sel`` (boolean mask), by cell."""
    idx = np.flatnonzero(sel)
    err = np.full(len(cells), np.nan)
    for g in np.unique(groups[idx]):
        te = idx[groups[idx] == g]
        tr = idx[groups[idx] != g]
        if model == "M0":
            pred = np.full(len(te), np.median(L[tr]))
        else:
            b = np.linalg.lstsq(design(model, tr, mu_vec), L[tr], rcond=None)[0]
            pred = design(model, te, mu_vec) @ b
        err[te] = np.abs(L[te] - pred)
    return err


def boot_ratio(errA, errB, groups, sel, B=5000, seed=1):
    r = np.random.default_rng(seed)
    gs = np.unique(groups[sel])
    out = []
    for _ in range(B):
        pick = r.choice(gs, len(gs))
        a = np.concatenate([errA[sel & (groups == g)] for g in pick])
        b = np.concatenate([errB[sel & (groups == g)] for g in pick])
        out.append(1 - np.nanmean(b) / np.nanmean(a))
    return np.percentile(out, [2.5, 97.5])


def partial_spearman(a, b, c):
    ra, rb, rc = rankdata(a), rankdata(b), rankdata(c)
    res = lambda y: y - np.polyval(np.polyfit(rc, y, 1), rc)  # noqa: E731
    return spearmanr(res(ra), res(rb))[0]


def boot_stat(fn, groups, sel, B=2000, seed=2):
    r = np.random.default_rng(seed)
    gs = np.unique(groups[sel])
    vals = []
    for _ in range(B):
        pick = r.choice(gs, len(gs))
        ix = np.concatenate([np.flatnonzero(sel & (groups == g)) for g in pick])
        try:
            vals.append(fn(ix))
        except Exception:
            pass
    return np.percentile(vals, [2.5, 97.5])


out = {"models": {}}
for thr, label in ((0.05, "primary"), (0.01, "gain>=1%"), (0.10, "gain>=10%"), (1e-12, "all positive")):
    sel = (gain >= thr) & np.isfinite(L)
    if label == "all positive":
        Lc = np.clip(L, -1, 3)
        L_save = L.copy()
        L = Lc
    res = {"n_cells": int(sel.sum())}
    for model in ("M0", "M1", "M2", "M3", "M4"):
        e = loto(sel, model, mu, trip)
        res[model] = float(np.nanmean(e[sel]))
        res[f"_err_{model}"] = e
    # deployable estimates: mu_hat from an independent sample of m labelled disagreements per cell
    for m in (20, 50, 200):
        accs = []
        for rep in range(50):
            muh = np.array([2 * rng0.binomial(m, c["p"]) / m - 1 for c in cells])
            e = loto(sel, "M4", muh, trip)
            accs.append(np.nanmean(e[sel]))
        res[f"M4hat_{m}"] = float(np.mean(accs))
    res["rel_M4_vs_M3"] = 1 - res["M4"] / res["M3"]
    res["rel_M3_vs_M2"] = 1 - res["M3"] / res["M2"]
    res["rel_M2_vs_M1"] = 1 - res["M2"] / res["M1"]
    lo, hi = boot_ratio(res["_err_M3"], res["_err_M4"], trip, sel)
    res["rel_M4_vs_M3_ci"] = [float(lo), float(hi)]
    res["g4_share"] = float((res["M3"] - res["M4hat_50"]) / (res["M3"] - res["M4"])) if res["M3"] > res["M4"] else float("nan")
    for k in [k for k in res if k.startswith("_err_")]:
        del res[k]
    out["models"][label] = res
    if label == "all positive":
        L = L_save

sel = (gain >= 0.05) & np.isfinite(L)
g2 = float(partial_spearman(mu[sel], L[sel], np.log(xr[sel])))
g2ci = boot_stat(lambda ix: partial_spearman(mu[ix], L[ix], np.log(xr[ix])), trip, sel)
out["G2"] = dict(partial_spearman=g2, ci=[float(g2ci[0]), float(g2ci[1])], n=int(sel.sum()))
g3 = {}
for lv in sorted(set(mu[mu >= 0.1])):
    s = sel & (fb == "fixed") & (mu == lv)
    g3[f"{lv:g}"] = dict(n=int(s.sum()), spearman=float(spearmanr(xr[s], L[s])[0]) if s.sum() > 3 else None)
out["G3"] = g3
# safety
viol = {a: int(np.nansum(X[:, :, ai[a], fi["sup_harm"]] > np.array([2 * 5.0 + c["h"] for c in cells])[:, None] + 1e-9)) for a in ("full", "paced", "detpaced")}
pr = np.array([[np.nanmean(X[i, :, ai["paced"], fi["sup_harm"]] > 10.0 + cells[i]["h"] + 1e-9)] for i in range(len(cells))]).ravel()
out["G5"] = dict(runs_above_R=viol, paced_max_cell_rate=float(pr.max()), paced_cells_wilson_lo_ge_05=int(sum(wilson(int(r * n_seed), n_seed) >= 0.05 for r in pr)), runs_per_arm=int(len(cells) * n_seed))
# G6 ruin bound
g6 = []
for i, c in enumerate(cells):
    if c["feedback"] == "fixed" and c["mu"] > 0 and c["h"] > c["d"]:
        obs = float(np.nanmean(X[i, :, ai["paced"], fi["n_rollbacks"]] > 0))
        g6.append(dict(cell=c["id"], mu=c["mu"], h=c["h"], d=c["d"], observed=obs, bound=float(np.exp(-2 * c["mu"] * (c["h"] - c["d"])))))
out["G6"] = dict(n=len(g6), n_above_bound=int(sum(r["observed"] > r["bound"] + 1e-12 for r in g6)), rows=g6)
# grid summaries for the figure and the report
gl = sorted(set(mu))
xs = sorted(set(c["x_nominal"] for c in cells))
grid = {}
for f in ("fixed", "dropout30", "dropout_adverse60"):
    grid[f] = {}
    for m_ in gl:
        for x_ in xs:
            s = (fb == f) & (mu == m_) & np.array([c["x_nominal"] == x_ for c in cells])
            gm = s & (gain >= 0.05) & np.isfinite(ret)
            grid[f][f"{m_:g}|{x_:g}"] = dict(n=int(s.sum()), ratio_paced=float(np.nanmedian(ratio["paced"][s])), ratio_wald=float(np.nanmedian(ratio["wald_cut"][s])),
                                             ratio_det=float(np.nanmedian(ratio["detpaced"][s])), ret_paced=float(np.nanmedian(ret[gm])) if gm.sum() else None, n_gainful=int(gm.sum()),
                                             promo=float(np.nanmedian(np.nanmean(X[:, :, ai["paced"], fi["n_promotions"]][s] > 0, axis=1))),
                                             rollback=float(np.nanmedian(np.nanmean(X[:, :, ai["paced"], fi["n_rollbacks"]][s] > 0, axis=1))),
                                             exposed=float(np.nanmedian(np.nanmean(X[:, :, ai["paced"], fi["exposed_dis_first_spell"]][s], axis=1))),
                                             labels=float(np.nanmedian(np.nanmean(X[:, :, ai["paced"], fi["n_queries"]][s], axis=1))),
                                             maxharm=float(np.nanmedian(np.nanmax(X[:, :, ai["paced"], fi["sup_harm"]][s], axis=1))))
out["grid"], out["gain_levels"], out["x_levels"] = grid, gl, xs
out["n_gainful_primary"] = int(sel.sum())
(RES / "gain_rate_summary.json").write_text(json.dumps(out, default=float))
print(json.dumps({k: out[k] for k in ("G2", "G3", "G5")}, default=float))
print({k: {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items() if not isinstance(vv, list)} for k, v in out["models"].items()})
print("G6", out["G6"]["n"], out["G6"]["n_above_bound"])
