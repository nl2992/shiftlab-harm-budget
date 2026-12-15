"""Macros for the 2026-12 programme additions (exact verification, natural-delay controls, held-out exposure map, label price).

Reads the committed JSON summaries under papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget and writes
tables/programme_numbers.tex. Nothing in the manuscript text about these results is typed by hand.
Standard library only.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parents[1] / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"
J = lambda n: json.loads((RES / n).read_text())  # noqa: E731
M = {}


def num(x, nd=2):
    return f"{x:.{nd}f}".replace("-", r"\ensuremath{-}")


def big(n):
    return f"{int(n):,}".replace(",", "{,}")


def sci(x):
    m, e = f"{x:.1e}".split("e")
    return rf"${m}\times10^{{{int(e)}}}$"


# D1 exact verification
d = J("exact_verification_summary.json")
M["ExactConfigs"], M["ExactPaths"], M["ExactMultiPath"] = big(d["configs"]), big(d["paths"]), big(d["multi_path"])
M["ExactMaxP"] = sci(d["max_p_viol"])
M["ExactOverDelta"], M["ExactFullOver"], M["ExactDisc"] = str(d["over_delta"]), str(d["full_over"]), str(d["discrepancies"])
M["ExactDPFive"], M["ExactDPTen"] = num(d["dp_max_by_delta"]["0.05"], 3), num(d["dp_max_by_delta"]["0.1"], 3)
M["ExactMutLo"], M["ExactMutHi"] = num(d["mutant_min"]), num(d["mutant_max"])

# C1/C2 natural-delay controls
nd = J("natural_delay_controls.json")
cells = nd["cells"]
M["NatPairsReproduced"] = str(sum(bool(v) for v in nd["reproduces_ND1"].values()))
M["CtlPairs"] = str(len(nd["reproduces_ND1"]))
shield = ("full_wald", "paced_wald", "detpaced_wald")
sh = [(k, v) for k, v in cells.items() if k.split("|")[2].rsplit("_h", 1)[0] in shield]
M["CtlShieldRuns"] = big(sum(v["runs"] for _, v in sh))
M["CtlShieldOver"] = str(sum(v["runs_over_R"] for _, v in sh))
M["NatCpMax"] = num(max(v["cp95_upper"] for _, v in sh), 4)
M["NatJShift"] = num(max(abs(cells[k]["J_over_Jnever"] - cells[k.replace(k.split("|")[0], "natural", 1)]["J_over_Jnever"]) for k, _ in sh), 3)
for tag, arm in (("Stop", "stoploss_h14"), ("CusumRb", "cusumrb_cal_h14")):
    for cond, nm in (("natural", "Nat"), ("natural_perm", "Perm"), ("natural_iid", "Iid")):
        vs = [v for k, v in cells.items() if k.startswith(cond + "|") and k.endswith("|" + arm)]
        M[f"Nat{tag}{nm}"] = big(sum(v["runs_over_R"] for v in vs))
vals = [v["J_over_Jnever"] for k, v in cells.items() if k.startswith("natural|") and k.split("|")[2].rsplit("_h", 1)[0] in shield]
M["CtlJLo"], M["CtlJHi"] = num(min(vals), 3), num(max(vals), 3)
M["NatCompRuns"] = big(sum(v["runs"] for k, v in cells.items() if k.startswith("natural|") and k.endswith("|stoploss_h14")))

# B1 held-out exposure map
h = J("heldout_exposure_summary.json")
pp = h["paced"]["primary"]["groups"]["pooled"]
M["HoClass"] = h["paced"]["outcome_primary"] if "outcome_primary" in h["paced"] else "partial"
M["HoN"] = str(pp["n"])
M["HoRho"] = num(pp["spearman_x_L"])
M["HoRhoLo"], M["HoRhoHi"] = num(pp["spearman_ci95"][0]), num(pp["spearman_ci95"][1])
M["HoRetLow"], M["HoRetHigh"] = num(pp["median_ret_low_x"]), num(pp["median_ret_high_x"])
M["HoRetLowPct"] = f"{100 * pp['median_ret_low_x']:.0f}"
_cal = pp["calibration_x_bins"]["[0,0.5)"]
M["HoCalLowObs"], M["HoCalLowPred"] = num(_cal["mean_observed_L"], 2), num(_cal["mean_pred_L_x"], 2)
M["HoNLow"], M["HoNHigh"] = str(pp["n_low"]), str(pp["n_high"])
M["HoMaeX"], M["HoMaeXEta"], M["HoMaeInvH"] = (num(pp["mae"][k], 3) for k in ("x", "x+eta", "1/h"))
M["HoXvsSimple"] = num(-100 * pp["mae_gain_x_vs_best_simple"], 0)
M["HoXvsSimpleLo"], M["HoXvsSimpleHi"] = (num(-100 * v, 0) for v in reversed(pp["mae_gain_x_ci95"]))
fam = h["paced"]["primary"]["groups"]
M["HoRhoMin"] = num(min(fam[f]["spearman_x_L"] for f in fam if f != "pooled"))
M["HoRhoMax"] = num(max(fam[f]["spearman_x_L"] for f in fam if f != "pooled"))
sf = h["safety"]
M["HoRunsPerArm"] = big(sum(v["runs_per_arm"] for v in sf.values()))
M["HoShieldOver"] = str(sum(v["full_over"] + v["paced_over"] + v["detpaced_over"] for v in sf.values()))
M["HoWaldOver"] = str(sum(v["wald_cut_over"] for v in sf.values()))
bh = h["by_headroom_paced"]
M["HoRhoHSix"], M["HoRetHSix"] = num(bh["6"]["spearman_x_L_within_h"]), num(bh["6"]["median_ret_x_lt_05"])
M["HoRetHFifty"] = num(bh["50"]["median_ret_x_lt_05"])

# E1 label price
lp = J("label_price_summary.json")
HW, BW = {14: "Fourteen", 50: "Fifty"}, {60: "Sixty", 120: "OneTwenty", 200: "TwoHundred"}
for h_ in (14, 50):
    for nm in ("paced", "full"):
        M[f"Lp{nm.capitalize()}H{HW[h_]}"] = num(lp[f"h{h_}_B120_c0.05"][nm], 3)
    for B in (60, 120, 200):
        c = lp[f"cross_h{h_}_B{B}"]["crossover"]
        M[f"LpCrossH{HW[h_]}B{BW[B]}"] = num(c) if c is not None else "none"
M["LpLabelShareLow"] = f"{100 * lp['h50_B120_c0.01']['label_share_paced']:.1f}"
M["LpLabelShareHigh"] = f"{100 * lp['h50_B120_c0.5']['label_share_paced']:.1f}"
M["LpOver"] = str(sum(sum(lp[f"over_h{h_}_B{B}"]) for h_ in (14, 50) for B in (60, 120, 200)))

out = "% generated by make_programme_tables.py; do not edit\n" + "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(M.items())) + "\n"
(HERE / "tables/programme_numbers.tex").write_text(out)
print(out)
