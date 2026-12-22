"""Natural-delay case study (natural_delay_ND1.json): harm path H_t on the hotel stream with real label-release times.

The protocol's case-study pair is the one with the largest share of labels that never arrive in-episode; hotel_bookings A
and B tie (same rows), so both are shown, at h = 14, in the run (episode, seed) where Wald with cutoff reached its largest
harm. Every arm is re-run with the committed code and its peak harm is asserted equal to the stored result.

figures4papers house style (results panel with in-plot annotation, as in the VIGIL and Dispersion composites): shield in
blues, Wald in red_strong, the region inside the budget shaded green_1, monospace bold panel titles, a dark-red highlight
frame on the peak that crosses the budget and bold coloured callouts placed from the data.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "scripts/harmbudget/riskbudget"))
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from run_fair_comparators import arms, build  # noqa: E402
from schematic import MONO  # noqa: E402
from style import _fs, PALETTE as P, WIDTH, apply_style, panel_label, save  # noqa: E402

from shiftlab.harmbudget.riskbudget.metrics import harm_path  # noqa: E402
from shiftlab.harmbudget.riskbudget.real_streams import corruption_rng, make_real_spec, make_real_tape  # noqa: E402
from shiftlab.harmbudget.simulation import run_policy  # noqa: E402

RUN = ROOT / "outputs/harmbudget/riskbudget/tmlr_extension/natural_delay"
H, R = 14, 24.0
SHOW = {"wald_cut": ("Wald with cutoff (no pathwise guarantee)", P["red_strong"], "-", 1.2, 3),
        f"paced_wald_h{H}": ("shield, paced", "#79A6D8", (0, (3, 1.6)), 1.5, 5),
        f"full_wald_h{H}": ("shield, full sampling", P["blue_main"], "-", 2.0, 4)}

apply_style(7.5)
src = {a["name"]: a for a in arms()}
fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.45), sharey=True, gridspec_kw=dict(wspace=0.1))
fig.subplots_adjust(left=0.07, right=0.995, top=0.8, bottom=0.17)
for k, (ax, name) in enumerate(zip(axes, ("hotel_bookings__A", "hotel_bookings__B"))):
    b = json.loads((RUN / f"natural__{name}.json").read_text())
    sup_all = np.array(b["fields"]["sup_harm"], float)
    sup = sup_all[b["arms"].index("wald_cut")]  # (episode, seed)
    e, j = np.unravel_index(np.argmax(sup), sup.shape)
    seed = 5311000000 + int(j)
    z, dn = np.load(ROOT / f"data/confirmation_losses_w2/{name}.npz"), np.load(ROOT / f"data/natural_delay/{name}.npz")["dnat"]
    ep = b["index"][e]
    tape = make_real_tape(z["l0"][ep], z["l1"][ep], 100, "natural", corruption_rng(name, ep, "natural"), delays=dn[ep])
    spec = make_real_spec(100, "natural")
    ax.axhspan(-2, R, color=P["green_1"], lw=0, zorder=0)
    ax.axhline(R, color="black", lw=0.9, ls=(0, (4, 2)), zorder=1)
    paths = {}
    for a, (lab, col, ls, lw, zo) in SHOW.items():
        hp = harm_path(tape, run_policy(build(src[a], 2000, 100), tape, spec, seed), 5.0)
        assert abs(hp.max() - sup_all[b["arms"].index(a)][e, j]) < 1e-9, (name, a)  # same data as the stored run
        paths[a] = hp
        ax.plot(hp, color=col, ls=ls, lw=lw, label=lab, zorder=zo)
    never = (dn[ep] >= 2000 - np.arange(2000)).mean()
    ax.set_title(f"hotel bookings, pair {name[-1]}", fontsize=_fs(8.2), family=["Helvetica","Arial","DejaVu Sans"], fontweight="normal", loc="left", pad=22)
    ax.text(0, 1.035, f"episode {ep}; {100 * never:.0f}% of labels pending at episode end", transform=ax.transAxes,
            fontsize=_fs(6.6), color=P["grey"], va="bottom")
    ax.set_xlabel("round $t$", labelpad=1.5)
    ax.set_xlim(0, 2000); ax.set_ylim(-1.5, 33)
    ax.tick_params(length=2.5, pad=1.5)
    panel_label(ax, "ab"[k], dx=-0.075 if k == 0 else -0.06, dy=1.1)
    w, s = paths["wald_cut"], paths[f"full_wald_h{H}"]
    if w.max() > R:  # highlight the crossing: dark-red frame on the excursion, red callout, blue note on the shield
        above = np.where(w > R)[0]
        t0, t1, tp = above[0], above[-1], int(np.argmax(w))
        ax.add_patch(FancyBboxPatch((t0 - 40, R - 0.6), t1 - t0 + 80, w.max() - R + 1.8, boxstyle="round,pad=0,rounding_size=12",
                                    fc="none", ec="#8B1E1E", lw=1.3, zorder=6, mutation_aspect=1 / 60))
        ax.text(t1 + 70, w.max() + 0.2, f"Wald peaks at {w.max():.0f} > $R$", color=P["red_strong"], fontsize=_fs(7.2),
                fontweight="normal", va="center", ha="left", zorder=7)
    if s.max() > 3:  # shield deploys: note above its plateau at the right, clear of the Wald trace
        ax.text(1990, s.max() + 0.8, f"shield holds at {s.max():.0f}", color=P["blue_main"], fontsize=_fs(7.2), ha="right", va="bottom", zorder=7)
    else:            # shield never deploys: note at the left, before the Wald trace starts
        ax.text(30, s.max() + 1.2, "shield at 0", color=P["blue_main"], fontsize=_fs(7.2), ha="left", va="bottom", zorder=7)
    ax.text(1990, R + 0.5, f"budget $R={R:.0f}$", ha="right", va="bottom", fontsize=_fs(6.6))
axes[0].set_ylabel("harm $H_t$", labelpad=2)
hs, ls_ = axes[0].get_legend_handles_labels()
order = [2, 1, 0]
fig.legend([hs[i] for i in order], [ls_[i] for i in order], loc="upper right", ncol=3, fontsize=_fs(6.8), bbox_to_anchor=(0.995, 1.09),
           handlelength=2.2, columnspacing=1.2)
save(fig, "natural_delay")
print("natural_delay ok")
