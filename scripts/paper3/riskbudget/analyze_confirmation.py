"""Stage 4: analyse the independent confirmation against confirmation_protocol.json v2 (P1-P4).

Unit = stream-pair; seeds and episodes are averaged within a pair, never counted as independent evidence.
Primary cell: h = 50, B = 200 (B/T = 0.10), clean feedback. Selector: per episode, x_hat = rho_hat * d / h with
rho_hat the label-free disagreement rate of the pair's earlier replay episodes (prior 0.118225 for episode 0);
x_hat <= 0.5 -> paced, else full. Gainful pair: wald_cut mean J at least 5% below never (retrospective subgroup).
Uncertainty: 5,000 bootstrap resamples over source groups (pairs resampled with their group); leave-one-family-out.

    .venv/bin/python scripts/paper3/riskbudget/analyze_confirmation.py
Writes outputs/paper3/riskbudget/tmlr_extension/confirmation/_summary.json and results/riskbudget/confirmation_summary.json.
"""

import json
import math
import os

import numpy as np
from scipy.stats import spearmanr

from shiftlab.paper3.riskbudget.harness import ROOT

D = ROOT / "outputs/paper3/riskbudget/tmlr_extension/confirmation"
DATA = ROOT / "data/confirmation_losses"
RESD = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"
# Wave 2 / pooled (amendment A2): CONF_SOURCES="data_dir:run_dir,data_dir:run_dir", CONF_SUMMARY_NAME, CONF_SUMMARY_DIR.
# Unset: wave 1 exactly as registered.
SOURCES = [tuple(ROOT / q for q in x.split(":")) for x in os.environ["CONF_SOURCES"].split(",")] if os.environ.get("CONF_SOURCES") else None
SUMMARY_NAME = os.environ.get("CONF_SUMMARY_NAME", "confirmation_summary.json")
RHO0, TAU = 0.118225, 0.5
CONDS = ("clean", "dropout_adverse", "delay_adverse")
rng = np.random.default_rng(5309)


def wilson_lo(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / den


def wilson_hi(k, n, z=1.96):
    """Upper 95% Wilson bound: the diagnostic for 'violation rate at most delta' (post hoc, review of 2026-12-13).
    The registered P3 criterion used the lower bound; both are reported."""
    p = k / n
    den = 1 + z * z / n
    return (p + z * z / (2 * n) + z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / den


def pair_table(cond, h):
    rows = []
    for data, run in SOURCES or [(DATA, D)]:
        rows += _pair_table(cond, h, data, run)
    return rows


def _pair_table(cond, h, DATA, D):
    stats = {s["name"]: s for s in json.loads((DATA / "stats.json").read_text()) if s["status"] == "built"}
    rows = []
    for name, s in stats.items():
        b = json.loads((D / f"{cond}__{name}.json").read_text())
        A = {n: i for i, n in enumerate(b["arms"])}
        J = np.array(b["fields"]["J"], float)  # (arm, episode, seed)
        sup = np.array(b["fields"]["sup_harm"], float)
        z = np.load(DATA / f"{name}.npz")
        dis = z["disagree"].astype(bool).mean(axis=1)  # per episode, prediction disagreement (label-free)
        R = 10.0 + h
        pick = []
        for e in b["index"]:
            rho = RHO0 if e == 0 else float(dis[:e].mean())
            pick.append("paced" if rho * s["delay"] / h <= TAU else "full")
        fi, pi = A[f"full_wald_h{h}"], A[f"paced_wald_h{h}"]
        Jsel = np.stack([J[pi if p == "paced" else fi, k] for k, p in enumerate(pick)])
        Ssel = np.stack([sup[pi if p == "paced" else fi, k] for k, p in enumerate(pick)])
        Jn, Jw = J[A["never"]].mean(), J[A["wald_cut"]].mean()
        r = {"name": name, "stream": s["stream"], "group": s["group"], "family": s["family"], "pair": s["pair"],
             "rho": s["disagreement"], "delay": s["delay"], "x": s["disagreement"] * s["delay"] / h,
             "J_never": float(Jn), "wald_gain": float((Jn - Jw) / Jn) if Jn > 0 else None, "gainful": bool(Jn > 0 and Jn - Jw >= 0.05 * Jn),
             "n_runs": int(J[0].size), "frac_paced": float(np.mean([p == "paced" for p in pick]))}  # fmt: skip
        arms = {"selector": (Jsel, Ssel)}
        for a in ("full_wald", "paced_wald", "detpaced_wald", "stoploss", "stoploss_cal", "cusumrb_cal"):
            arms[a] = (J[A[f"{a}_h{h}"]], sup[A[f"{a}_h{h}"]])
        arms["wald_cut"] = (J[A["wald_cut"]], sup[A["wald_cut"]])
        for a, (Ja, Sa) in arms.items():
            r[f"{a}_normJ"] = float(Ja.mean() / Jn) if Jn > 0 else None  # J(never) = 0: ratio undefined
            r[f"{a}_J"] = float(Ja.mean())
            r[f"{a}_ret"] = float((Jn - Ja.mean()) / (Jn - Jw)) if r["gainful"] else None
            r[f"{a}_beats_never"] = bool(Ja.mean() < Jn)
            r[f"{a}_n_over"] = int((Sa > R + 1e-9).sum())
        rows.append(r)
    return rows


def boot(rows, stat, B=5000):
    """Group bootstrap. Resamples where the statistic is undefined are dropped, so the interval is conditional on
    the resample containing qualifying groups; n_valid reports how many were kept (review of 2026-12-13)."""
    groups = sorted({r["group"] for r in rows})
    by = {g: [r for r in rows if r["group"] == g] for g in groups}
    vals = []
    for _ in range(B):
        sample = [r for g in rng.choice(groups, len(groups), replace=True) for r in by[g]]
        v = stat(sample)
        if v is not None and not np.isnan(v):
            vals.append(v)
    ci = [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))] if vals else None
    return {"ci": ci, "n_valid": len(vals), "B": B}


