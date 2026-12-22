"""Figure (extension): registered regime study (k = 5, T = 2000, label-scarce base; 100 seeds per scenario).

(a) E1: median share of Wald's gain kept against exposure x = r d / h, full vs paced and the better of the two.
(b) E2: paced shield, median share kept against the label budget B at three exposure levels.
Data: results/riskbudget/ext_regime_scenarios.csv (copied by export_ext_summary.py from the regime run).
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib.pyplot as plt
from style import _fs, ARM_STYLE, PALETTE as P, RES, WIDTH, apply_style, panel_label, save

rows = list(csv.DictReader(open(RES / "ext_regime_scenarios.csv")))
gain = [r for r in rows if r["gainful"] == "True"]

apply_style(8.5)
fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.6), gridspec_kw=dict(wspace=0.28, left=0.09, right=0.985, top=0.8, bottom=0.19))
e1 = [r for r in gain if r["exp"] == "E1"]
xs = sorted({float(r["x"]) for r in e1})
for key, arm in (("full", "f3_pi1"), ("paced", "f3v2d")):
    lab, col, mk = ARM_STYLE[arm]
    a.plot(xs, [np.median([float(r[f"{key}_ret"]) for r in e1 if float(r["x"]) == x]) for x in xs], color=col, marker=mk, ms=5, mfc="white", mew=1.4, label=lab)
a.plot(xs, [np.median([max(float(r["full_ret"]), float(r["paced_ret"])) for r in e1 if float(r["x"]) == x]) for x in xs],
       color=P["dark"], ls=":", lw=1.2, label="better of the two")
a.axvline(0.5, color=P["grey"], lw=0.8, ls="--")
a.axhline(0, color=P["dark"], lw=0.7)
a.set_xscale("log")
a.set_xticks(xs)
a.set_xticklabels([f"{x:g}" for x in xs])
a.set_xlabel("exposure ratio $x = rd/h$")
a.set_ylabel("share of Wald's gain kept")
a.legend(loc="upper right", bbox_to_anchor=(1.0, 1.0), handlelength=1.3, fontsize=_fs(5.8), borderaxespad=0.2, labelspacing=0.3)
MONO = dict(loc="left", fontsize=_fs(8), pad=8, family=["Helvetica", "Arial", "DejaVu Sans"], fontweight="normal")
a.set_title("exposure sweep", **MONO)
panel_label(a, "a", -0.0, 1.2)

e2 = [r for r in gain if r["exp"] == "E2"]
Bs = sorted({int(r["B"]) for r in e2})
for x, col in ((0.25, P["dark"]), (1.0, P["blue_secondary"]), (2.0, P["red_strong"])):
    ys = [np.median([float(r["paced_ret"]) for r in e2 if float(r["x"]) == x and int(r["B"]) == B] or [np.nan]) for B in Bs]
    b.plot(Bs, ys, color=col, marker="s", ms=4.5, mfc="white", mew=1.3, label=f"$x={x:g}$")
b.axhline(0, color=P["dark"], lw=0.7)
b.set_xscale("log")
b.set_xticks(Bs)
b.set_xticklabels([str(B) for B in Bs])
b.set_xlabel("label budget $B$ ($T=2000$)")
b.set_ylabel("share kept, paced shield")
b.set_yticks(np.arange(-0.4, 1.01, 0.2))
b.legend(loc="center left", bbox_to_anchor=(0.5, 0.55), fontsize=_fs(7.5), borderaxespad=0.2, labelspacing=0.3)
b.set_title("label budget, paced shield", **MONO)
panel_label(b, "b", -0.0, 1.2)
save(fig, "ext_regime")
