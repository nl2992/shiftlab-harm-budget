"""Appendix figure: full per-regime exceedance heatmap and real-stream counts (all arms)."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from style import _fs, PALETTE as P, WIDTH, apply_style, panel_label, save
from viol_data import *

apply_style(8)
# declutter: keep regimes where any arm exceeds .10 (or a shield arm is non-zero); fold the quiet ones into one summary row
QUIET = 0.10
keep = [i for i in range(M.shape[0]) if M[i, :5].max() >= QUIET or M[i, 5:].max() > 0]
quiet_o = [i for i in range(len(orig)) if i not in keep]
quiet_s = [i for i in range(len(orig), M.shape[0]) if i not in keep]
rows_o = [i for i in keep if i < len(orig)]; rows_s = [i for i in keep if i >= len(orig)]
sel = rows_o + ([-1] if quiet_o else []) + rows_s + ([-2] if quiet_s else [])
M_full, order_full = M, list(order)
M = np.array([M_full[i] if i >= 0 else M_full[quiet_o if i == -1 else quiet_s].max(0) for i in sel])
order = [order_full[i] if i >= 0 else ("__q1" if i == -1 else "__q2") for i in sel]
n_orig_rows = len(rows_o) + (1 if quiet_o else 0)
nq = {"__q1": len(quiet_o), "__q2": len(quiet_s)}
fig = plt.figure(figsize=(WIDTH, 3.8))
gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1], wspace=0.42, left=0.2, right=0.965, top=0.8, bottom=0.2)
ax = fig.add_subplot(gs[0]); bx = fig.add_subplot(gs[1])
cmap = LinearSegmentedColormap.from_list("w2r", ["#FFFFFF", P["red_1"], P["red_strong"], "#5E1B1A"])
im = ax.pcolormesh(np.arange(M.shape[1] + 1) - 0.5, np.arange(M.shape[0] + 1) - 0.5, M, cmap=cmap, vmin=0, vmax=1, edgecolors="face", linewidth=0.3, rasterized=False)
ax.set_xlim(-0.5, M.shape[1] - 0.5); ax.set_ylim(M.shape[0] - 0.5, -0.5)
ax.set_xticks(range(len(cols))); ax.set_xticklabels([c[2] for c in cols], fontsize=_fs(5.6), rotation=40, ha="left", rotation_mode="anchor")
ax.xaxis.tick_top(); ax.tick_params(axis="x", length=0)
RENAME = {"expensive_switch": "high switch fee", "dropout_adverse": "adverse dropout"}  # names used in the text
lab = lambda g: (f"{nq[g]} other regime{'s' if nq[g] != 1 else ''} (max shown)" if g in nq else RENAME.get(g, g.replace("_", " ")))
ax.set_yticks(range(len(order))); ax.set_yticklabels([("* " if g in stress and g not in nq else "") + lab(g) for g in order], fontsize=_fs(6.8))
for t, g in zip(ax.get_yticklabels(), order):
    if g in nq: t.set_style("italic"); t.set_color(P["grey"])
    elif g in stress: t.set_color(P["red_strong"])
ax.tick_params(axis="y", length=0, pad=2)
for s in ax.spines.values(): s.set_visible(False)
ax.axhline(n_orig_rows - 0.5, color=P["dark"], lw=0.8)
ax.axvline(4.5, color=P["dark"], lw=0.8)
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        v = M[i, j]
        if v >= 0.1: ax.text(j, i, f"{v:.2f}".lstrip("0"), ha="center", va="center", fontsize=_fs(6.5), color="white" if v > 0.45 else P["dark"])
        elif j >= 5: ax.text(j, i, f"{v:.3f}".lstrip("0") if v > 0 else "0", ha="center", va="center", fontsize=_fs(6.5), color=P["dark"])
cax = fig.add_axes([0.2, 0.085, 0.28, 0.018])
cb = fig.colorbar(im, cax=cax, orientation="horizontal"); cb.set_label("exceedance rate of $R$=20 (runs above $R$ / 1,000)", fontsize=_fs(7))
cb.outline.set_visible(False); cb.solids.set_rasterized(False); cb.solids.set_edgecolor("face"); cb.ax.tick_params(labelsize=_fs(6.5), length=2)
ax.text(0.5, -0.045, "", transform=ax.transAxes)

# (b)
x = np.arange(len(conds)); w = 0.115
for i, (a, lbl, col, mk) in enumerate(rarms):
    xs = x + (i - 3) * w
    bx.vlines(xs, 0, cnt[a], color=col, lw=1.2)
    bx.scatter(xs, cnt[a], color=col, marker=mk, s=26, zorder=3, label=lbl)
for k in range(len(conds)):  # one shared label over the two shield arms when both are zero
    if not cnt["f3_pi1_h14"][k] and not cnt["f3v2d_h14"][k]:
        bx.text(x[k] + 2.5 * w, 40, "both 0", ha="center", va="bottom", rotation=90, fontsize=_fs(7), color=P["blue_main"])
bx.set_xticks(x); bx.set_xticklabels(["clean", "adverse\ndropout", "adverse\ndelay"])
bx.set_ylabel(f"runs above $R$=24 (of {tot[0]:,})")
bx.set_ylim(0, 1250); bx.set_yticks(range(0, 1201, 200)); bx.set_xlim(-0.55, 2.55)
bx.legend(loc="upper center", ncol=2, fontsize=_fs(7), bbox_to_anchor=(0.45, -0.2), columnspacing=0.8, handletextpad=0.2, borderaxespad=0)
TY = 0.985  # one baseline for both panel letters and titles
for axx, letter, title, dx in ((ax, "a", "simulation, registered run ($R$=20)", 0.13), (bx, "b", "real streams ($R$=24)", 0.09)):
    x0 = axx.get_position().x0 - dx
    fig.text(x0, TY, letter, fontsize=_fs(10), fontweight="normal", va="baseline", ha="left")
    fig.text(x0 + 0.03, TY, title, fontsize=_fs(8), va="baseline", ha="left")
save(fig, "violations_full")
print("tot runs", tot); print({a: v for a, v in cnt.items()})
print("worst per col", dict(zip([c[0] for c in cols], M.max(0).round(3))), "pooled", dict(zip([c[0] for c in cols], M.mean(0).round(4))))
