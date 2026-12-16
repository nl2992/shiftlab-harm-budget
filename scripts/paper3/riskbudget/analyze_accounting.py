"""K8: summarises the AC1 accounting diagnostics -> results/riskbudget/accounting_summary.json, paper/f3_tmlr/ACCOUNTING_REPORT.md, tables/accounting_macros.tex."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "outputs/paper3/riskbudget/tmlr_extension/accounting"
RES = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"
K = 5.0
ARMS = ["never", "wald_cut", "full", "paced", "detpaced"]
SH = [2, 3, 4]


def load(kind):
    z = np.load(D / f"{kind}.npz", allow_pickle=True)
    cells = json.loads((D / f"{kind}_cells.json").read_text())
    return z["X"], list(z["metrics"]), cells


def summarise(kind):
    X, M, cells = load(kind)
    mi = {m: i for i, m in enumerate(M)}
    R = np.array([2 * K + c["h"] for c in cells])[:, None]
    out = {"n_cells": len(cells), "n_runs": int(X.shape[0] * X.shape[1])}
    wc = X[:, :, 1, mi["sup_H"]]
    for a in SH:
        x = X[:, :, a, :]
        g = lambda m: x[:, :, mi[m]]  # noqa: E731
        fl = lambda v: float(np.nanmean(v))  # noqa: E731
        dep = g("n_deployed") > 0
        veto = (g("n_veto") > 0) | (g("n_forced") > 0)
        samp = g("n_pi1") + g("n_samp")
        s = {
            "peak_W_over_R_median": float(np.nanmedian(g("peak_W"))), "peak_W_over_R_max": float(np.nanmax(g("peak_W"))),
            "peak_H_over_R_median": float(np.nanmedian(g("sup_H") / R)), "peak_H_over_R_max": float(np.nanmax(g("sup_H") / R)),
            "gap_median": float(np.nanmedian(g("med_G"))), "gap_p95_median": float(np.nanmedian(g("p95_G"))),
            "near80": fl(g("nb80")), "near90": fl(g("nb90")), "near95": fl(g("nb95")),
            "runs_with_near90": float(np.nanmean(g("nb90") > 0)),
            "promotion_rate": float(np.mean(g("n_prom") > 0)), "veto_runs": float(np.mean(g("n_veto") > 0)), "forced_rollback_runs": float(np.mean(g("n_forced") > 0)),
            "veto_or_forced_runs": float(veto.mean()), "mean_vetoes": fl(g("n_veto")), "mean_forced": fl(g("n_forced")),
            "fallback_share": float(np.nansum(g("n_pi1")) / max(np.nansum(samp), 1)), "pending_at_promotion": fl(g("pend_prom")),
            "runs_deployed": float(dep.mean()),
        }
        if veto.any():
            s["hindsight_inner_within_R"] = float(np.mean((wc <= R)[veto]))
            s["n_hindsight_runs"] = int(veto.sum())
        out[ARMS[a]] = s
    return out


def main():
    S = {"factorial": summarise("factorial")}
    if (D / "natural.npz").exists():
        S["natural"] = summarise("natural")
        X, M, cells = load("natural")
        mi = {m: i for i, m in enumerate(M)}
        tab = {}
        for p in sorted({c["pair"] for c in cells}):
            for h in (14, 50):
                idx = [i for i, c in enumerate(cells) if c["pair"] == p and c["h"] == h]
                x = X[idx][:, :, 3, :]
                jn = X[idx][:, :, 0, mi["J"]]
                tab[f"{p}|{h}"] = {
                    "J_over_never": float(np.nansum(x[:, :, mi["J"]]) / np.nansum(jn)), "promotions": float(np.nanmean(x[:, :, mi["n_prom"]])),
                    "pending_at_promotion": float(np.nanmean(x[:, :, mi["pend_prom"]])), "peak_W_over_R": float(np.nanmax(x[:, :, mi["peak_W"]])),
                    "peak_H_over_R": float(np.nanmax(x[:, :, mi["sup_H"]] / (2 * K + h))), "vetoes": float(np.nanmean(x[:, :, mi["n_veto"]])),
                    "forced": float(np.nanmean(x[:, :, mi["n_forced"]])),
                }  # fmt: skip
        S["natural_table"] = tab
    (RES / "accounting_summary.json").write_text(json.dumps(S, indent=1))
    print(json.dumps({k: {a: v[a] for a in ("full", "paced", "detpaced")} if k in ("factorial", "natural") else "..." for k, v in S.items()}, indent=1)[:3500])


if __name__ == "__main__":
    main()


def write_report():
    S = json.loads((RES / "accounting_summary.json").read_text())
    f, n = S["factorial"], S["natural"]
    p = lambda v: f"{100 * v:.0f}"  # noqa: E731
    q = lambda v: f"{v:.2f}"  # noqa: E731
    M = {
        "AcGapMed": q(f["paced"]["gap_median"]), "AcGapPct": q(f["paced"]["gap_p95_median"]),
        "AcNearNinety": p(f["paced"]["near90"]), "AcNearEighty": p(f["paced"]["near80"]), "AcNearNinetyFive": p(f["paced"]["near95"]),
        "AcPeakHMed": q(f["paced"]["peak_H_over_R_median"]), "AcPeakHMax": q(f["paced"]["peak_H_over_R_max"]),
        "AcVetoRuns": p(f["paced"]["veto_or_forced_runs"]), "AcVetoRunsFull": p(f["full"]["veto_or_forced_runs"]),
        "AcHind": p(f["paced"]["hindsight_inner_within_R"]), "AcHindFull": p(f["full"]["hindsight_inner_within_R"]),
        "AcFallback": p(f["paced"]["fallback_share"]), "AcPending": f"{f['paced']['pending_at_promotion']:.1f}",
        "AcNatGap": q(n["paced"]["gap_median"]), "AcNatNearNinety": p(n["paced"]["near90"]), "AcNatPeakH": q(n["paced"]["peak_H_over_R_max"]),
        "AcNatHind": p(n["paced"]["hindsight_inner_within_R"]), "AcNatPromo": p(n["paced"]["promotion_rate"]),
        "AcFactRuns": f"{S['factorial']['n_runs']:,}".replace(",", "{,}"), "AcNatRuns": f"{n['n_runs']:,}".replace(",", "{,}"),
    }  # fmt: skip
    (ROOT / "paper/f3_tmlr/tables/accounting_macros.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in M.items()))
    L = ["# Accounting conservatism AC1 (ledger K8, plan T3)", "",
         "Protocol `configs/tmlr_extension/accounting_AC1.json`, committed before the run. Diagnostics re-run the FX1 tapes (20 seeds per cell) and the natural-delay pairs with the shield's internal state recorded. `analyze_accounting.py`.", "",
         "## Factorial grid (paced shield)", "",
         f"- Normalised gap (W - (H + k)) / R on deployed rounds: median {M['AcGapMed']}, 95th percentile (median over runs) {M['AcGapPct']}.",
         f"- Share of deployed rounds with W/R >= .8 / .9 / .95: {M['AcNearEighty']}% / {M['AcNearNinety']}% / {M['AcNearNinetyFive']}%.",
         f"- Peak realised H/R: median {M['AcPeakHMed']}, maximum {M['AcPeakHMax']}.",
         f"- Runs with at least one refused promotion or forced rollback: {M['AcVetoRuns']}% (full sampling {M['AcVetoRunsFull']}%). Hindsight diagnostic: in {M['AcHind']}% of those runs the unshielded inner rule stayed within R on the same tape (full sampling: {M['AcHindFull']}%).",
         f"- Share of paced queries made with propensity one (fallback): {M['AcFallback']}%. Mean units pending at promotion: {M['AcPending']}.", "",
         "## Natural delays (hotel bookings, NYC 311; paced)", "",
         f"- Median normalised gap {M['AcNatGap']}; W/R >= .9 on {M['AcNatNearNinety']}% of deployed rounds; peak H/R {M['AcNatPeakH']}; inner rule within R in {M['AcNatHind']}% of vetoed runs; promotion in {M['AcNatPromo']}% of runs.", "",
         "Per pair and headroom (J/J(never), promotions per run, pending at promotion, peak H/R):", ""]
    for k, v in S["natural_table"].items():
        L.append(f"- {k}: {v['J_over_never']:.3f}, {v['promotions']:.2f}, {v['pending_at_promotion']:.1f}, {v['peak_H_over_R']:.2f}")
    L += ["", "Reading: the booked bound W sits well above the realised harm H+k on most deployed rounds (median gap above), the budget check is active near its limit on a minority of rounds, and the veto counts record how often it acts. The hindsight share is a diagnostic computed with knowledge of the whole tape, not a guarantee. J/J(never) near one on natural delays is a safety validation, not a utility gain.", ""]
    (ROOT / "paper/f3_tmlr/ACCOUNTING_REPORT.md").write_text("\n".join(L))


if __name__ == "__main__":
    write_report()
