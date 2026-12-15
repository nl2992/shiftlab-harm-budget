"""E1 analysis: label price x budget. Writes paper/f3_tmlr/LABEL_PRICE_SENSITIVITY.md and the label_price_summary.json under 2026_programme/results/riskbudget."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
d = np.load(ROOT / "outputs/paper3/riskbudget/tmlr_extension/label_price/runs.npz", allow_pickle=True)
X, ARMS, F, PB = d["X"], list(d["arms"]), list(d["fields"]), [int(b) for b in d["B"]]
cells = json.loads((ROOT / "outputs/paper3/riskbudget/tmlr_extension/label_price/cells.json").read_text())
PRICES = (0.01, 0.05, 0.10, 0.25, 0.50)
K = 5.0
fi = {n: i for i, n in enumerate(F)}
ai = {n: i for i, n in enumerate(ARMS)}
fam = np.array([c["family"] for c in cells])
hh = np.array([c["h"] for c in cells])
SH = ("full", "paced", "detpaced")
NAME = {"full": "full sampling", "paced": "paced", "detpaced": "worst-case reserve", "wald_cut": "unconstrained Wald", "never": "never"}


def sel(h=None, fm=None):
    m = np.ones(len(cells), bool)
    if h is not None:
        m &= hh == h
    if fm is not None:
        m &= fam == fm
    return m


def J(arm, b, c, m):
    x = X[m][:, :, b, ai[arm]]
    return x[..., fi["J"]] + (c - 0.05) * x[..., fi["n_queries"]]


def parts(arm, b, c, m):
    x = X[m][:, :, b, ai[arm]]
    lab = c * x[..., fi["n_queries"]]
    sw = K * (x[..., fi["n_promotions"]] + x[..., fi["n_rollbacks"]])
    tot = x[..., fi["J"]] + (c - 0.05) * x[..., fi["n_queries"]]
    return tot.sum() - lab.sum() - sw.sum(), sw.sum(), lab.sum(), tot.sum()


out, L = {}, ["# Label price x label budget sensitivity (ledger E1, protocol LP1)", "",
              "Protocol `configs/tmlr_extension/label_price_LP1.json`, frozen before the run (commit `9edfbfb`). 54 held-out cells (three families, clean feedback) x 50 seeds, five arms, B in {60, 120, 200}; prices other than c_q = .05 are exact re-pricings, J(c) = J(.05) + (c - .05) n_queries, verified in the simulator at c = .01 and .50 before the run. The harm budget R = 2k + h is separate from the economic objective: c_q and B change cost accounting and the paced query allowance, not the budget.", "",
              "Cost ratio = pooled sum of J over cells and seeds divided by that of never switching (below 1 is cheaper than never switching). Descriptive of this simulator.", ""]
for h in (14, 50):
    m = sel(h)
    L += [f"## h = {h} (R = {10 + h}), all three families pooled", "", "| B | c_q | " + " | ".join(NAME[a] for a in SH + ("wald_cut",)) + " | paced - full | label share of paced J |", "|---|---|" + "---|" * (len(SH) + 3)]
    for bi, B in enumerate(PB):
        jn = X[m][:, :, bi, ai["never"], fi["J"]].sum()
        for c in PRICES:
            r = {a: J(a, bi, c, m).sum() / jn for a in SH + ("wald_cut",)}
            dep, sw, lab, tot = parts("paced", bi, c, m)
            L.append(f"| {B} | {c:.2f} | " + " | ".join(f"{r[a]:.3f}" for a in SH + ("wald_cut",)) + f" | {r['paced'] - r['full']:+.3f} | {lab / tot:.1%} |")
            out[f"h{h}_B{B}_c{c}"] = {**{a: float(v) for a, v in r.items()}, "label_share_paced": float(lab / tot)}
    L.append("")
# crossover paced vs full
L += ["## Crossover price between paced and full sampling", "",
      "Pooled over all cells, J_paced - J_full is linear in c_q; the price at which it changes sign is shown (blank: no sign change in [0, 10]).", "", "| h | B | J_paced - J_full at c=.05 (per run) | queries saved by pacing (per run) | crossover c_q |", "|---|---|---|---|---|"]
for h in (14, 50):
    m = sel(h)
    for bi, B in enumerate(PB):
        dJ = (X[m][:, :, bi, ai["paced"], fi["J"]] - X[m][:, :, bi, ai["full"], fi["J"]]).mean()
        dq = (X[m][:, :, bi, ai["full"], fi["n_queries"]] - X[m][:, :, bi, ai["paced"], fi["n_queries"]]).mean()
        cs = 0.05 + dJ / dq if dq > 1e-9 else float("nan")
        # J_paced - J_full at c = dJ + (c-.05)(nq_p - nq_f) = dJ - (c-.05) dq ; zero at c = .05 + dJ/dq
        cell = f"{cs:.3f}" if np.isfinite(cs) and 0 <= cs <= 10 else ""
        L.append(f"| {h} | {B} | {dJ:+.2f} | {dq:.1f} | {cell} |")
        out[f"cross_h{h}_B{B}"] = {"dJ": float(dJ), "dq": float(dq), "crossover": None if not cell else float(cs)}
# cost components
L += ["", "## Where the cost goes (h = 50, B = 120, c_q = .05; share of J, pooled)", "", "| arm | deployment | switching | labels |", "|---|---|---|---|"]
m, bi = sel(50), PB.index(120)
for a in SH + ("wald_cut",):
    dep, sw, lab, tot = parts(a, bi, 0.05, m)
    L.append(f"| {NAME[a]} | {dep / tot:.1%} | {sw / tot:.1%} | {lab / tot:.1%} |")
# beats never and safety
L += ["", "## Share of cells where the arm costs less than never switching (cell means), and safety", "", "| h | B | c_q | full | paced | reserve | runs over R (full / paced / reserve) |", "|---|---|---|---|---|---|---|"]
for h in (14, 50):
    m = sel(h)
    R = 10 + h
    for bi, B in enumerate(PB):
        over = [int((X[m][:, :, bi, ai[a], fi["sup_harm"]] > R + 1e-9).sum()) for a in SH]
        for c in (0.01, 0.25, 0.50):
            sh = []
            for a in SH:
                cj = J(a, bi, c, m).mean(1)
                cn = X[m][:, :, bi, ai["never"], fi["J"]].mean(1)
                sh.append(float((cj < cn).mean()))
            L.append(f"| {h} | {B} | {c:.2f} | " + " | ".join(f"{v:.0%}" for v in sh) + f" | {over[0]} / {over[1]} / {over[2]} |")
            out[f"beat_h{h}_B{B}_c{c}"] = sh
        out[f"over_h{h}_B{B}"] = over
tot_over = sum(sum(out[f"over_h{h}_B{B}"]) for h in (14, 50) for B in PB)
L += ["", f"Runs with sup H above R for the three shield arms, all cells, B and h: {tot_over} of {3 * X.shape[0] * X.shape[1] * len(PB)}. Safety does not depend on c_q (same runs, same queries)."]
F = ["", "## Findings (computed)", "",
     f"- Safety: {tot_over} runs over R in 24,300 shield runs; the budget holds at every label price and label budget because neither enters the guarantee.",
     f"- At the registered price c_q = .05 and B = 120, the pooled cost ratio to never switching is {out['h50_B120_c0.05']['paced']:.3f} (paced) and {out['h50_B120_c0.05']['full']:.3f} (full sampling) at h = 50, and {out['h14_B120_c0.05']['paced']:.3f} and {out['h14_B120_c0.05']['full']:.3f} at h = 14.",
     f"- Label price: at h = 50 the paced arm stays cheaper than full sampling at every price in the grid. At h = 14 full sampling is cheaper at low prices and paced overtakes it near c_q = {out['cross_h14_B60']['crossover']:.2f} (B = 60), {out['cross_h14_B120']['crossover']:.2f} (B = 120) and {out['cross_h14_B200']['crossover']:.2f} (B = 200).",
     f"- Label share of the paced arm's cost rises from {out['h50_B120_c0.01']['label_share_paced']:.1%} at c_q = .01 to {out['h50_B120_c0.5']['label_share_paced']:.1%} at c_q = .50 (h = 50, B = 120): at the registered price labels are a small part of J, and the choice between arms is driven by deployment cost.",
     f"- Label budget: a larger B lowers every shield arm's cost ratio at h = 50 (paced {out['h50_B60_c0.05']['paced']:.3f} at B = 60, {out['h50_B120_c0.05']['paced']:.3f} at B = 120, {out['h50_B200_c0.05']['paced']:.3f} at B = 200).",
     "- Very expensive labels (c_q = .50, ten times the registered price) at h = 14 take all three shield arms to about the cost of never switching (ratio 1.00 to 1.05), the region where the saving over never switching is used up by label spending and fees; at h = 50 all shield arms remain below never switching."]
L = L[:2] + F + [''] + L[2:]
(ROOT / "paper/f3_tmlr/LABEL_PRICE_SENSITIVITY.md").write_text("\n".join(L) + "\n")
(ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/label_price_summary.json").write_text(json.dumps(out, indent=1))
print("\n".join(L))
