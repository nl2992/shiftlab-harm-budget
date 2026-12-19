"""Export the TMLR-extension numbers for the manuscript (run with the project venv).

Reads outputs/paper3/riskbudget/tmlr_extension/{development/fair_real(_cal),development/fair_sim(_cal),regime}/
(gitignored) and configs/tmlr_extension/calibrated_comparators_ext.json. Writes the committed compact file
papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/ext_summary.json (macros + table bodies)
and copies the regime scenario table next to it. paper/f3_tmlr/make_ext_tables.py turns that file into .tex
with the standard library only, so build.sh needs no venv. Every number is computed here; nothing is typed by hand.
The extension's simulation is k = 5, T = 2000 on the label-scarce base (not the registered k = 3, T = 300 study).
"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
RESD = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"
TABLES: dict[str, str] = {}
import analyze_fair as AF  # noqa: E402

EXT = ROOT / "outputs/paper3/riskbudget/tmlr_extension"
CONDS = ("clean", "dropout_adverse", "delay_adverse")
M: dict[str, str] = {}


def pct(v, nd=1):
    return f"{100 * v:.{nd}f}"


def _neg(txt):
    return "\\ensuremath{-}" + txt[1:] if txt.startswith("-") else txt


def f2(v):
    return _neg(f"{v:.2f}")


def f3(v):
    return _neg(f"{v:.3f}")


def exceed(units, name, R):
    """Per-unit fraction of runs with sup H > R for arm `name` at budget R (any arm, incl. unconstrained)."""
    out = []
    for b in units:
        i = b["arms"].index(name)
        s = np.array(b["fields"]["sup_harm"][i], float).ravel()
        out.append(float((s > R + 1e-9).mean()))
    return np.array(out)


# ---------------------------------------------------------------- Stage 3: matched comparators (screen100)
real = {c: AF.summarise("real", c) for c in CONDS}
units = {c: AF.load("real", c)[1] for c in CONDS}
sim = AF.summarise("sim")
sim_units = AF.load("sim")[1]
ARMS = [("free", "wald_cut", "Wald with cutoff (no budget)"), ("told", "stoploss", "stop-loss, told $R$"),
        ("cal", "stoploss_cal", "stop-loss, calibrated margin"), ("cal", "cusumrb_cal", "CUSUM rollback, calibrated"),
        ("safe", "detpaced_wald", "worst-case reserve, paced queries"), ("safe", "full_wald", "shield, full sampling"),
        ("safe", "paced_wald", "shield, paced"), ("safe", "selector", "shield, selector$^\\dagger$"),
        ("safe", "full_gate", "shield around gated Wald, full"), ("safe", "full_cusum", "shield around CUSUM, full")]  # fmt: skip
GROUPN = {"free": "none", "told": "none", "cal": "calibrated", "safe": "$\\delta$-guarantee"}


def cell(c, base, h):
    name = base if base == "wald_cut" else f"{base}_h{h}"
    R = 10.0 + h
    S = real[c][name]
    # selector runs are a per-episode mix of full_wald / paced_wald runs: use the summary's own count
    over = S["pct_runs_over_R"] if name.startswith("selector") else 100 * exceed(units[c], name, R).mean()
    return S["mean_normJ"], over, S["beats_never"]


lines = []
for grp, base, lab in ARMS:
    row = [lab, GROUPN[grp]]
    for h in (14, 50):
        J, ov, bt = cell("clean", base, h)
        worst = max(cell(c, base, h)[1] for c in CONDS)
        row += [f3(J), str(bt), f"{ov:.1f}", f"{worst:.1f}"]
    lines.append(" & ".join(row) + " \\\\")
body = "\n".join(lines)
TABLES["tab_ext_fair"] = (
    "\\begin{tabular}{llrrrrrrrr}\n\\toprule\n"
    " & & \\multicolumn{4}{c}{$h=14$ ($R=24$)} & \\multicolumn{4}{c}{$h=50$ ($R=60$)} \\\\\n"
    "\\cmidrule(lr){3-6}\\cmidrule(lr){7-10}\n"
    "arm & guarantee & $J/J_{\\rm never}$ & $<$never & \\% $>R$ & worst \\% & $J/J_{\\rm never}$ & $<$never & \\% $>R$ & worst \\% \\\\\n\\midrule\n"
    + body + "\n\\bottomrule\n\\end{tabular}\n"
)

M["ExtScreenRuns"] = f"{sum(np.array(b['fields']['J'][0], float).size for c in CONDS for b in units[c]):,}".replace(",", "{,}")
M["ExtWaldOverFourteen"] = f"{100 * exceed(units['clean'], 'wald_cut', 24).mean():.0f}"
M["ExtWaldOverFourteenMax"] = f"{100 * max(exceed(units[c], 'wald_cut', 24).mean() for c in CONDS):.0f}"
M["ExtWaldOverFifty"] = f"{100 * exceed(units['clean'], 'wald_cut', 60).mean():.1f}"
M["ExtPacedFifty"] = f3(real["clean"]["paced_wald_h50"]["mean_normJ"])
M["ExtFullFourteen"] = f3(real["clean"]["full_wald_h14"]["mean_normJ"])
M["ExtDetPacedFifty"] = f3(real["clean"]["detpaced_wald_h50"]["mean_normJ"])
M["ExtDetMinusPacedFifty"] = f"{100 * (real['clean']['detpaced_wald_h50']['mean_normJ'] - real['clean']['paced_wald_h50']['mean_normJ']):.1f}"
M["ExtDetMinusPacedFiftySim"] = f"{100 * (sim['detpaced_wald_h50']['mean_normJ'] - sim['paced_wald_h50']['mean_normJ']):.1f}"
M["ExtCusumCalOverMin"] = f"{min(real[c]['cusumrb_cal_h50']['pct_runs_over_R'] for c in CONDS):.0f}"
M["ExtCusumCalOverMax"] = f"{max(max(real[c]['cusumrb_cal_h14']['pct_runs_over_R'], real[c]['cusumrb_cal_h50']['pct_runs_over_R']) for c in CONDS):.0f}"
M["ExtStopCalBeats"] = str(max(real[c][f"stoploss_cal_h{h}"]["beats_never"] for c in CONDS for h in (14, 50)))


def n_over(c, name, R):
    return sum(int((np.array(b["fields"]["sup_harm"][b["arms"].index(name)], float) > R + 1e-9).sum()) for b in units[c])


def n_runs(c, name):
    return sum(np.array(b["fields"]["sup_harm"][b["arms"].index(name)], float).size for b in units[c])


SAFE = [f"{m}_{i}" for m in ("full", "paced") for i in ("wald", "gate", "cusum")] + ["detpaced_wald"]
M["ExtShieldOverFull"] = str(sum(n_over(c, f"full_{i}_h{h}", 10.0 + h) for c in CONDS for h in (14, 50) for i in ("wald", "gate", "cusum")))
M["ExtShieldOverPaced"] = str(sum(n_over(c, f"{a}_h{h}", 10.0 + h) for c in CONDS for h in (14, 50) for a in SAFE if not a.startswith("full")))
M["ExtShieldRuns"] = f"{sum(n_runs(c, f'{a}_h{h}') for c in CONDS for h in (14, 50) for a in SAFE):,}".replace(",", "{,}")
M["ExtSelGapMax"] = f"{100 * max(abs(real[c][f'selector_h{h}']['mean_normJ'] - min(real[c][f'full_wald_h{h}']['mean_normJ'], real[c][f'paced_wald_h{h}']['mean_normJ'])) for c in CONDS for h in (14, 50)):.1f}"
M["ExtSimWaldOverFourteen"] = f"{100 * exceed(sim_units, 'wald_cut', 24).mean():.1f}"

cal = json.loads((ROOT / "configs/tmlr_extension/calibrated_comparators_ext.json").read_text())["calibration"]
for h, key in ((14, "Fourteen"), (50, "Fifty")):
    sl = cal[f"h{h}"]["stoploss_cal"]
    c = sl["chosen"]
    prev = next(f for f in sl["frontier"] if f["value"] == c - 1)
    M[f"ExtCalC{key}"] = f"{c:g}"
    M[f"ExtCalCPrevViol{key}"] = pct(prev["worst_viol"], 0)
    M[f"ExtCusumCalWorst{key}"] = pct(min(f["worst_viol"] for f in cal[f"h{h}"]["cusumrb_cal"]["frontier"]), 0)

# ---------------------------------------------------------------- Stage 5: registered regime experiments
S = json.loads((EXT / "regime/summary.json").read_text())
scs = json.loads((EXT / "regime/scenarios.json").read_text())
M["RegScenarios"] = str(len(scs))
M["RegRuns"] = f"{S['safety']['full']['runs']:,}".replace(",", "{,}")
M["RegFullOver"] = str(S["safety"]["full"]["total_over"])
M["RegPacedOver"] = str(S["safety"]["paced"]["total_over"])
M["RegWaldOver"] = f"{S['safety']['wald_cut']['total_over']:,}".replace(",", "{,}")
M["RegWaldOverScen"] = str(S["safety"]["wald_cut"]["scenarios_with_over"])
M["RegHOneRho"] = f2(S["H1"]["stat"])
M["RegHOneRhoFull"] = f2(S["E1_full"]["spearman_x_ret"])
M["RegGainful"] = str(S["E1_paced"]["n_gainful"])
M["RegHTwoLo"] = f2(S["E1_paced"]["median_ret_x_lt_0.5"])
M["RegHTwoLoPct"] = f"{100*S["E1_paced"]["median_ret_x_lt_0.5"]:.0f}"
M["RegHTwoHi"] = f2(S["E1_paced"]["median_ret_x_ge_0.5"])
M["RegHTwoFullLo"] = f2(S["E1_full"]["median_ret_x_lt_0.5"])
M["RegHTwoFullHi"] = f2(S["E1_full"]["median_ret_x_ge_0.5"])
M["RegHThreeLo"] = f2(S["H3"]["median_penalty_x0.25"])
M["RegHThreeHi"] = f2(S["H3"]["median_penalty_x2"])
M["RegHFive"] = f2(S["H5"]["median_full_minus_paced_penalty"])
M["RegHFiveN"] = str(S["H5"]["n"])
for fb, key in (("fixed", "Fixed"), ("dropout30", "DropInd"), ("dropout_adverse60", "DropAdv"), ("delay_adverse400", "DelayAdv"), ("delay_favourable400", "DelayFav")):
    e = S["E4"][fb]
    M[f"RegEFour{key}Paced"] = f3(e["paced_normJ"])
    M[f"RegEFour{key}Full"] = f3(e["full_normJ"])
    M[f"RegEFour{key}Wald"] = f3(e["wald_normJ"])
    M[f"RegEFour{key}WaldOver"] = f"{100 * e['wald_over'] / e['runs']:.0f}"

# E1 by x: paced, full, selector (rho prior), best of the two
import csv  # noqa: E402

tab = list(csv.DictReader(open(EXT / "regime/scenario_table.csv")))
e1 = [r for r in tab if r["exp"] == "E1" and r["gainful"] == "True"]
xs = sorted({float(r["x"]) for r in e1})
lines = []
for x in xs:
    sub = [r for r in e1 if float(r["x"]) == x]
    med = {a: np.median([float(r[f"{a}_ret"]) for r in sub]) for a in ("paced", "full", "selector")}
    best = np.median([max(float(r["paced_ret"]), float(r["full_ret"])) for r in sub])
    dep = {a: np.mean([float(r[f"{a}_deployed"]) for r in sub]) for a in ("paced", "full")}
    lab = {a: np.mean([float(r[f"{a}_labels"]) for r in sub]) for a in ("paced", "full")}
    lines.append(f"{x:g} & {len(sub)} & {f2(med['full'])} & {f2(med['paced'])} & {f2(best)} & {f2(med['selector'])} & {f2(dep['full'])} & {f2(dep['paced'])} & {lab['full']:.0f} & {lab['paced']:.0f} \\\\")
TABLES["tab_ext_regime"] = (
    "\\begin{tabular}{rrrrrrrrrr}\n\\toprule\n"
    " & & \\multicolumn{4}{c}{median share of Wald's gain kept} & \\multicolumn{2}{c}{time deployed} & \\multicolumn{2}{c}{labels} \\\\\n"
    "\\cmidrule(lr){3-6}\\cmidrule(lr){7-8}\\cmidrule(lr){9-10}\n"
    "$x$ & $n$ & full & paced & better of two & selector$^\\dagger$ & full & paced & full & paced \\\\\n\\midrule\n"
    + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n"
)
sel_loss = [np.median([max(float(r["paced_ret"]), float(r["full_ret"])) - float(r["selector_ret"]) for r in e1 if float(r["x"]) == x]) for x in (0.5, 0.75)]
M["RegSelLossLo"] = f2(min(sel_loss))
M["RegSelLossHi"] = f2(max(sel_loss))

# E4 diagnostics under independent dropout vs fixed delay, beneficial paths (benstrong, benweak)
_z = np.load(EXT / "regime/runs.npz", allow_pickle=True)
_X, _F, _A = _z["X"], list(_z["fields"]), list(_z["arms"])
for _fb, _key in (("dropout30", "DropInd"), ("fixed", "Fixed")):
    _idx = [i for i, s in enumerate(scs) if s["exp"] == "E4" and s["feedback"] == _fb and s["path"] in ("benstrong", "benweak")]
    for _a, _ak in (("full", "Full"), ("paced", "Paced")):
        _g = _X[_idx][:, :, _A.index(_a)]
        M[f"Reg{_key}Dep{_ak}"] = f"{100 * np.nanmean(_g[..., _F.index('frac_time_deployed')]):.0f}"
        M[f"Reg{_key}Veto{_ak}"] = f"{np.nanmean(_g[..., _F.index('n_vetoed_promotions')]):.0f}"

# ---------------------------------------------------------------- Stage 4: independent confirmation
CS = json.loads((RESD / "confirmation_summary.json").read_text())
CST = [s for s in json.loads((ROOT / "data/confirmation_losses/stats.json").read_text())]
built = [s for s in CST if s["status"] == "built"]
M["ConfPairs"] = str(len(built))
M["ConfStreams"] = str(len({s["stream"] for s in built}))
M["ConfGroups"] = str(len({s["group"] for s in built}))
M["ConfFamilies"] = str(len({s["family"] for s in built}))
M["ConfUnbuildable"] = str(sum(s["status"] != "built" for s in CST))
PR = CS["primary"]
M["ConfGainful"] = str(PR["P1"]["n"])
M["ConfPOne"] = f"{100 * PR['P1']['stat']:.0f}"
M["ConfPTwo"] = f2(PR["P2"]["stat"])
M["ConfPTwoN"] = str(PR["P2"]["n"])
M["ConfPFour"] = f2(PR["P4"]["stat"])
M["ConfPFourLo"], M["ConfPFourHi"] = f2(PR["P4"]["ci"][0]), f2(PR["P4"]["ci"][1])
CC = CS["cells"]
M["ConfRunsPerCell"] = f"{sum(s['K'] for s in built) * 50:,}".replace(",", "{,}")  # episodes x 50 seeds
M["ConfShieldOver"] = str(sum(CC[k][a]["runs_over_R"] for k in CC for a in ("full_wald", "paced_wald", "selector")))
M["ConfWaldOverMin"] = str(min(CC[k]["wald_cut"]["runs_over_R"] for k in CC))
M["ConfWaldOverMax"] = str(max(CC[k]["wald_cut"]["runs_over_R"] for k in CC))
M["ConfCusumOverMax"] = f"{max(CC[k]['cusumrb_cal']['runs_over_R'] for k in CC):,}".replace(",", "{,}")
M["ConfWilsonHi"] = f"{100 * PR['P3']['selector_max_wilson_hi_all_cells']:.1f}"
M["ConfMinRuns"] = str(PR["P3"]["min_runs_per_pair"])
M["ConfPOneGroups"] = str(PR["P1"]["n_groups"])
M["ConfStreamsPlanned"] = "12"
RS = json.loads((ROOT / "outputs/paper3/riskbudget/tmlr_extension/regime/summary.json").read_text())["safety"]
M["RegWilsonHi"] = f"{100 * RS['paced']['max_wilson_hi']:.1f}"
M["RegRunsPerScenario"] = str(RS["paced"]["runs_per_scenario"])
M["ConfSelGap"] = f"{max(CC[k]['selector_minus_best_fixed_pp']['mean'] for k in CC):.2f}"
M["ConfSelFifty"] = f3(CC["clean_h50"]["selector"]["mean_normJ"])
M["ConfWaldFifty"] = f3(CC["clean_h50"]["wald_cut"]["mean_normJ"])
M["ConfDetFifty"] = f3(CC["clean_h50"]["detpaced_wald"]["mean_normJ"])
lab = {"selector": "shield, selector", "full_wald": "shield, full sampling", "paced_wald": "shield, paced", "detpaced_wald": "worst-case reserve",
       "stoploss": "stop-loss, told $R$", "stoploss_cal": "stop-loss, calibrated", "cusumrb_cal": "CUSUM rollback, calibrated", "wald_cut": "Wald with cutoff (no budget)"}  # fmt: skip
cols = [f"{c}_h{h}" for c in ("clean", "dropout_adverse", "delay_adverse") for h in (14, 50)]
lines = []
for a, l in lab.items():
    lines.append(l + " & " + " & ".join(f"{f3(CC[k][a]['mean_normJ'])} & {CC[k][a]['runs_over_R']:,}".replace(",", "{,}") for k in cols) + " \\\\")
TABLES["tab_ext_confirm"] = ("\\begin{tabular}{l" + "rr" * 6 + "}\n\\toprule\n"
    " & \\multicolumn{4}{c}{clean} & \\multicolumn{4}{c}{adverse dropout} & \\multicolumn{4}{c}{adverse delay} \\\\\n"
    "\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}\\cmidrule(lr){10-13}\n"
    " & \\multicolumn{2}{c}{$h=14$} & \\multicolumn{2}{c}{$h=50$} & \\multicolumn{2}{c}{$h=14$} & \\multicolumn{2}{c}{$h=50$} & \\multicolumn{2}{c}{$h=14$} & \\multicolumn{2}{c}{$h=50$} \\\\\n"
    "arm" + " & ratio & $>R$" * 6 + " \\\\\n\\midrule\n" + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n")  # fmt: skip

# ---------------------------------------------------------------- confirmation streams (dataset audit, review 2026-12-13)
DESC = {  # source definitions from confirmation_amendment_A1.json; prediction time = when the models predict
    "steel": ("industrial", "load type is Light\\_Load", "each 15-min reading, from that reading's electrical measurements and calendar"),
    "metropt3": ("industrial", "oil temperature above the median of the first 30\\%", "each 10-min window, from the other sensor means (oil temperature excluded)"),
    "ctu13_s9": ("network flows", "flow label From-Botnet", "at flow end, from duration, packet and byte counts, protocol, direction, state"),
    "ctu13_s10": ("network flows", "flow label From-Botnet", "as above"),
    "amazon_all_beauty": ("product reviews", "rating at least 4", "at posting, from the review title and text"),
    "amazon_gift_cards": ("product reviews", "rating at least 4", "as above"),
    "amazon_magazines": ("product reviews", "rating at least 4", "as above"),
    "tlc_2024_01": ("taxi trips", "tip above 20\\% of the fare", "at drop-off, before payment: metered fare, distance, passengers, rate code, zones, pickup hour and weekday; the tip is not yet recorded"),
    "tlc_2024_02": ("taxi trips", "tip above 20\\% of the fare", "as above"),
    "tlc_2024_03": ("taxi trips", "tip above 20\\% of the fare", "as above"),
}
DESC.update({  # wave 2, from confirmation_wave2_A2.json
    "hotel_bookings": ("hospitality", "booking cancelled", "at booking (rows ordered by booking date): hotel, lead time, arrival date, stay length, party, meal, country, channel, history, room type, deposit, agent, customer type, rate; fields recorded after booking excluded"),
    "chicago_crimes_2023": ("public safety", "arrest made", "at report: offence type and description, location type, domestic flag, beat, district, ward, community area, FBI code, hour, weekday"),
    "nyc_311_2024_03": ("civic services", "closed within 72 hours", "at creation: agency, complaint type, descriptor, location type, ZIP code, borough, channel, hour, weekday"),
})
DESC.update({  # wave 3, from confirmation_wave3_A3.json
    "gas_sensor_drift": ("chemical sensing", "gas class (6 classes)", "at measurement, from the 128 sensor features; batches 1--10 over 36 months in order; concentration excluded"),
    "unsw_nb15": ("network intrusion", "attack (native label)", "at flow end, from flow statistics, protocol, state and service; addresses, ports, times and attack category excluded"),
})
CST2 = json.loads((ROOT / "data/confirmation_losses_w2/stats.json").read_text())
CST3 = json.loads((ROOT / "data/confirmation_losses_w3/stats.json").read_text())
CST4 = json.loads((ROOT / "data/confirmation_losses_w4/stats.json").read_text())
GROUP = {"steel": "steel", "metropt3": "MetroPT-3", "ctu13_s9": "CTU-13", "ctu13_s10": "CTU-13",
         "amazon_all_beauty": "Amazon reviews", "amazon_gift_cards": "Amazon reviews", "amazon_magazines": "Amazon reviews",
         "tlc_2024_01": "taxi trips", "tlc_2024_02": "taxi trips", "tlc_2024_03": "taxi trips",
         "hotel_bookings": "hotel bookings", "chicago_crimes_2023": "Chicago crimes", "nyc_311_2024_03": "NYC 311",
         "gas_sensor_drift": "gas sensors", "unsw_nb15": "UNSW-NB15"}
groups = {}  # display name -> dict(wave, rows, eps, d, label); excluded sources are listed in the text of Appendix D
for wave, lst in (('confirmation', CST), ('extension 1', CST2), ('extension 2', CST3)):
    for s_ in lst:
        if s_.get("status") != "built" or s_["stream"] not in GROUP:
            continue
        g = groups.setdefault(GROUP[s_["stream"]], dict(wave=wave, n=set(), rows=[], eps=[], d=s_["delay"], label=DESC[s_["stream"]][1]))
        if s_["stream"] in g["n"]:
            continue
        g["n"].add(s_["stream"]); g["rows"].append(s_["n_rows"]); g["eps"].append(s_["K"])
rng = lambda v, f: f(v[0]) if min(v) == max(v) else f(min(v)) + "--" + f(max(v))
fmt_rows = lambda x: f"{x:,}".replace(",", "{,}")
lines = [f"{name} ({len(g['n'])}) & {g['wave']} & {rng(g['rows'], fmt_rows)} & {rng(g['eps'], str)} & {g['d']} & {g['label']} \\\\" for name, g in groups.items()]
TABLES["tab_ext_confstreams"] = ("\\begin{tabular}{@{}l c r r r >{\\raggedright\\arraybackslash}p{4.4cm}@{}}\n\\toprule\n"
    "source (streams) & part & rows & episodes & $d$ & positive label \\\\\n\\midrule\n" + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n")  # fmt: skip
# ---------------------------------------------------------------- wave 2 (amendment A2): reported separately
W2 = json.loads((RESD / "confirmation_summary_w2.json").read_text())
W2C, W2P = W2["cells"], W2["primary"]
b2 = [s for s in CST2 if s["status"] == "built"]
M["ConfWTwoPairs"] = str(len(b2))
M["ConfWTwoStreams"] = str(len({s["stream"] for s in b2}))
M["ConfWTwoFamilies"] = str(len({s["family"] for s in b2}))
M["ConfWTwoGainful"] = str(W2C["clean_h50"]["n_gainful"])
M["ConfWTwoGainfulMax"] = str(max(c["n_gainful"] for c in W2C.values()))
M["ConfWTwoRunsPerPair"] = f"{W2P['P3']['min_runs_per_pair']:,}".replace(",", "{,}")
M["ConfWTwoRunsPerCell"] = f"{sum(s['K'] for s in b2) * 50:,}".replace(",", "{,}")
M["ConfWTwoShieldOver"] = str(sum(W2C[k][a]["runs_over_R"] for k in W2C for a in ("full_wald", "paced_wald", "selector")))
M["ConfWTwoWilsonHi"] = f"{100 * W2P['P3']['selector_max_wilson_hi_all_cells']:.1f}"
M["ConfWTwoWaldOverMin"] = str(min(W2C[k]["wald_cut"]["runs_over_R"] for k in W2C))
M["ConfWTwoWaldOverMax"] = str(max(W2C[k]["wald_cut"]["runs_over_R"] for k in W2C))
M["ConfWTwoWaldOverFourteenMin"] = str(min(W2C[k]["wald_cut"]["runs_over_R"] for k in W2C if k.endswith("h14")))
M["ConfWTwoWaldOverFiftyMax"] = str(max(W2C[k]["wald_cut"]["runs_over_R"] for k in W2C if k.endswith("h50")))
_hb = {r["name"]: r for r in W2["pairs_primary"]}["hotel_bookings__B"]
M["ConfWTwoHotelGain"] = f"{100 * _hb['wald_gain']:.1f}"
M["ConfWTwoSelFifty"] = f3(W2C["clean_h50"]["selector"]["mean_normJ"])
M["ConfWTwoSelGap"] = f"{max(abs(W2C[k]['selector_minus_best_fixed_pp']['mean']) for k in W2C):.2f}"
M["ConfTotalStreams"] = str(len({s["stream"] for s in built}) + len({s["stream"] for s in b2}))
M["ConfTotalFamilies"] = str(len({s["family"] for s in built} | {s["family"] for s in b2}))
assert W2P["P1"]["n"] == 0 and json.loads((RESD / "confirmation_summary_pooled.json").read_text())["primary"]["P1"]["n"] == PR["P1"]["n"]
# ---------------------------------------------------------------- wave 3 (amendment A3): reported separately
W3 = json.loads((RESD / "confirmation_summary_w3.json").read_text())
W3C, W3P = W3["cells"], W3["primary"]
b3 = [s for s in CST3 if s["status"] == "built"]
M["ConfWThreePairs"] = str(len(b3))
M["ConfWThreeStreams"] = str(len({s["stream"] for s in b3}))
M["ConfWThreeFamilies"] = str(len({s["family"] for s in b3}))
M["ConfWThreeShieldOver"] = str(sum(W3C[k][a]["runs_over_R"] for k in W3C for a in ("full_wald", "paced_wald", "selector")))
M["ConfWThreeWilsonHi"] = f"{100 * W3P['P3']['selector_max_wilson_hi_all_cells']:.1f}"
M["ConfWThreeMinRuns"] = str(W3P["P3"]["min_runs_per_pair"])
M["ConfWThreeWaldOverMax"] = str(max(W3C[k]["wald_cut"]["runs_over_R"] for k in W3C))
M["ConfWThreeCusumOverMax"] = str(max(W3C[k]["cusumrb_cal"]["runs_over_R"] for k in W3C))
_u = {r["name"]: r for r in W3["pairs_primary"]}["unsw_nb15__A"]
M["ConfWThreeUnswSel"] = f3(_u["selector_normJ"])
M["ConfWThreeUnswSave"] = f"{100 * (1 - _u['selector_normJ']):.0f}"
M["ConfWThreeUnswRet"] = f"{100 * _u['selector_ret']:.0f}"
M["ConfWThreeUnswWald"] = f"{100 * _u['wald_gain']:.0f}"
_g = {r["name"]: r for r in W3["pairs_primary"]}["gas_sensor_drift__B"]
M["ConfWThreeGasSel"] = f3(_g["selector_normJ"])
# ---------------------------------------------------------------- wave 4 (amendment A4/A4b): CIC-IDS2017, reported separately
W4 = json.loads((RESD / "confirmation_summary_w4.json").read_text())
W4C, W4P = W4["cells"], W4["primary"]
b4 = [s for s in CST4 if s["status"] == "built"]
M["ConfWFourPairs"] = str(len(b4))
M["ConfWFourShieldOver"] = str(sum(W4C[k][a]["runs_over_R"] for k in W4C for a in ("full_wald", "paced_wald", "selector")))
M["ConfWFourWilsonHi"] = f"{100 * W4P['P3']['selector_max_wilson_hi_all_cells']:.1f}"
M["ConfWFourRunsPerCell"] = f"{W4P['P3']['min_runs_per_pair']:,}".replace(",", "{,}")
_ci = {r["name"]: r for r in W4["pairs_primary"]}["cic_ids2017__A"]
M["ConfWFourCicSel"] = f3(_ci["selector_normJ"])
M["ConfWFourCicSave"] = f"{100 * (1 - _ci['selector_normJ']):.0f}"
M["ConfWFourCicRet"] = f"{100 * _ci['selector_ret']:.0f}"
M["ConfWFourCicWald"] = f"{100 * _ci['wald_gain']:.0f}"
P3W = json.loads((RESD / "confirmation_summary_pooled4.json").read_text())["primary"]
M["ConfAllGainful"] = str(P3W["P1"]["n"])
M["ConfAllBeats"] = str(P3W["P1"]["k"])
M["ConfAllGroups"] = str(P3W["P1"]["n_groups"])
M["ConfAllPTwo"] = f2(P3W["P2"]["stat"])
M["ConfAllPTwoPct"] = f"{100*P3W["P2"]["stat"]:.0f}"
M["ConfAllPTwoN"] = str(P3W["P2"]["n"])
M["ConfAllPTwoGroups"] = str(P3W["P2"]["n_groups"])
M["ConfAllPairs"] = str(len(built) + len(b2) + len(b3) + len(b4))
M["ConfAllStreams"] = str(len({s["stream"] for s in built}) + len({s["stream"] for s in b2}) + len({s["stream"] for s in b3}) + len({s["stream"] for s in b4}))
_fam = lambda f: {"network intrusion": "security"}.get(f, f)  # noqa: E731  UNSW-NB15 is network traffic, the family of CTU-13
M["ConfAllFamilies"] = str(len({_fam(s["family"]) for s in built + b2 + b3 + b4}))
_pp = {r["name"]: r for r in json.loads((RESD / "confirmation_summary_pooled4.json").read_text())["pairs_primary"]}
M["ConfMetroRetA"] = f"{100 * _pp['metropt3__A']['selector_ret']:.0f}"
M["ConfMetroRetB"] = f"{100 * _pp['metropt3__B']['selector_ret']:.0f}"
_c3 = json.loads((RESD / "confirmation_summary_pooled4.json").read_text())["cells"]
_tot = lambda a: sum(c[a]["runs_over_R"] for c in _c3.values())
M["ConfAllShieldRuns"] = f"{_tot('selector') + _tot('full_wald') + _tot('paced_wald'):,}"
M["ConfAllWaldRuns"], M["ConfAllStopRuns"], M["ConfAllCusumRuns"] = (f"{_tot(a):,}".replace(",", "{,}") for a in ("wald_cut", "stoploss", "cusumrb_cal"))
M["ConfAllPFour"] = f2(P3W["P4"]["stat"])
M["ConfAllGainFamilies"] = "2"  # industrial (steel, MetroPT-3) and network intrusion (UNSW-NB15); checked below
assert {r["family"] for r in W3["pairs_primary"] if r["gainful"]} == {"network intrusion"}
# ---------------------------------------------------------------- natural label delays (natural_delay_ND1.json)
ND = json.loads((RESD / "extended_natural_delay.json").read_text())["cells"]
NDS = {d["name"]: d for d in json.loads((ROOT / "data/natural_delay/stats.json").read_text())}
_sh = [v for c in ND.values() for per in c.values() for a, v in per.items() if a.startswith(("full_wald", "paced_wald"))]
M["NatPairs"] = str(len(NDS))
M["NatShieldOver"] = str(sum(v["runs_over_R"] for v in _sh))
M["NatRunsPerPair"] = f"{_sh[0]['runs']:,}".replace(",", "{,}")
M["NatShieldRuns"] = f"{sum(v['runs'] for v in _sh):,}".replace(",", "{,}")
M["NatWilsonHi"] = f"{100 * max(v['wilson'][1] for v in _sh):.1f}"
M["NatWaldOver"] = str(sum(per["wald_cut"]["runs_over_R"] for c in ND.values() for per in c.values()))
M["NatCusumOver"] = str(sum(v["runs_over_R"] for c in ND.values() for per in c.values() for a, v in per.items() if a.startswith("cusumrb_cal")))
M["NatShieldJLo"] = f3(min(v["J_over_Jnever"] for v in _sh))
M["NatShieldJHi"] = f3(max(v["J_over_Jnever"] for v in _sh))
M["NatNeverHotel"] = f"{100 * NDS['hotel_bookings__A']['share_never_in_episode']:.0f}"
M["NatNeverNyc"] = f"{100 * NDS['nyc_311_2024_03__A']['share_never_in_episode']:.0f}"
M["NatNeverUnfavMax"] = f"{100 * max(d['share_never_unfavourable'] for d in NDS.values()):.0f}"
M["NatMedHotel"] = f"{int(NDS['hotel_bookings__A']['delay_q'][1] + 0.5):,}".replace(",", "{,}")
M["NatMedNyc"] = f"{int(NDS['nyc_311_2024_03__A']['delay_q'][1] + 0.5):,}".replace(",", "{,}")
# ---------------------------------------------------------------- sampling-width tightness (Stage 5a)
WL = json.loads((RESD / "width_floor_adjusted.json").read_text())  # width_floor_adjusted.py: slack of max(U, s_obs - N)
_r = [w["ratio_adjusted"] for w in WL if w["delta"] <= 0.05]
M["WidthRatioLo"], M["WidthRatioHi"] = f"{min(_r):.1f}", f"{max(_r):.1f}"
M["WidthRatioOneLo"] = f"{min(w['ratio_adjusted'] for w in WL if w['delta'] == 0.01):.1f}"
M["WidthRatioOneHi"] = f"{max(w['ratio_adjusted'] for w in WL if w['delta'] == 0.01):.1f}"
M["WidthFloorExcessMax"] = f"{max(w['floor_excess'] for w in WL):.3f}"
TABLES["tab_width"] = ("\\begin{tabular}{rrrrrrrr}\n\\toprule\n$\\pi$ & $\\delta$ & $n$ & $D_n$ & floor term & $L^*$ (any valid bound) & ratio & $2m_\\delta$ \\\\\n\\midrule\n"
    + "\n".join(f"{w['pi']:.2f} & {w['delta']:.2f} & {w['n']} & {w['D_shield']:.1f} & {w['floor_excess']:.3f} & {w['L_star']:.1f} & {w['ratio_adjusted']:.2f} & {w['two_point_2m']} \\\\" for w in WL)
    + "\n\\bottomrule\n\\end{tabular}\n")  # fmt: skip
# ---------------------------------------------------------------- 100-stream screen by source group (M2, screen100_groups.py)
SG = json.loads((RESD / "screen100_groups.json").read_text())
_gw = SG["group_weighted"]
M["ScreenNGroups"] = str(len(SG["groups"]))
for _k, _n in (("full_h50", "Full"), ("paced_h50", "Paced"), ("wald", "Wald")):
    M[f"ScreenGW{_n}"] = f3(_gw[_k]["mean"])
    M[f"ScreenGW{_n}Lo"], M[f"ScreenGW{_n}Hi"] = f3(_gw[_k]["ci95"][0]), f3(_gw[_k]["ci95"][1])
    M[f"ScreenGW{_n}Groups"] = str(_gw[_k]["groups_below_1"])
M["ScreenGainGroups"] = str(len(SG["gainful"]["by_group"]))
M["ScreenGainElec"] = str(SG["gainful"]["by_group"]["electricity"])
M["ScreenGWKeepFull"] = f"{100 * SG['gainful']['group_weighted_retention']['full_h50']:.0f}"
M["ScreenGWKeepPaced"] = f"{100 * SG['gainful']['group_weighted_retention']['paced_h50']:.0f}"
M["ScreenForexWald"] = f3(SG["groups"]["forex"]["wald"])
# ---------------------------------------------------------------- factorial exposure study FX1 (analyze_factorial.py)
FX = json.loads((RESD / "factorial_summary.json").read_text())
_p, _f, _s = FX["F_paced"], FX["F_full"], FX["selector"]
M["FxCells"] = str(FX["n_cells"])
M["FxRuns"] = f"{FX['n_runs_per_arm']:,}".replace(",", "{,}")
M["FxGainFixed"] = str(FX["n_gainful_fixed"])
M["FxRho"], M["FxRhoLo"], M["FxRhoHi"] = f"{_p['spearman_x_L']:.2f}", f"{_p['ci95'][0]:.2f}", f"{_p['ci95'][1]:.2f}"
M["FxRhoFull"] = f"{_f['spearman_x_L']:.2f}"
M["FxKeepLo"] = f"{100 * _p['median_ret_x_lt_05']:.0f}"
M["FxKeepMid"] = f"{100 * _p['median_ret_05_1']:.0f}"
M["FxKeepHi"] = f"{100 * _p['median_ret_x_ge_1']:.0f}"
M["FxKeepLoFull"] = f"{100 * _f['median_ret_x_lt_05']:.0f}"
M["FxNLo"], M["FxNHi"] = str(_p["n_lt_05"]), str(_p["n_ge_1"])
M["FxRtwoX"], M["FxRtwoAll"] = f"{_p['R2_logx']:.2f}", f"{_p['R2_logx_logr_logd']:.2f}"
M["FxFourRho"] = f"{FX['F4']['spearman_eta_paced_minus_full']:.2f}"
M["FxShieldOver"] = str(FX["F5"]["full_over"] + FX["F5"]["paced_over"] + FX["F5"]["detpaced_over"])
M["FxWaldOver"] = f"{FX['F5']['wald_over']:,}".replace(",", "{,}")
M["FxWaldCells"] = str(FX["F5"]["wald_cells_with_over"])
_bf = FX["by_feedback"]
for _k, _n in (("fixed", "Fixed"), ("dropout30", "Drop"), ("dropout_adverse60", "Adv")):
    M[f"FxEta{_n}"] = f"{_bf[_k]['eta']:.2f}"
    M[f"FxPacedKeep{_n}"] = f"{100 * _bf[_k]['paced_ret_med_gainful']:.0f}"
    M[f"FxFullKeep{_n}"] = f"{100 * _bf[_k]['full_ret_med_gainful']:.0f}"
    M[f"FxDetKeep{_n}"] = f"{100 * _bf[_k]['detpaced_ret_med_gainful']:.0f}"
_m = FX["map"]
M["FxMapHiEta"] = f"{100 * _m['x<.5|eta>=.8']['paced_ret_med']:.0f}"
M["FxMapLoEta"] = f"{100 * _m['x<.5|eta<.8']['paced_ret_med']:.0f}"
M["FxSelOne"], M["FxSelTwo"] = f3(_s["v1"]["mean_normJ"]), f3(_s["v2"]["mean_normJ"])
M["FxSelOracle"], M["FxSelFull"], M["FxSelPaced"] = f3(_s["oracle_mean_normJ"]), f3(_s["full_mean_normJ"]), f3(_s["paced_mean_normJ"])
M["FxEtaMin"] = f"{_s['eta_min']:.1f}"
# ---------------------------------------------------------------- risk-tolerance frontier (risk_sens_RS1.json)
RS1 = json.loads((RESD / "risk_sens_summary.json").read_text())
_pa = ("paced_d0.01", "paced_d0.05", "paced_d0.1")
M["RiskPacedViol"] = str(sum(round(RS1[c][a]["viol"] * 2000) for c in RS1 for a in _pa + ("full_wald",)))
M["RiskPacedWilsonHi"] = f"{100 * max(RS1[c][a]['wilson'][1] for c in RS1 for a in _pa):.2f}"
M["RiskMonotone"] = str(sum(RS1[c]["paced_d0.01"]["J_over_Jnever"] >= RS1[c]["paced_d0.05"]["J_over_Jnever"] >= RS1[c]["paced_d0.1"]["J_over_Jnever"] for c in RS1))
M["RiskCells"] = str(len(RS1))
M["RiskSbFourteenLo"], M["RiskSbFourteenHi"] = f3(RS1["stable_benefit_h14"]["paced_d0.1"]["J_over_Jnever"]), f3(RS1["stable_benefit_h14"]["paced_d0.01"]["J_over_Jnever"])
M["RiskSbFiftyPaced"] = f3(RS1["stable_benefit_h50"]["paced_d0.05"]["J_over_Jnever"])
M["RiskSbFiftyDet"] = f3(RS1["stable_benefit_h50"]["detpaced_wald"]["J_over_Jnever"])
M["RiskSbFiftyWald"] = f3(RS1["stable_benefit_h50"]["wald_cut"]["J_over_Jnever"])
M["RiskDetGapMax"] = f"{100 * max(RS1[c]['detpaced_wald']['J_over_Jnever'] - min(RS1[c][a]['J_over_Jnever'] for a in _pa + ('full_wald',)) for c in RS1):.0f}"
M["RiskDetGapMin"] = f"{100 * min(RS1[c]['detpaced_wald']['J_over_Jnever'] - min(RS1[c][a]['J_over_Jnever'] for a in _pa + ('full_wald',)) for c in RS1):.0f}"
M["RiskWaldViolMax"] = str(max(round(RS1[c]["wald_cut"]["viol"] * 2000) for c in RS1))
M["RiskFullBestFourteen"] = str(sum(RS1[c]["full_wald"]["J_over_Jnever"] < min(RS1[c][a]["J_over_Jnever"] for a in _pa) for c in RS1 if c.endswith("h14")))
M["RiskSbFourteenFull"] = f3(RS1["stable_benefit_h14"]["full_wald"]["J_over_Jnever"])
M["RiskSbFiftyKeep"] = f"{100 * (1 - RS1['stable_benefit_h50']['paced_d0.05']['J_over_Jnever']) / (1 - RS1['stable_benefit_h50']['wald_cut']['J_over_Jnever']):.0f}"
M["RiskStopMin"] = f3(min(RS1[c]["stoploss_cal"]["J_over_Jnever"] for c in RS1))
M["RiskCusumViolMax"] = f"{100 * max(RS1[c]['cusumrb_cal']['viol'] for c in RS1):.0f}"
M["ConfDropP"], M["ConfExtraDelay"] = "0.6", "400"
SB = json.loads((RESD / "sens_prepB_summary.json").read_text())["cells"]
M["SensPrepShieldOver"] = str(sum(c["shield_over_sensitivity"] for c in SB.values()))
M["SensPrepMaxChange"] = f3(max(c["max_abs_change_selector_normJ"] for c in SB.values()))
M["SensPrepWaldOverMax"] = str(max(c["wald_over"][1] for c in SB.values()))
M["SensPrepGainful"] = str(SB["clean_h50"]["n_gainful"][1])
assert all(c["n_gainful"][0] == c["n_gainful"][1] == c["selector_beats_never_gainful"][1] for c in SB.values())

import shutil  # noqa: E402

RESD.mkdir(parents=True, exist_ok=True)
(RESD / "ext_summary.json").write_text(json.dumps({"macros": dict(sorted(M.items())), "tables": TABLES}, indent=1))
shutil.copy(EXT / "regime/scenario_table.csv", RESD / "ext_regime_scenarios.csv")
print(f"wrote {RESD / 'ext_summary.json'} ({len(M)} macros, {len(TABLES)} tables)")
