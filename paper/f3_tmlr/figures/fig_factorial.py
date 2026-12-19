"""Factorial exposure study FX1: share of Wald's gain kept against x, the (x, eta) map, and feedback mechanisms."""
import matplotlib.pyplot as plt
import numpy as np

from style import _fs, PALETTE as P, RES, WIDTH, apply_style, load_json, panel_label, save

apply_style(8)
S = load_json(RES / "factorial_summary.json")
C = [c for c in S["cells"] if c["gainful"]]
fig = plt.figure(figsize=(WIDTH, 2.9))
gs = fig.add_gridspec(1, 3, width_ratios=[1.2, 1.2, 1.25], wspace=0.55)

# a: paced retention vs x, fixed feedback; colour by h, marker by r
ax = fig.add_subplot(gs[0])
ax.axvspan(0.009, 0.5, color=P["green_1"], zorder=0, lw=0)
hc = {14: P["blue_main"], 50: P["blue_secondary"], 100: "#9EC1E6"}
rm = {0.1: "o", 0.25: "s", 0.5: "^"}
for c in C:
    if c["feedback"] != "fixed":
        continue
    ax.scatter(c["x"], np.clip(c["paced_ret"], -0.6, 1.1), s=16, marker=rm[c["r"]], c=hc[c["h"]], edgecolors="k", linewidths=0.35, zorder=3)
ax.axhline(0, color=P["grey"], lw=0.7, ls=":")
ax.axvline(0.5, color=P["dark"], lw=0.7, ls="--")
ax.set_xscale("log")
ax.set_xlim(0.009, 4)
ax.set_ylim(-0.65, 1.3)
ax.set_yticks([-0.5, 0, 0.5, 1])
ax.set_xlabel("exposure ratio x = rd/h")
ax.set_ylabel("share of Wald's gain kept (paced)")
ax.text(0.011, 1.27, f"x < .5: median {S['F_paced']['median_ret_x_lt_05']:.0%}", fontsize=_fs(6), color=P["blue_main"], fontweight="normal", va="top", bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.8), zorder=8)
ax.text(0.0115, -0.6, f"Spearman = {S['F_paced']['spearman_x_L']:.2f}", fontsize=_fs(5.6), color=P["dark"], bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.8), zorder=8)
hh = [ax.scatter([], [], c=col, marker="o", edgecolors="k", linewidths=0.35, s=16, label=f"h = {h}") for h, col in hc.items()]
rh = [ax.scatter([], [], c="white", marker=m, edgecolors="k", linewidths=0.6, s=16, label=f"r = {r:g}") for r, m in rm.items()]
ax.legend(handles=[v for p in zip(hh, rh) for v in p], frameon=False, fontsize=_fs(6.6), loc="upper center", bbox_to_anchor=(0.45, -0.2), handletextpad=0.1, labelspacing=0.2, ncol=3, columnspacing=0.8)
panel_label(ax, "a", dx=-0.12)
ax.set_title("fixed delay, crossed", fontsize=_fs(7.6), loc="left", pad=8)

# b: (x, eta) map of median paced retention
ax = fig.add_subplot(gs[1])
xb, eb = ["x<.5", ".5<=x<1", "x>=1"], ["eta>=.8", "eta<.8"]
M = np.array([[S["map"][f"{x}|{e}"]["paced_ret_med"] for x in xb] for e in eb])
N = np.array([[S["map"][f"{x}|{e}"]["n"] for x in xb] for e in eb])
cmap = plt.matplotlib.colors.LinearSegmentedColormap.from_list("g", ["#F6CFCB", "#FFFFFF", P["green_3"]])
ax.imshow(M, cmap=cmap, vmin=-1, vmax=1, aspect="auto")
for i in range(2):
    for j in range(3):
        ax.text(j, i, f"{M[i, j]:.0%}\nn={N[i, j]}", ha="center", va="center", fontsize=_fs(6.8), fontweight="normal" if M[i, j] > 0.5 else "normal")
ax.set_xticks(range(3), ["x < .5", ".5–1", "x ≥ 1"], fontsize=_fs(6.8))
ax.set_xlabel("exposure ratio x", fontsize=_fs(7.2), labelpad=2)
ax.set_ylabel("feedback availability η", fontsize=_fs(6.4), labelpad=6)
ax.set_yticks(range(2), ["η ≥ .8", "η < .8"], fontsize=_fs(6.8))
for sp in ax.spines.values():
    sp.set_visible(False)
ax.tick_params(length=0)
ax.set_title("operating map (x, η)", fontsize=_fs(7.6), loc="left", pad=8)
panel_label(ax, "b", dx=-0.25)

# c: by feedback mechanism, median share kept on gainful cells
ax = fig.add_subplot(gs[2])
fbs = [("fixed", "fixed\ndelay"), ("dropout_adverse60", "adverse\ndrop."), ("dropout30", "indep.\ndrop.")]
arms = [("paced", "paced", P["teal"]), ("full", "full sampling", P["blue_main"]), ("detpaced", "worst-case reserve", P["violet"])]
w = 0.26
for k, (a, lab, col) in enumerate(arms):
    v = [S["by_feedback"][f][f"{a}_ret_med_gainful"] for f, _ in fbs]
    ax.bar(np.arange(3) + (k - 1) * w, v, w, color=col, edgecolor="k", lw=0.5, label=lab)
ax.set_xticks(range(3), [l for _, l in fbs], fontsize=_fs(6.6))
for i, (f, _) in enumerate(fbs):
    ax.text(i, 0.82, f"η={S['by_feedback'][f]['eta']:.2f}", ha="center", fontsize=_fs(6.3), color=P["grey"])
ax.set_ylim(0, 1.3)
ax.set_yticks([0, 0.25, 0.5, 0.75])
ax.set_ylabel("median share of Wald's gain kept")
ax.legend(frameon=False, fontsize=_fs(6.2), loc="upper center", bbox_to_anchor=(0.5, 1.02), handlelength=1, ncol=1, labelspacing=0.15)
ax.set_title("feedback mechanism", fontsize=_fs(7.6), loc="left", pad=8)
panel_label(ax, "c", dx=-0.2)
save(fig, "factorial")
