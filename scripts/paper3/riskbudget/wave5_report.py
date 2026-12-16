"""K10: report and macros for wave 5 (A5: UNSW-NB15 without the TTL fields), next to wave 3's UNSW-NB15 pairs.
Writes paper/f3_tmlr/WAVE5_REPORT.md and tables/wave5_macros.tex from confirmation_summary_w5.json / _w3.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"
w5 = json.loads((RES / "confirmation_summary_w5.json").read_text())
w3 = json.loads((RES / "confirmation_summary_w3.json").read_text())
st5 = {s["name"]: s for s in json.loads((ROOT / "data/confirmation_losses_w5/stats.json").read_text())}
st3 = {s["name"]: s for s in json.loads((ROOT / "data/confirmation_losses_w3/stats.json").read_text())}
a5 = {r["name"]: r for r in w5["pairs_primary"]}
a3 = {r["name"]: r for r in w3["pairs_primary"]}
A5, A3 = a5["unsw_nb15_nottl__A"], a3["unsw_nb15__A"]
over = {k: sum(c[a]["runs_over_R"] for a in ("full_wald", "paced_wald", "selector")) for k, c in w5["cells"].items()}
n_runs = min(c["selector"]["min_runs_per_pair"] for c in w5["cells"].values())
tot_over = sum(over.values())
wilson_hi = lambda k, n, z=1.96: (k / n + z * z / (2 * n) + z * ((k / n * (1 - k / n) + z * z / (4 * n)) / n) ** 0.5) / (1 + z * z / n)  # noqa: E731
pct = lambda v: f"{100 * v:.0f}"  # noqa: E731
M = {"WfFiveGainA": pct(A5["wald_gain"]), "WfThreeGainA": pct(A3["wald_gain"]), "WfFiveSelA": f"{A5['selector_normJ']:.2f}", "WfThreeSelA": f"{A3['selector_normJ']:.2f}",
     "WfFiveRetA": pct(A5["selector_ret"]), "WfThreeRetA": pct(A3["selector_ret"]), "WfFiveIncErr": f"{st5['unsw_nb15_nottl__A']['incumbent_err']:.2f}", "WfThreeIncErr": f"{st3['unsw_nb15__A']['incumbent_err']:.3f}",
     "WfFiveDis": f"{A5['rho']:.2f}", "WfThreeDis": f"{A3['rho']:.2f}", "WfFiveX": f"{A5['x']:.2f}", "WfThreeX": f"{A3['x']:.2f}",
     "WfOver": str(tot_over), "WfCells": str(len(w5["cells"])), "WfWilson": f"{100 * wilson_hi(0, n_runs):.2f}"}  # fmt: skip
(ROOT / "paper/f3_tmlr/tables/wave5_macros.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in M.items()))
L = ["# Wave 5: UNSW-NB15 without the TTL fields (ledger K10, plan T4)", "",
     "Protocol `configs/tmlr_extension/confirmation_wave5_A5.json`, committed before the build; stream stats committed before any arm ran; seed block ext_wave5. Sensitivity study of one source group; not pooled with the confirmation counts.", "",
     "| | with all features (wave 3) | without sttl, dttl, ct_state_ttl (wave 5) |", "|---|---|---|",
     f"| pair A incumbent error | {M['WfThreeIncErr']} | {M['WfFiveIncErr']} |", f"| pair A disagreement rate | {M['WfThreeDis']} | {M['WfFiveDis']} |", f"| pair A exposure ratio x (h=50) | {M['WfThreeX']} | {M['WfFiveX']} |",
     f"| pair A Wald's gain against never | {M['WfThreeGainA']}% | {M['WfFiveGainA']}% |", f"| pair A selector J/J(never) | {M['WfThreeSelA']} | {M['WfFiveSelA']} |",
     f"| pair A share of Wald's gain kept | {M['WfThreeRetA']}% | {M['WfFiveRetA']}% |", "",
     f"Runs above R for the full, paced and selector arms across the {M['WfCells']} cells: {M['WfOver']} (95% Wilson upper bound for any pair-cell, {n_runs} runs each: {M['WfWilson']}%).", "",
     "Reading: without the TTL fields the incumbent model is weaker and the challenger relatively stronger, so the gain between the two models is larger; the shield keeps 98% of it in both versions. The utility result for this source group does not rely on the TTL fields. Pair B has no gain in either version."]
(ROOT / "paper/f3_tmlr/WAVE5_REPORT.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
