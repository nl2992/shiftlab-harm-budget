import matplotlib.patheffects as pe
"""Cross-family real-data comparison over the confirmation and its extensions (results/riskbudget/confirmation_summary_pooled4.json).

(a) Cost relative to never switching for every stream-pair at the primary cell (clean feedback, h = 50, B = 200), grouped
    by application family: the label-free selector (shield) beside Wald with cutoff. CTU-13 and UNSW-NB15 form the network
    security family, as in the text. Pairs whose ratio is undefined at this cell are listed in the caption.
(b) Runs above the budget summed over the six registered cells, per method, with the number of pairs on which the method
    cost less than never switching at the primary cell.
figures4papers house style: shield blue, comparators red, never neutral; black edges; values printed on the bars.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from style import _fs, PALETTE as P, RES, WIDTH, apply_style, load_json, panel_label, save

apply_style(7.5)
D = load_json(RES / "confirmation_summary_pooled4.json")
FAM = {"network intrusion": "security"}
ORDER = ["industrial", "security", "chemical sensing", "hospitality", "text", "transport", "public safety", "civic services"]
NAME = {"security": "network\nsecurity", "hospitality": "hospi-\ntality", "chemical sensing": "chemical\nsensing", "public safety": "public\nsafety",
        "civic services": "civic\nservices"}
pairs = [dict(r, fam=FAM.get(r["family"], r["family"])) for r in D["pairs_primary"]]
assert {p["fam"] for p in pairs} == set(ORDER) and len(ORDER) == 8
undefined = [p["name"] for p in pairs if p["selector_normJ"] is None]

fig = plt.figure(figsize=(WIDTH, 2.9))
gs = fig.add_gridspec(1, 2, width_ratios=[2.9, 1], wspace=0.6, left=0.075, right=0.985, top=0.86, bottom=0.2)
ax = fig.add_subplot(gs[0])
xpos, ticks, seps = {}, [], []
SLOT, STEP = 1.85, 0.42                      # minimum family slot width, spacing between pairs
x0 = 0.0
for f in ORDER:
    ps = sorted([p for p in pairs if p["fam"] == f and p["selector_normJ"] is not None], key=lambda p: p["name"])
    w = max(SLOT, len(ps) * STEP + 0.3)
    c = x0 + w / 2
    for i, p in enumerate(ps):
        xpos[p["name"]] = c + (i - (len(ps) - 1) / 2) * STEP
    ticks.append((c, f))
    x0 += w
    seps.append(x0)
for sx in seps[:-1]:
    ax.axvline(sx, color=P["neutral"], lw=0.6, zorder=0)
x = x0
ax.axhline(1.0, color="black", lw=0.9, ls=(0, (4, 2)), zorder=1)
ax.text(x - 0.1, 0.975, "never switch", ha="right", va="top", fontsize=_fs(6.5))
for p in pairs:
    if p["name"] not in xpos:
        continue
    xx, s, w = xpos[p["name"]], p["selector_normJ"], p["wald_cut_normJ"]
    ax.plot([xx, xx], [s, w], color=P["grey"], lw=0.7, zorder=2)
    ax.scatter(xx, w, marker="D", s=16, fc=P["red_strong"], ec="black", lw=0.5, zorder=3)
    ax.scatter(xx, s, marker="o", s=22, fc=P["blue_main"], ec="black", lw=0.5, zorder=4)
    if p["gainful"]:
        lab = p["name"].replace("__", " ").replace("_", "-").replace("unsw-nb15", "UNSW-NB15").replace("metropt3", "MetroPT-3").replace("cic-ids2017", "CIC-IDS2017")
        ax.text(xx + 0.32, s - (0.035 if "MetroPT-3 A" in lab else 0), lab, fontsize=_fs(6.5), va="center", ha="left", color=P["blue_main"], path_effects=[pe.withStroke(linewidth=2, foreground="white")])
ax.set_xticks([t for t, _ in ticks]); ax.set_xticklabels([NAME.get(f, f) for _, f in ticks], fontsize=_fs(4.6))
ax.tick_params(axis="x", length=0, pad=3); ax.tick_params(axis="y", length=2.5, pad=1.5)
ax.set_xlim(0, x)
ax.set_ylabel("cost relative to never, $J/J_{\\rm never}$", labelpad=2)
ax.set_ylim(0.28, 1.22)

ax.legend(handles=[Line2D([], [], ls="", marker="o", ms=4.6, mfc=P["blue_main"], mec="black", mew=0.5, label="shield (label-free selector)"),
                   Line2D([], [], ls="", marker="D", ms=4, mfc=P["red_strong"], mec="black", mew=0.5, label="Wald with cutoff (no pathwise guarantee)")],
          loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=1, fontsize=_fs(5.6), handletextpad=0.3, columnspacing=1.0, borderaxespad=0.1)
panel_label(ax, "a", dx=-0.1, dy=1.02)

# (b) runs over R over the six cells
ARMS = [("selector", "shield, selector", "b"), ("full_wald", "shield, full", "b"), ("paced_wald", "shield, paced", "b"),
        ("detpaced_wald", "worst-case reserve", "v"), ("stoploss_cal", "stop-loss, calibr.", "r"), ("wald_cut", "Wald with cutoff", "r"),
        ("stoploss", "stop-loss", "r"), ("cusumrb_cal", "CUSUM rollb., calibr.", "r")]
prim = D["cells"]["clean_h50"]
tot = {a: sum(c[a]["runs_over_R"] for c in D["cells"].values()) for a, _, _ in ARMS}
bx = fig.add_subplot(gs[1])
ys = list(range(len(ARMS)))[::-1]
vmax = max(tot.values())
for y, (a, lab, k) in zip(ys, ARMS):
    col = {"b": P["blue_main"], "v": P["violet"], "r": P["red_strong"]}[k]
    v = tot[a]
    bx.barh(y, v, color=col, height=0.62, edgecolor="black", linewidth=0.5)
    bx.text(v + 0.03 * vmax, y, f"{v:,}", va="center", fontsize=_fs(6.4), color=col, fontweight="normal" if v == 0 else "normal")
    bx.text(1.88 * vmax, y, f"{prim[a]['beats_never']}", va="center", ha="right", fontsize=_fs(6.4), color=P["dark"])
bx.text(1.88 * vmax, len(ARMS) - 0.45, "cheaper than never", ha="right", va="bottom", fontsize=_fs(6.4), color=P["grey"], style="italic")
bx.set_ylim(-0.55, len(ARMS) - 0.05)
bx.set_yticks(ys); bx.set_yticklabels([l for _, l, _ in ARMS], fontsize=_fs(6.6))
bx.set_xlim(0, 1.9 * vmax); bx.set_xticks([0, 4000, 8000]); bx.set_xticklabels(["0", "4k", "8k"])
bx.tick_params(axis="y", length=0, pad=2); bx.tick_params(axis="x", length=2.5, pad=1.5)
bx.set_xlabel("runs above $R$, six cells", labelpad=1.5)
panel_label(bx, "b", dx=-0.62, dy=1.02)
bx.text(-0.5, 1.02, f"budget compliance, all {len(pairs)} pairs", transform=bx.transAxes, fontsize=_fs(7.8), va="bottom", ha="left")
save(fig, "cross_family")
print("cross_family ok; undefined at primary cell:", undefined, {a: tot[a] for a in tot})
