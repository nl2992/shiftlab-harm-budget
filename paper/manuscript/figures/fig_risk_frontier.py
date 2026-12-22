"""Risk-tolerance frontier (risk_sens_RS1.json): mean cost J/J(never) against the 99th percentile of the run's peak harm,
per regime (columns) and headroom (rows), every budget-respecting method plus Wald and never switching.

figures4papers house style: shield arms in blues (full sampling blue_main; paced delta = .01/.05/.10 as a light-to-dark
blue ramp, the repo's alpha-ablation pattern), comparators in reds, worst-case reserve violet, never neutral; black marker
edges; the region inside the budget shaded green_1; one figure legend under the grid. Points beyond 1.3 R are drawn at the axis
edge as a right-pointing marker with their value. Data: results/riskbudget/risk_sens_summary.json (analyze_risk_sens.py).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from style import _fs, PALETTE as P, RES, WIDTH, apply_style, load_json, panel_label, save

apply_style(7.5)
S = load_json(RES / "risk_sens_summary.json")
REGS = [("stable_benefit", "stable benefit"), ("harmful_reversal", "harmful reversal"), ("adverse_delay", "adverse delay"),
        ("adverse_dropout", "adverse dropout")]
# arm -> (label, face, marker, size, edge)
ARMS = {
    "never": ("never switch", P["neutral"], "s", 26, "black"),
    "wald_cut": ("Wald with cutoff (no pathwise guarantee)", P["red_strong"], "D", 22, "black"),
    "stoploss_cal": ("stop-loss, calibrated", P["red_2"], "v", 30, "black"),
    "cusumrb_cal": ("CUSUM rollback, calibrated", P["red_1"], "P", 34, P["red_strong"]),
    "detpaced_wald": ("worst-case reserve", P["violet"], "s", 26, "black"),
    "paced_d0.1": ("shield, paced δ = .10", "#3775BA", "^", 32, "black"),
    "paced_d0.05": ("shield, paced δ = .05", "#79A6D8", "^", 32, "black"),
    "paced_d0.01": ("shield, paced δ = .01", "#C3D8F0", "^", 32, "black"),
    "full_wald": ("shield, full sampling (δ = 0)", P["blue_main"], "o", 32, "black"),
}

def draw(h, name, legend):
    fig = plt.figure(figsize=(WIDTH, 2.35 if not legend else 3.35))
    top, bottom = (0.86, 0.22) if not legend else (0.88, 0.43)
    gs = fig.add_gridspec(1, 4, wspace=0.16, left=0.075, right=0.985, top=top, bottom=bottom)
    R = 10 + h
    xmax = 1.3 * R
    ys = [v["J_over_Jnever"] for rg, _ in REGS for v in S[f"{rg}_h{h}"].values()]
    ylo, yhi = min(ys) - 0.04, max(ys) + 0.04
    for c, (rg, title) in enumerate(REGS):
        ax = fig.add_subplot(gs[0, c])
        d = S[f"{rg}_h{h}"]
        ax.axvspan(0, R, color=P["green_1"], zorder=0, lw=0)
        ax.axvline(R, color="black", lw=0.9, ls=(0, (4, 2)), zorder=1)
        for a, (lab, fc, mk, sz, ec) in ARMS.items():
            x, y = d[a]["q99"], d[a]["J_over_Jnever"]
            if x > xmax:
                ax.scatter(xmax, y, marker=">", s=sz, fc=fc, ec=ec, lw=0.6, zorder=4, clip_on=False)
                ax.text(xmax - 0.07 * R, y, f"{x:.0f}", ha="right", va="center", fontsize=_fs(6.5), color=P["red_strong"])
            else:
                ax.scatter(x, y, marker=mk, s=sz, fc=fc, ec=ec, lw=0.6, zorder=4 if a != "full_wald" else 5)
        ax.set_xlim(-0.04 * R, xmax)
        ax.set_ylim(ylo, yhi)
        ax.tick_params(length=2.5, pad=1.5)
        ax.set_title(title, fontsize=_fs(7.8), pad=4)
        if c == 0:
            ax.set_ylabel("J / J(never)", labelpad=2)
        else:
            ax.set_yticklabels([])
        if c == 3:
            ax.text(R * 0.97, ylo + 0.04 * (yhi - ylo), f"R = {R}", ha="right", va="bottom", fontsize=_fs(6.4))
        if c == 0:
            panel_label(ax, "a" if h == 14 else "b", dx=-0.42, dy=1.12)
    fig.text(0.53, bottom - 0.12, f"99th percentile of the run's peak harm (h = {h})", ha="center", va="center", fontsize=_fs(7.5))
    if legend:
        hs = [Line2D([], [], ls="", marker=mk, ms=5.2, mfc=fc, mec=ec, mew=0.6, label=lab) for a, (lab, fc, mk, sz, ec) in reversed(list(ARMS.items()))]
        hs.append(Line2D([], [], color="black", lw=0.9, ls=(0, (4, 2)), label="budget R = 2k + h"))
        hs.append(plt.Rectangle((0, 0), 1, 1, fc=P["green_1"], ec="none", label="inside the budget"))
        fig.legend(handles=hs, loc="upper center", bbox_to_anchor=(0.53, 0.27), ncol=3, fontsize=_fs(6.8), handletextpad=0.4,
                   labelspacing=0.5, columnspacing=1.2, borderaxespad=0, frameon=False)
    save(fig, name)


draw(14, "risk_frontier", True)
draw(50, "risk_frontier_h50", False)
print("risk_frontier ok")
