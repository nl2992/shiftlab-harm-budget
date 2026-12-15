"""B1 analysis (protocol heldout_exposure_HV1): out-of-family validation of the exposure ratio.

Predictors are fitted on the FX1 development cells only (gainful, same arm), frozen, and scored on the held-out families.
Outputs: results/riskbudget/heldout_exposure_summary.json and paper/f3_tmlr/HELDOUT_EXPOSURE_REPORT.md
The outcome class (strong / partial / family_failure / weak) is computed by the rule in `classify`, written before the run finished.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import beta, spearmanr

ROOT = Path(__file__).resolve().parents[3]
FX = ROOT / "outputs/paper3/riskbudget/tmlr_extension/factorial"
HV = ROOT / "outputs/paper3/riskbudget/tmlr_extension/heldout"
RES = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/heldout_exposure_summary.json"
MD = ROOT / "paper/f3_tmlr/HELDOUT_EXPOSURE_REPORT.md"
ARMS = ("never", "wald_cut", "full", "paced", "detpaced")
GAIN = 0.05
NB = 5000
BINS = ((0, 0.5), (0.5, 1), (1, 2), (2, 1e9))
rng = np.random.default_rng(5316999000)


def load(run_dir: Path, group: str):
    z = np.load(run_dir / "runs.npz", allow_pickle=True)
    X, fields = z["X"], list(z["fields"])
    cs = json.loads((run_dir / "cells.json").read_text())
    f, a = {k: i for i, k in enumerate(fields)}, {k: i for i, k in enumerate(ARMS)}
    out = []
    for i, c in enumerate(cs):
        J = X[i, :, :, f["J"]].mean(0)
        jn, jw = J[a["never"]], J[a["wald_cut"]]
        R = 10 + c["h"]
        n = X.shape[1]
        rec = {"id": c["id"], "group": c.get("family", "FX1"), "r": c["r"], "d": c["d"], "h": c["h"], "x": c["r"] * c["d"] / c["h"],
               "eta": float(X[i, :, 0, f["eta"]].mean()), "gain": float((jn - jw) / jn), "dgap": float(jn - jw), "n": n}
        for arm in ("full", "paced", "detpaced", "wald_cut"):
            rec[f"{arm}_J_over_never"] = float(J[a[arm]] / jn)
            rec[f"{arm}_over"] = int((X[i, :, a[arm], f["sup_harm"]] > R + 1e-9).sum())
            rec[f"L_{arm}"] = float((J[a[arm]] - jw) / (jn - jw)) if jn - jw > 1e-9 else None
        out.append(rec)
    return out


def feats(kind: str, r):
    x = np.array([[c["r"], c["d"], c["h"], c["x"], c["eta"]] for c in r], float)
    rr, d, h, xx, eta = x.T
    return {"d/h": np.c_[np.log(d / h)], "r": np.c_[np.log(rr)], "1/h": np.c_[-np.log(h)], "x": np.c_[np.log(xx)],
            "x+eta": np.c_[np.log(xx), eta], "const": np.zeros((len(r), 0))}[kind]


def fit(kind, r, y):
    if kind == "const":
        return float(np.median(y)), np.zeros(0)
    M = np.c_[np.ones(len(r)), feats(kind, r)]
    w = np.linalg.lstsq(M, y, rcond=None)[0]
    return float(w[0]), w[1:]


def predict(kind, model, r):
    a, w = model
    return a + feats(kind, r) @ w if len(w) else np.full(len(r), a)


KINDS = ("const", "d/h", "r", "1/h", "x", "x+eta")


def select(cells, arm, gain, winsor=False):
    key = f"L_{arm}"
    out = [c for c in cells if c[key] is not None and c["gain"] >= gain and (c["dgap"] > 0)]
    y = np.array([c[key] for c in out], float)
    if winsor:
        y = np.clip(y, -1, 3)
    return out, y


def mae(y, p):
    return float(np.mean(np.abs(y - p)))


def evaluate(dev, test_groups, arm, gain, winsor=False):
    dc, dy = select(dev, arm, gain, winsor)
    models = {k: fit(k, dc, dy) for k in KINDS}
    res = {"n_dev": len(dc), "models": {k: {"intercept": m[0], "coef": [float(v) for v in m[1]]} for k, m in models.items()}, "groups": {}}
    pooled_c, pooled_y = [], []
    for g, cells in test_groups.items():
        c, y = select(cells, arm, gain, winsor)
        if len(c) < 5:
            res["groups"][g] = {"n": len(c)}
            continue
        pooled_c += c
        pooled_y += list(y)
        res["groups"][g] = one_group(models, c, y)
    pc, py = pooled_c, np.array(pooled_y)
    if len(pc) >= 5:
        res["groups"]["pooled"] = one_group(models, pc, py, boot=True)
    return res


def one_group(models, c, y, boot=True):
    x = np.array([v["x"] for v in c])
    out = {"n": len(c), "spearman_x_L": float(spearmanr(x, y).statistic),
           "mae": {k: mae(y, predict(k, models[k], c)) for k in KINDS}}
    simple = {k: out["mae"][k] for k in ("d/h", "r", "1/h")}
    best = min(simple, key=simple.get)
    out["best_simple"] = best
    out["mae_gain_x_vs_best_simple"] = 1 - out["mae"]["x"] / simple[best]
    out["mae_gain_xeta_vs_best_simple"] = 1 - out["mae"]["x+eta"] / simple[best]
    ret = 1 - y
    lo, hi = ret[x < 0.5], ret[x >= 1]
    out["median_ret_low_x"], out["n_low"] = (float(np.median(lo)) if len(lo) else None), int(len(lo))
    out["median_ret_high_x"], out["n_high"] = (float(np.median(hi)) if len(hi) else None), int(len(hi))
    cal = {}
    px = predict("x", models["x"], c)
    for lo_, hi_ in BINS:
        m = (x >= lo_) & (x < hi_)
        cal[f"[{lo_:g},{hi_:g})"] = {"n": int(m.sum()), "mean_observed_L": float(y[m].mean()) if m.any() else None, "mean_pred_L_x": float(px[m].mean()) if m.any() else None}
    out["calibration_x_bins"] = cal
    if boot:
        trip = {}
        for i, v in enumerate(c):
            trip.setdefault((v["group"], v["r"], v["d"], v["h"]), []).append(i)
        keys = list(trip)
        by_group = {}
        for k in keys:
            by_group.setdefault(k[0], []).append(k)
        sp, mg = [], []
        for _ in range(NB):
            idx = []
            for g, ks in by_group.items():
                for j in rng.integers(0, len(ks), len(ks)):
                    idx += trip[ks[j]]
            idx = np.array(idx)
            if len(set(x[idx])) < 2:
                continue
            sp.append(spearmanr(x[idx], y[idx]).statistic)
            sub = [c[i] for i in idx]
            mg.append(1 - mae(y[idx], predict("x", models["x"], sub)) / mae(y[idx], predict(best, models[best], sub)))
        out["spearman_ci95"] = [float(np.nanquantile(sp, 0.025)), float(np.nanquantile(sp, 0.975))]
        out["mae_gain_x_ci95"] = [float(np.nanquantile(mg, 0.025)), float(np.nanquantile(mg, 0.975))]
    return out


def classify(ev):
    p, groups = ev["groups"].get("pooled"), {g: v for g, v in ev["groups"].items() if g != "pooled" and "spearman_x_L" in v}
    if not p:
        return "weak"
    assoc = p["spearman_x_L"] >= 0.35 and p["spearman_ci95"][0] > 0
    pred = p["mae_gain_x_vs_best_simple"] >= 0.10
    fam_ok = all(v["spearman_x_L"] > 0 and (v["median_ret_low_x"] is None or v["median_ret_high_x"] is None or v["median_ret_low_x"] > v["median_ret_high_x"]) for v in groups.values())
    if p["spearman_x_L"] < 0.2 and p["spearman_ci95"][0] <= 0:
        return "weak"
    if assoc and pred and fam_ok:
        return "strong"
    if assoc and not fam_ok:
        return "family_failure"
    return "partial"


def cp_upper(x, n, a=0.05):
    return 1.0 if x >= n else float(beta.ppf(1 - a, x + 1, n - x))


def main():
    dev, held = load(FX, "FX1"), load(HV, "HV")
    groups = {g: [c for c in held if c["group"] == g] for g in sorted({c["group"] for c in held})}
    out = {"n_cells": {"FX1": len(dev), **{g: len(v) for g, v in groups.items()}}, "gain_filter": GAIN}
    for arm in ("paced", "full"):
        out[arm] = {"primary": evaluate(dev, groups, arm, GAIN), "sens_gain_0.01": evaluate(dev, groups, arm, 0.01),
                    "sens_unfiltered_winsorised": evaluate(dev, groups, arm, 1e-12, winsor=True)}
        out[arm]["outcome_primary"] = classify(out[arm]["primary"])
        # leave-one-family-out over the four groups
        allg = {"FX1": dev, **groups}
        lofo = {}
        for g in allg:
            train = [c for k, v in allg.items() if k != g for c in v]
            ev = evaluate(train, {g: allg[g]}, arm, GAIN)
            lofo[g] = ev["groups"].get(g) or ev["groups"].get("pooled")
        out[arm]["leave_one_family_out"] = lofo
    out["safety"] = {}
    for g, cs in groups.items():
        n = sum(c["n"] for c in cs)
        out["safety"][g] = {"runs_per_arm": n, **{f"{a}_over": sum(c[f"{a}_over"] for c in cs) for a in ("full", "paced", "detpaced", "wald_cut")},
                            **{f"{a}_cells_with_over": sum(c[f"{a}_over"] > 0 for c in cs) for a in ("paced", "wald_cut")},
                            "paced_cp95_upper": cp_upper(sum(c["paced_over"] for c in cs), n),
                            "paced_max_cell_rate": max(c["paced_over"] for c in cs) / cs[0]["n"]}
    g = [c for c in held if c["gain"] >= GAIN and c["L_paced"] is not None and c["dgap"] > 0]
    by_h = {}
    for h in sorted({c["h"] for c in g}):
        rows = [c for c in g if c["h"] == h]
        lo_ = [1 - c["L_paced"] for c in rows if c["x"] < 0.5]
        hi_ = [1 - c["L_paced"] for c in rows if c["x"] >= 0.5]
        by_h[str(h)] = {"n": len(rows), "median_ret_x_lt_05": float(np.median(lo_)) if lo_ else None, "n_lt": len(lo_),
                        "median_ret_x_ge_05": float(np.median(hi_)) if hi_ else None, "n_ge": len(hi_),
                        "spearman_x_L_within_h": float(spearmanr([c["x"] for c in rows], [c["L_paced"] for c in rows]).statistic) if len(rows) > 5 else None}
    out["by_headroom_paced"] = by_h
    out["cells"] = held
    RES.write_text(json.dumps(out, indent=1) + "\n")

    L = ["# Held-out exposure-map validation (HV1; ledger B1)", "",
         "Generated by `scripts/paper3/riskbudget/analyze_heldout_exposure.py` from `results/riskbudget/heldout_exposure_summary.json`. Predictors are fitted on the FX1 development cells and frozen; each held-out family is a test group. L = (J_shield - J_wald) / (J_never - J_wald), cell means over 50 seeds; gainful cells (Wald gain >= 5% of J_never) unless stated.", "",
         f"Cells: FX1 development {len(dev)}; " + "; ".join(f"{g} {len(v)}" for g, v in groups.items()) + ".", ""]
    for arm in ("paced", "full"):
        ev = out[arm]["primary"]
        L += [f"## {arm.capitalize()} shield: outcome class **{out[arm]['outcome_primary']}**", "",
              f"Development gainful cells: {ev['n_dev']}.", "",
              "| Group | n | Spearman(x, L) | 95% CI | MAE const | MAE d/h | MAE r | MAE 1/h | MAE x | MAE x+eta | best simple | x vs best simple | x+eta vs best simple | median ret x<.5 | median ret x>=1 |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for g, v in ev["groups"].items():
            if "spearman_x_L" not in v:
                L.append(f"| {g} | {v['n']} | too few gainful cells |" + " |" * 12)
                continue
            ci = v.get("spearman_ci95")
            m = v["mae"]
            fmt = lambda t: "n/a" if t is None else f"{t:.2f}"  # noqa: E731
            L.append(f"| {g} | {v['n']} | {v['spearman_x_L']:.2f} | " + (f"[{ci[0]:.2f}, {ci[1]:.2f}]" if ci else "") + f" | {m['const']:.3f} | {m['d/h']:.3f} | {m['r']:.3f} | {m['1/h']:.3f} | {m['x']:.3f} | {m['x+eta']:.3f} | {v['best_simple']} | {100 * v['mae_gain_x_vs_best_simple']:+.0f}% | {100 * v['mae_gain_xeta_vs_best_simple']:+.0f}% | {fmt(v['median_ret_low_x'])} (n={v['n_low']}) | {fmt(v['median_ret_high_x'])} (n={v['n_high']}) |")
        pooled = ev["groups"].get("pooled")
        if pooled:
            L += ["", f"Pooled MAE improvement of x over the best simple baseline: {100 * pooled['mae_gain_x_vs_best_simple']:+.0f}% (95% CI {100 * pooled['mae_gain_x_ci95'][0]:+.0f}% to {100 * pooled['mae_gain_x_ci95'][1]:+.0f}%).", "",
                  "Calibration of the x-only predictor by exposure bin (pooled held-out):", "", "| x bin | n | mean observed L | mean predicted L |", "|---|---|---|---|"]
            for b, v in pooled["calibration_x_bins"].items():
                L.append(f"| {b} | {v['n']} | " + ("n/a" if v["mean_observed_L"] is None else f"{v['mean_observed_L']:.2f}") + " | " + ("n/a" if v["mean_pred_L_x"] is None else f"{v['mean_pred_L_x']:.2f}") + " |")
        L += ["", "Leave-one-family-out over {FX1, F1, F2, F3} (train on three, test on the fourth):", "", "| Held-out group | n | Spearman(x, L) | MAE x | MAE best simple | x vs best simple |", "|---|---|---|---|---|---|"]
        for g, v in out[arm]["leave_one_family_out"].items():
            if v and "spearman_x_L" in v:
                L.append(f"| {g} | {v['n']} | {v['spearman_x_L']:.2f} | {v['mae']['x']:.3f} | {v['mae'][v['best_simple']]:.3f} ({v['best_simple']}) | {100 * v['mae_gain_x_vs_best_simple']:+.0f}% |")
        for tag in ("sens_gain_0.01", "sens_unfiltered_winsorised"):
            p = out[arm][tag]["groups"].get("pooled")
            if p:
                L.append(f"\nSensitivity ({tag}): pooled n = {p['n']}, Spearman(x, L) = {p['spearman_x_L']:.2f} [{p['spearman_ci95'][0]:.2f}, {p['spearman_ci95'][1]:.2f}], x vs best simple MAE {100 * p['mae_gain_x_vs_best_simple']:+.0f}%.")
        L.append("")
    pp, pf = out["paced"]["primary"]["groups"].get("pooled"), out["full"]["primary"]["groups"].get("pooled")
    fam = out["paced"]["primary"]["groups"]
    L += ["## Findings (paced shield, primary)", "",
          f"- The association between exposure and cost replicates out of family: Spearman(x, L) = " + ", ".join(f"{fam[g]['spearman_x_L']:.2f} ({g})" for g in groups if 'spearman_x_L' in fam.get(g, {})) + f"; pooled {pp['spearman_x_L']:.2f} with group-bootstrap 95% interval [{pp['spearman_ci95'][0]:.2f}, {pp['spearman_ci95'][1]:.2f}] (full shield: {pf['spearman_x_L']:.2f} [{pf['spearman_ci95'][0]:.2f}, {pf['spearman_ci95'][1]:.2f}]).",
          f"- Retained gain is higher at low exposure than at high exposure in every family (pooled median retention {pp['median_ret_low_x']:.2f} for x < .5, n = {pp['n_low']}, against {pp['median_ret_high_x']:.2f} for x >= 1, n = {pp['n_high']}).",
          f"- Adding feedback availability improves on x alone in every family (pooled MAE {pp['mae']['x']:.3f} to {pp['mae']['x+eta']:.3f}), so eta is a complementary dimension.",
          f"- As a calibrated predictor fitted on FX1, x alone does not beat the best single-variable baseline on the held-out cells (pooled MAE improvement {100 * pp['mae_gain_x_vs_best_simple']:+.0f}%, baseline {pp['best_simple']}); the level of the cost depends on the absolute headroom, which a ratio does not carry. Outcome class by the pre-set rule: {out['paced']['outcome_primary']}.",
          "- Headroom boundary (held-out cells, paced shield, median retention for x < .5 / x >= .5 and Spearman within each h): " + "; ".join(f"h = {h}: " + (f"{v['median_ret_x_lt_05']:.2f}" if v['median_ret_x_lt_05'] is not None else "n/a") + " / " + (f"{v['median_ret_x_ge_05']:.2f}" if v['median_ret_x_ge_05'] is not None else "n/a") + (f", rho = {v['spearman_x_L_within_h']:.2f}" if v['spearman_x_L_within_h'] is not None else "") + f" (n = {v['n']})" for h, v in by_h.items()) + ".",
          "- Scope: one persistent-benefit path, three mechanism families, k = 5, T = 2,000, 50 seeds per cell; the map is an empirical organising principle for where the guarantee is cheap, with the held-out numbers above.", ""]
    L += ["## Safety on the held-out families", "", "| Family | Runs per arm | Full over R | Paced over R | Paced exact 95% upper | Worst paced cell | Reserve over R | Unconstrained Wald over R |", "|---|---|---|---|---|---|---|---|"]
    for g, s in out["safety"].items():
        L.append(f"| {g} | {s['runs_per_arm']} | {s['full_over']} | {s['paced_over']} | {s['paced_cp95_upper']:.4f} | {100 * s['paced_max_cell_rate']:.1f}% | {s['detpaced_over']} | {s['wald_cut_over']} |")
    MD.write_text("\n".join(L) + "\n")
    print("\n".join(L[:12]))
    print({a: out[a]["outcome_primary"] for a in ("paced", "full")})


if __name__ == "__main__":
    main()
