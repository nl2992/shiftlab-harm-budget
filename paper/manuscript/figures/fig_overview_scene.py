"""Figure 1 (overview), one vector canvas in the figures4papers process-figure style: numbered stages, round cells with
a gradient 'challenger deployed' band and fee coins, a column chart of the shield's account W_t aligned under the rounds
(the last column crosses the budget R and is boxed in dark red), tinted callouts and gradient bars. Sizes in panel (a) are
schematic; panel (b) is drawn from the result files (values asserted against tables/reserve_macros.tex)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
from schematic import CALLOUT, MONO, OUTLINE, cell, cut_sheet, frame, macros, mono, paste, rich, takeaway_arrow
from style import PALETTE as P, apply_style

HERE = Path(__file__).resolve().parent
apply_style(8)
W, H = 6.5, 3.95
fig = plt.figure(figsize=(W, H), dpi=300)
ov = fig.add_axes([0, 0, 1, 1]); ov.set_xlim(0, W); ov.set_ylim(0, H); ov.axis("off")
robot, envelope, shield, stop = cut_sheet(HERE / "assets_raw" / "icons2_sheet.png", rows=1, cols=4)
BLUE, RED, GREEN, GOLD = P["blue_main"], P["red_strong"], "#3F7F3B", "#E8B93C"
kw = lambda c: dict(weight="normal", color=c)


def grad(poly, c0, c1, horizontal=True, z=3):
    """Fill a patch with a two-colour linear gradient (clipped image)."""
    ax = ov
    ax.add_patch(poly)
    x0, y0, x1, y1 = poly.get_path().get_extents().transformed(poly.get_patch_transform()).extents
    g = np.linspace(0, 1, 128)
    g = g.reshape(1, -1) if horizontal else g.reshape(-1, 1)
    im = ax.imshow(g, extent=(x0, x1, y0, y1), origin="lower", aspect="auto", zorder=z,
                   cmap=LinearSegmentedColormap.from_list("g", [c0, c1]))
    im.set_clip_path(poly)
    poly.set_facecolor("none"); poly.set_zorder(z + 0.1)


def badge(x, y, n, c=BLUE):
    ov.add_patch(Circle((x, y), 0.085, fc=c, ec="white", lw=0.8, zorder=9))
    ov.text(x, y - 0.004, str(n), fontsize=6.6, color="white", ha="center", va="center", zorder=10, fontweight="bold")


# ---- panel letters and claim
ov.text(0.04, H - 0.14, "a", fontsize=16.5, va="center")
ov.text(4.58, H - 0.14, "b", fontsize=16.5, va="center")
ov.add_patch(FancyBboxPatch((0.3, 3.64), 4.1, 0.26, boxstyle="round,pad=0,rounding_size=0.07", fc="#F1F1F1", ec=OUTLINE, lw=0.9, ls=(0, (5, 2.5))))
rich(ov, 2.35, 3.77, [("Labels arrive late: the shield books ", {}), ("pending feedback", kw(BLUE)), (" at its worst case.", {})], fs=8.4, ha="center")

# ---- stage 1: the rounds
X0, CW_, CG, CH_ = 1.58, 0.235, 0.02, 0.18
cx = lambda i: X0 + (i - 1) * (CW_ + CG)
rows = {"round": 3.0, "dep": 2.77, "lab": 2.54}
badge(0.17, 3.38, 1)
paste(ov, robot, 0.45, 3.1, 0.36)
mono(ov, 0.34, 3.09, "switch now?", fs=6.6, ha="left")
paste(ov, envelope, 0.45, 2.55, 0.26)
for name, lab in (("round", "round t"), ("dep", "deployed"), ("lab", "label")):
    mono(ov, X0 - 0.07, rows[name] + CH_ / 2, lab, fs=6.4, ha="right")
# challenger band behind the deployed lane
grad(Rectangle((cx(4) - 0.01, rows["dep"] - 0.012), cx(10) + CW_ - cx(4) + 0.02, CH_ + 0.024), "#DCE9F8", "#6F9ED8", z=2.2)
shades = ["#B5D3F0", "#9CC1EA", "#80AEE2", "#5F95D5", "#3F7CC6", "#245FAE", "#0F4D92"]
for i in range(1, 12):
    on = 4 <= i <= 10
    cell(ov, cx(i), rows["round"], CW_, CH_, "#E3E2E2", lw=0.6, r=0.03)
    ov.text(cx(i) + CW_ / 2, rows["round"] + CH_ / 2, str(i), fontsize=6.9, family=MONO, ha="center", va="center", zorder=8)
    cell(ov, cx(i), rows["dep"], CW_, CH_, shades[i - 4] if on else "white", lw=0.6, r=0.03)
    if on and i <= 7:
        cell(ov, cx(i), rows["lab"], CW_, CH_, BLUE, lw=0.6, r=0.03)
    elif on:
        cell(ov, cx(i), rows["lab"], CW_, CH_, "white", lw=0.8, r=0.03, ls=(0, (2.2, 1.6)), ec=BLUE)
        ov.text(cx(i) + CW_ / 2, rows["lab"] + CH_ / 2, "?", fontsize=8.0, color=BLUE, ha="center", va="center", zorder=8)
    else:
        cell(ov, cx(i), rows["lab"], CW_, CH_, "white", lw=0.6, r=0.03)


def bracket(x0, x1, y, h, up=True):
    s = 1 if up else -1
    ov.plot([x0, x0, x1, x1], [y - s * h, y, y, y - s * h], color=OUTLINE, lw=0.8, solid_joinstyle="round")
xL = lambda i: cx(i); xR = lambda i: cx(i) + CW_
bracket(xL(1), xR(3), 3.44, 0.045); bracket(xL(4), xR(10), 3.44, 0.045)
ov.text((xL(1) + xR(3)) / 2, 3.54, "incumbent", fontsize=7.6, style="italic", ha="center", va="center")
ov.text((xL(4) + xR(10)) / 2, 3.54, "challenger deployed", fontsize=7.6, style="italic", ha="center", va="center")
for i in (4, 11):   # the fee k, paid at the switch and at the rollback
    ov.add_patch(Circle((cx(i) + CW_ / 2, 3.30), 0.062, fc=GOLD, ec="#B58A10", lw=0.6, zorder=6))
    ov.text(cx(i) + CW_ / 2, 3.297, "$k$", fontsize=5.6, ha="center", va="center", zorder=7, color="#5A4208")
bracket(xL(4), xR(7), 2.5, 0.045, up=False); bracket(xL(8), xR(10), 2.5, 0.045, up=False)
ov.text((xL(4) + xR(7)) / 2, 2.4, "seen", fontsize=7.6, style="italic", ha="center", va="center")
ov.text((xL(8) + xR(10)) / 2, 2.4, "in transit", fontsize=7.6, style="italic", ha="center", va="center")
nowx = cx(10) + CW_ + CG / 2
ov.plot([nowx, nowx], [2.5, 3.2], color=RED, lw=1.0, ls=(0, (3, 2)), zorder=7)
ov.text(nowx + 0.04, 2.4, "now", fontsize=7.6, style="italic", color=RED, ha="left", va="center")

# ---- stage 2: the shield's account W_t, one column per round, aligned under the rounds
PX0, PY0, PW_, PH_ = 0.1, 0.38, 4.3, 1.86
ov.add_patch(FancyBboxPatch((PX0, PY0), PW_, PH_, boxstyle="round,pad=0,rounding_size=0.08", fc="white", ec=OUTLINE, lw=0.9, zorder=2))
badge(PX0 + 0.14, PY0 + PH_ - 0.15, 2)
rich(ov, PX0 + 0.3, PY0 + PH_ - 0.15, [("the shield's check ", {}), ("$W_t$", {}), (", made before each round", {})], fs=7.6)
comp = [("fees paid", "#E3E2E2"), ("rollback reserve", "#F6CFCB"), ("seen harm", "#7DAAE0"),
        ("in transit, worst case", "#D4E6F8"), ("this round", "#FBD9A8"), ("sampling width", "#DCCBEF")]
# legend (top to bottom = top of the stack to the bottom)
for j, (lab, c) in enumerate(reversed(comp)):
    yy = PY0 + 1.36 - j * 0.155
    ov.add_patch(FancyBboxPatch((PX0 + 0.2, yy - 0.05), 0.2, 0.1, boxstyle="round,pad=0,rounding_size=0.02", fc=c, ec=OUTLINE, lw=0.6, zorder=3))
    mono(ov, PX0 + 0.47, yy, lab, fs=6.4, ha="left")
base, unit = PY0 + 0.44, 0.85 / 0.87   # y of the baseline, inches per unit of account; the budget R sits at 0.87 units
R_REL = 0.87
cols = list(range(4, 12))
SEEN = {4: 0, 5: 0, 6: 0, 7: 0.04, 8: 0.08, 9: 0.12, 10: 0.16, 11: 0.34}   # a burst of returning labels lifts the account at round 11
parts = {}
for i in cols:
    fees, rb, this = 0.07, 0.09, 0.08
    pend = 0.11 * min(i - 4, 3) if i >= 5 else 0.0
    wid = 0.03 + 0.008 * (i - 4)
    parts[i] = [fees, rb, SEEN[i], pend, this, wid]
tot = {i: sum(v) for i, v in parts.items()}
assert all(tot[i] < R_REL - 0.05 for i in range(4, 11)) and tot[11] > R_REL + 0.05, tot
ov.add_patch(Rectangle((cx(11) - 0.02, base - 0.05), CW_ + 0.04, 1.28, fc="#F6D5D2", ec="none", alpha=0.7, zorder=2.3))   # now
for i in cols:
    y = base
    for (lab, c), v in zip(comp, parts[i]):
        ov.add_patch(Rectangle((cx(i), y), CW_, v * unit, fc=c, ec=OUTLINE, lw=0.45, zorder=3))
        y += v * unit
    ok = i <= 10
    ov.text(cx(i) + CW_ / 2, (base + R_REL * unit + 0.11) if ok else y + 0.1, "\u2713" if ok else "\u2717", fontsize=7.2 if ok else 8.5, family="DejaVu Sans",
            color=GREEN if ok else RED, ha="center", va="center", zorder=8, fontweight="bold")
Ry = base + R_REL * unit
ov.plot([PX0 + 2.12, cx(11) + CW_ + 0.04], [Ry, Ry], color=RED, lw=1.0, ls=(0, (3, 2)), zorder=7)
rich(ov, PX0 + 2.1, Ry, [("budget ", {"family": MONO}), ("R", dict(color=RED, style="italic"))], fs=6.9, ha="right")
ov.plot([cx(4) - 0.05, cx(11) + CW_ + 0.04], [base, base], color=OUTLINE, lw=0.7, zorder=4)
frame(ov, cx(11) - 0.03, base - 0.03, CW_ + 0.06, tot[11] * unit + 0.2, color="#8B1E1E", lw=1.4, r=0.04, zorder=7)
ov.text(cx(11) + CW_ + 0.02, base - 0.115, "roll back", fontsize=6.4, color=RED, ha="right", va="center", style="italic")
ov.text((cx(4) + cx(10) + CW_) / 2, base - 0.115, "deploy", fontsize=6.4, color=GREEN, ha="center", va="center", style="italic")
ov.add_patch(FancyBboxPatch((PX0 + 0.2, PY0 + 0.06), PW_ - 0.4, 0.17, boxstyle="round,pad=0,rounding_size=0.06", fc=CALLOUT["green"][0], ec="none", zorder=2))
badge(PX0 + 0.34, PY0 + 0.145, 3, c=GREEN)
rich(ov, PX0 + PW_ / 2 + 0.1, PY0 + 0.15, [("Deploy", kw(GREEN)), (" only if ", {}), ("$W_t\\leq R$", kw(GREEN)), ("; otherwise ", {}), ("roll back", kw(GREEN)), (".", {})], fs=7.9, ha="center")

# ---- panel b: benefit kept at the same budget
RM = macros(HERE.parent / "tables/reserve_macros.tex")
paced, det = float(RM["RcPaced"]), float(RM["RcDet"])
mono(ov, 4.7, 3.6, "benefit kept, same budget", fs=8.2)
ov.text(4.7, 3.3, f"median share of Wald's gain kept,\n{RM['RcN']} gainful low-exposure cells", fontsize=6.9, color=P["grey"], style="italic", va="center", linespacing=1.15)
ax = fig.add_axes([5.12 / W, 1.55 / H, 1.1 / W, 1.35 / H]); ax.patch.set_alpha(0)
for yi, (v, c0, c1, col) in enumerate([(det, "#F6CFCB", "#C25553", RED), (paced, "#8FB4E4", "#0F4D92", BLUE)]):
    ax.barh(yi, v, color="none", height=0.62, edgecolor=OUTLINE, linewidth=0.6)
    gx = np.linspace(0, 1, 128).reshape(1, -1)
    ax.imshow(gx, extent=(0, v, yi - 0.31, yi + 0.31), aspect="auto", origin="lower", cmap=LinearSegmentedColormap.from_list("b", [c0, c1]), zorder=2)
    ax.text(v + 2, yi, f"{v:.0f}%", va="center", fontsize=8.2, color=col, fontweight="bold")
ax.set_yticks([0, 1]); ax.set_yticklabels(["worst-case\nreserve", "paced\nshield"], fontsize=7.2)
ax.set_xlim(0, 120); ax.set_ylim(-0.6, 1.6); ax.set_xticks([0, 50, 100])
ax.set_xlabel("% of gain kept", fontsize=6.9, labelpad=1.5)
ax.tick_params(axis="x", labelsize=6.3, length=2.5, pad=1.5); ax.tick_params(axis="y", length=0, pad=2)
ov.add_patch(FancyBboxPatch((4.66, 0.88), 1.78, 0.3, boxstyle="round,pad=0,rounding_size=0.07", fc=CALLOUT["green"][0], ec=CALLOUT["green"][1], lw=0.8, zorder=2))
ov.text(4.66 + 0.1, 1.03, "\u2713", fontsize=8, family="DejaVu Sans", color=GREEN, va="center", fontweight="bold", zorder=5)
ov.text(4.66 + 0.26, 1.03, "Both arms keep the harm budget.", fontsize=7.0, va="center", zorder=5)
ov.add_patch(FancyBboxPatch((4.66, 0.38), 1.78, 0.4, boxstyle="round,pad=0,rounding_size=0.07", fc="#F1F1F1", ec="none", zorder=2))
ov.text(4.66 + 0.1, 0.58, f"Post hoc paired difference: +{RM['RcDiff']} points\n(grouped bootstrap [{RM['RcDiffGLo']}, {RM['RcDiffGHi']}]).", fontsize=6.9, color=P["grey"], style="italic", va="center", linespacing=1.15, zorder=5)

# ---- takeaway
takeaway_arrow(ov, 0.1, 0.03, 6.3, 0.27, [("Controlled model promotion: the shield keeps the realised harm ", {}), ("inside a pathwise budget", kw(BLUE)), (".", {})], fs=9.02)

fig.savefig(HERE / "fig_overview.pdf", dpi=300); fig.savefig(HERE / "fig_overview.png", dpi=300)
plt.close(fig)
print("overview ok", paced, det, {i: round(t, 2) for i, t in tot.items()})