def n_groups(rows, pred):
    return len({r["group"] for r in rows if pred(r)})


def p1(rows):
    g = [r for r in rows if r["gainful"]]
    return float(np.mean([r["selector_beats_never"] for r in g])) if g else None


def p2(rows):
    g = [r["selector_ret"] for r in rows if r["gainful"] and r["x"] < 0.5]
    return float(np.median(g)) if g else None


def p4(rows):
    g = [r for r in rows if r["gainful"]]
    if len(g) < 3 or len({r["x"] for r in g}) < 2:
        return None
    return float(spearmanr([r["x"] for r in g], [r["selector_ret"] for r in g])[0])


def group_ci_note(n_pairs, n_grp):
    """Explanatory note for a descriptive statistic; derived from the computed counts so it cannot go stale."""
    if n_grp <= 1:
        return f"descriptive only: the {n_pairs} qualifying pair(s) come from one source group"
    return (f"descriptive only: {n_pairs} qualifying pairs from {n_grp} independent source groups, too few for a "
            "group-bootstrap interval; the bootstrap drops resamples without them")


def main():
    S = {"cells": {}}
    for cond in CONDS:
        for h in (14, 50):
            rows = pair_table(cond, h)
            cell = {"rows": rows, "n_pairs": len(rows), "n_gainful": sum(r["gainful"] for r in rows),
                    "n_gainful_low_x": sum(r["gainful"] and r["x"] < 0.5 for r in rows)}  # fmt: skip
            for a in ("selector", "full_wald", "paced_wald", "detpaced_wald", "stoploss", "stoploss_cal", "cusumrb_cal", "wald_cut"):
                cell[a] = {"mean_normJ": float(np.mean([r[f"{a}_normJ"] for r in rows if r[f"{a}_normJ"] is not None])), "beats_never": int(sum(r[f"{a}_beats_never"] for r in rows)),
                           "runs_over_R": int(sum(r[f"{a}_n_over"] for r in rows)), "pairs_with_over": int(sum(r[f"{a}_n_over"] > 0 for r in rows)),
                           "max_wilson_lo": float(max(wilson_lo(r[f"{a}_n_over"], r["n_runs"]) for r in rows)),
                           "max_wilson_hi": float(max(wilson_hi(r[f"{a}_n_over"], r["n_runs"]) for r in rows)),
                           "min_runs_per_pair": int(min(r["n_runs"] for r in rows))}  # fmt: skip
            gap = [r["selector_normJ"] - min(r["full_wald_normJ"], r["paced_wald_normJ"]) for r in rows if r["selector_normJ"] is not None]
            cell["n_pairs_ratio_undefined"] = sum(r["selector_normJ"] is None for r in rows)
            cell["selector_minus_best_fixed_pp"] = {"mean": 100 * float(np.mean(gap)), "max": 100 * float(np.max(gap))}
            cell["P1"], cell["P2"], cell["P4"] = p1(rows), p2(rows), p4(rows)
            S["cells"][f"{cond}_h{h}"] = cell
    prim = S["cells"]["clean_h50"]
    rows = prim["rows"]
    fams = sorted({r["family"] for r in rows})
    S["primary"] = {
        "cell": "clean, h = 50, B = 200",
        "P1": {"stat": prim["P1"], "n": prim["n_gainful"], "k": int(sum(r["selector_beats_never"] for r in rows if r["gainful"])),
               "n_groups": n_groups(rows, lambda r: r["gainful"]), "ci": None,
               "ci_note": group_ci_note(prim["n_gainful"], n_groups(rows, lambda r: r["gainful"])),
               "boot_conditional": boot(rows, p1), "threshold": 0.70, "strong": 0.85,
               "supported": prim["P1"] is not None and prim["P1"] >= 0.70, "strong_supported": prim["P1"] is not None and prim["P1"] >= 0.85,
               "lofo": {f: p1([r for r in rows if r["family"] != f]) for f in fams}},
        "P2": {"stat": prim["P2"], "n": prim["n_gainful_low_x"], "n_groups": n_groups(rows, lambda r: r["gainful"] and r["x"] < 0.5), "ci": None,
               "ci_note": group_ci_note(prim["n_gainful_low_x"], n_groups(rows, lambda r: r["gainful"] and r["x"] < 0.5)),
               "values": sorted(r["selector_ret"] for r in rows if r["gainful"] and r["x"] < 0.5),
               "boot_conditional": boot(rows, p2), "threshold": 0.60, "strong": 0.80,
               "supported": prim["P2"] is not None and prim["P2"] >= 0.60, "strong_supported": prim["P2"] is not None and prim["P2"] >= 0.80,
               "lofo": {f: p2([r for r in rows if r["family"] != f]) for f in fams}},
        "P3": {"full_runs_over_R_all_cells": int(sum(c["full_wald"]["runs_over_R"] for c in S["cells"].values())),
               "paced_max_wilson_lo_all_cells": float(max(c["paced_wald"]["max_wilson_lo"] for c in S["cells"].values())),
               "selector_max_wilson_lo_all_cells": float(max(c["selector"]["max_wilson_lo"] for c in S["cells"].values())),
               "paced_max_wilson_hi_all_cells": float(max(c["paced_wald"]["max_wilson_hi"] for c in S["cells"].values())),
               "selector_max_wilson_hi_all_cells": float(max(c["selector"]["max_wilson_hi"] for c in S["cells"].values())),
               "min_runs_per_pair": int(min(c["selector"]["min_runs_per_pair"] for c in S["cells"].values()))},
        "P4": {"stat": prim["P4"], "n": prim["n_gainful"], "boot": boot(rows, p4),
               "lofo": {f: p4([r for r in rows if r["family"] != f]) for f in fams}},
    }  # fmt: skip
    P3 = S["primary"]["P3"]
    P3["supported"] = P3["full_runs_over_R_all_cells"] == 0 and P3["paced_max_wilson_lo_all_cells"] <= 0.05 and P3["selector_max_wilson_lo_all_cells"] <= 0.05  # registered criterion
    P3["upper_bound_check"] = P3["full_runs_over_R_all_cells"] == 0 and P3["paced_max_wilson_hi_all_cells"] <= 0.05 and P3["selector_max_wilson_hi_all_cells"] <= 0.05  # post hoc, stricter
    S["primary"]["P4"]["ci"] = S["primary"]["P4"]["boot"]["ci"]
    ci4 = S["primary"]["P4"]["ci"]
    S["primary"]["P4"]["supported"] = ci4 is not None and ci4[1] < 0
    out_dir = ROOT / os.environ["CONF_SUMMARY_DIR"] if os.environ.get("CONF_SUMMARY_DIR") else D
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "_summary.json").write_text(json.dumps(S, indent=1))
    compact = {"primary": S["primary"], "cells": {k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in S["cells"].items()},
               "pairs_primary": [{k: r[k] for k in ("name", "group", "family", "rho", "delay", "x", "wald_gain", "gainful", "frac_paced",
                                                    "selector_normJ", "full_wald_normJ", "paced_wald_normJ", "wald_cut_normJ", "selector_ret")} for r in rows]}  # fmt: skip
    (RESD / SUMMARY_NAME).write_text(json.dumps(compact, indent=1))
    print(json.dumps(S["primary"], indent=1))
    for k, c in S["cells"].items():
        print(f"{k:22s} gainful {c['n_gainful']:2d}/{c['n_pairs']} | sel {c['selector']['mean_normJ']:.3f} full {c['full_wald']['mean_normJ']:.3f} paced {c['paced_wald']['mean_normJ']:.3f} "
              f"det {c['detpaced_wald']['mean_normJ']:.3f} wald {c['wald_cut']['mean_normJ']:.3f} sl {c['stoploss']['mean_normJ']:.3f} | over: full {c['full_wald']['runs_over_R']} paced {c['paced_wald']['runs_over_R']} "
              f"sel {c['selector']['runs_over_R']} wald {c['wald_cut']['runs_over_R']} sl {c['stoploss']['runs_over_R']} cus {c['cusumrb_cal']['runs_over_R']} | sel-best {c['selector_minus_best_fixed_pp']['mean']:.2f}pp")  # fmt: skip
    for r in rows:
        print(f"  {r['name']:24s} x {r['x']:.3f} J_never {r['J_never']:7.1f} gain {r['wald_gain']} sel {r['selector_normJ']} full {r['full_wald_normJ']} paced {r['paced_wald_normJ']} ret {r['selector_ret']} paced-share {r['frac_paced']:.2f}")


if __name__ == "__main__":
    main()
