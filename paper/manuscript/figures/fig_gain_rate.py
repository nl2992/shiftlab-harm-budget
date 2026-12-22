"""Gain-rate study GR1: cost of the paced shield against the exposure ratio x and the gain rate mu, and held-out error of the explanatory models."""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from style import _fs, PALETTE as P, RES, WIDTH, apply_style, load_json, panel_label, save

apply_style(7.5)
S = load_json(RES / "gain_rate_summary.json")
mus = sorted(S["gain_levels"], reverse=True)
xs = S["x_levels"]
cmap = LinearSegmentedColormap.from_list("cost", [P["blue_main"], "#FFFFFF", P["red_strong"]])
norm = TwoSlopeNorm(vmin=0.6, vcenter=1.0, vmax=1.1)
fig = plt.figure(figsize=(WIDTH, 2.8))
gs = fig.add_gridspec(1, 5, width_ratios=[1, 1, 1, 0.55, 1.2], wspace=0.22)
titles = {"fixed": "Fixed delay", "dropout30": "30% dropout", "dropout_adverse60": "Adverse dropout"}
for k, (f, t) in enumerate(titles.items()):
    ax = fig.add_subplot(gs[k])
    M = np.array([[S["grid"][f][f"{m:g}|{x:g}"]["ratio_paced"] for x in xs] for m in mus])
    ax.imshow(M, cmap=cmap, norm=norm, aspect="auto")
    for i, m in enumerate(mus):
        for j, x in enumerate(xs):
            ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=_fs(4.6), color=P["dark"])
    ax.set_xticks(range(len(xs)), [f"{x:g}" for x in xs])
    ax.set_yticks(range(len(mus)), [f"{m:g}" for m in mus] if k == 0 else [])
    ax.set_xlabel("exposure ratio $x$")
    if k == 0:
        ax.set_ylabel(r"gain rate $\mu$")
    ax.set_title(t, loc="left", fontsize=_fs(8), x=0.02)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, axis="y"); ax.tick_params(length=0, axis="x", labelsize=_fs(5.6))
    panel_label(ax, "abc"[k], -0.02 if k else -0.28, 1.12)
ax = fig.add_subplot(gs[4])
labs = ["null", "1/h", "x", "x, $\\eta$", "x, $\\eta$, $\\mu$", "x, $\\eta$, $\\hat{\\mu}_{50}$"]
m = S["models"]["primary"]
vals = [m["M0"], m["M1"], m["M2"], m["M3"], m["M4"], m["M4hat_50"]]
cols = [P["neutral"], P["neutral"], P["neutral"], P["blue_secondary"], P["blue_main"], P["teal"]]
ax.barh(range(len(vals))[::-1], vals, color=cols, height=0.65)
for i, v in zip(range(len(vals))[::-1], vals):
    ax.text(v + 0.006, i, f"{v:.2f}", va="center", fontsize=_fs(6.4))
ax.set_yticks(range(len(vals))[::-1], labs)
ax.set_xlim(0, max(vals) * 1.22)
ax.set_xlabel("held-out MAE of $L$")
ax.set_title("Explanatory models", loc="left", fontsize=_fs(8), x=-0.5)
panel_label(ax, "d", -0.58, 1.12)
save(fig, "gain_rate")
