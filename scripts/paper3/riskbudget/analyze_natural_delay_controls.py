"""C2: uncertainty and sensitivity for the ND2 natural-delay controls.

Per (condition, pair, arm): runs, runs above R, exact one-sided 95% (Clopper-Pearson) upper bound, max / p95 / p99 of peak
harm, J / J(never) as a ratio of sums. Tape level: share of labels released after the episode. Also checks that the
re-run of the original condition equals the ND1 result files. Sources and arms are never pooled.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import beta

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_natural_delay_controls import CONDS, DATA, NATURAL, OUT, PAIRS, delays_for  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
ND1 = ROOT / "outputs/paper3/riskbudget/tmlr_extension/natural_delay"
RES = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/natural_delay_controls.json"
MD = ROOT / "paper/f3_tmlr/NATURAL_DELAY_CONTROLS.md"
SHIELDS = ("full_wald", "paced_wald", "detpaced_wald")
COMPS = ("stoploss", "stoploss_cal", "cusumrb_cal")


def cp_upper(x: int, n: int, alpha: float = 0.05) -> float:
    return 1.0 if x >= n else float(beta.ppf(1 - alpha, x + 1, n - x))


def findings(cells):
    def tot(arm_prefix, cond):
        ks = [k for k in cells if k.startswith(cond + "|") and any(k.endswith(f"|{arm_prefix}_h{h}") for h in (14, 50))]
        return sum(cells[k]["runs_over_R"] for k in ks), sum(cells[k]["runs"] for k in ks)
    out = []
    for arm, label in (("full_wald", "Full sampling"), ("paced_wald", "Paced shield")):
        parts = [f"{c.replace('natural_', '') if c != 'natural' else 'natural'} {tot(arm, c)[0]} of {tot(arm, c)[1]}" for c in CONDS]
        out.append(f"- {label}: runs above R, totals over the four pairs and both h shown per condition for orientation (per-cell counts and bounds are in the tables below): " + "; ".join(parts) + ".")
    worst = max(cells[k]["cp95_upper"] for k in cells if "|paced_wald_h" in k)
    out.append(f"- Largest exact one-sided 95% upper bound on the paced exceedance probability over all cells with 1,000 runs: {worst:.4f}.")
    d = [abs(cells[f"{x}|{p}|{a}"]["J_over_Jnever"] - cells[f"natural|{p}|{a}"]["J_over_Jnever"])
         for x in ("natural_perm", "natural_iid") for p in PAIRS for a in ("full_wald_h14", "paced_wald_h14", "full_wald_h50", "paced_wald_h50")]
    out.append(f"- Replacing the observed release times by permuted or independent delays changes the shield's J/J(never) by at most {max(d):.3f} in any pair and arm, so the cost of the guarantee is stable across the three delay structures on these sources.")
    for arm in ("stoploss_h14", "cusumrb_cal_h14"):
        ks = [(c, sum(cells[k]["runs_over_R"] for k in cells if k.startswith(c + "|") and k.endswith("|" + arm))) for c in CONDS]
        out.append(f"- Comparator {arm}: runs above R per condition (4 pairs x 1,000 runs): " + ", ".join(f"{c.replace('natural_', '') if c != 'natural' else 'natural'} {v}" for c, v in ks) + ".")
    out.append("- Scope: two sources, two model pairs each, one sampling design; the controls are descriptive evidence that these sources behave alike under real and shuffled release times, not a universal statement about delay structures.")
    return out


def main() -> None:
    cells, repro = {}, {}
    for c in CONDS:
        for p in PAIRS:
            b = json.loads((OUT / f"{c}__{p}.json").read_text())
            F = {k: np.array(v, float) for k, v in b["fields"].items()}  # (arm, episode, seed)
            if c == "natural":
                o = json.loads((ND1 / f"natural__{p}.json").read_text())
                repro[p] = all(np.allclose(np.array(o["fields"][k], float), F[k], equal_nan=True) for k in F)
            Jn = F["J_never"][0].sum()
            for i, a in enumerate(b["arms"]):
                sup = F["sup_harm"][i]
                h = int(a.rsplit("_h", 1)[1]) if "_h" in a else None
                rec = {"runs": int(sup.size), "max_sup_harm": float(sup.max()), "p95_peak_harm": float(np.quantile(sup, 0.95)),
                       "p99_peak_harm": float(np.quantile(sup, 0.99)), "J_over_Jnever": float(F["J"][i].sum() / Jn) if Jn > 0 else None,
                       "labels_per_episode": float(F["n_queries"][i].mean()), "forced_rollbacks_per_episode": float(np.nanmean(F["n_forced_rollbacks"][i]))}
                if h is not None:
                    R = 10 + h
                    over = int((sup > R + 1e-9).sum())
                    rec |= {"R": R, "runs_over_R": over, "exceedance": over / sup.size, "cp95_upper": cp_upper(over, sup.size)}
                cells[f"{c}|{p}|{a}"] = rec
    tape = {}
    for c in CONDS:
        for p in PAIRS:
            z = np.load(DATA / f"{p}.npz")
            dall = np.load(NATURAL / f"{p}.npz")["dnat"]
            n = dall.shape[1]
            pos = np.arange(n)
            nev, nev_unf, q = [], [], []
            for ep in range(dall.shape[0]):
                d = delays_for(c, p, ep, dall)
                late = d >= n - pos
                nev.append(late.mean())
                unf = z["l0"][ep] < z["l1"][ep]
                nev_unf.append(late[unf].mean() if unf.any() else np.nan)
                q.append(np.quantile(np.minimum(d, 10**6), [0.1, 0.5, 0.9]))
            tape[f"{c}|{p}"] = {"share_released_after_episode": float(np.mean(nev)), "share_after_episode_when_challenger_wrong": float(np.nanmean(nev_unf)),
                                "delay_q10_q50_q90": [float(v) for v in np.mean(q, axis=0)]}
    RES.write_text(json.dumps({"reproduces_ND1": repro, "cells": cells, "tape": tape}, indent=1))

    L = ["# Natural-delay controls (ND2; ledger C1 and C2)", "",
         "Generated by `scripts/paper3/riskbudget/analyze_natural_delay_controls.py` from `results/riskbudget/natural_delay_controls.json`. Per source and model pair; sources, pairs and arms are not pooled. 20 episodes x 50 seeds = 1,000 runs per cell. Conditions: natural (observed release times), perm (the same delays permuted within each episode), iid (delays drawn from the pair's pooled empirical distribution).", "",
         f"Reproduction of ND1: the re-run of the natural condition equals the ND1 files on every field for {sum(repro.values())} of {len(repro)} pairs.", "",
         "## Findings", "", *findings(cells), "",
         "## Tape level: labels released after the episode ends", "",
         "| Pair | Condition | All rows | Rows where the challenger is wrong | Delay q10 / q50 / q90 (rows) |", "|---|---|---|---|---|"]
    for p in PAIRS:
        for c in CONDS:
            t = tape[f"{c}|{p}"]
            L.append(f"| {p} | {c.replace('natural_', '') if c != 'natural' else 'natural'} | {t['share_released_after_episode']:.3f} | {t['share_after_episode_when_challenger_wrong']:.3f} | " + " / ".join(f"{v:.0f}" for v in t["delay_q10_q50_q90"]) + " |")
    for h in (14, 50):
        L += ["", f"## Budget arms at h = {h} (R = {10 + h})", "",
              "| Pair | Arm | Condition | Runs over R | Observed | Exact 95% upper | Max peak harm | p95 | p99 | J/J(never) |", "|---|---|---|---|---|---|---|---|---|---|"]
        for p in PAIRS:
            for a in [f"{x}_h{h}" for x in SHIELDS + COMPS]:
                for c in CONDS:
                    r = cells[f"{c}|{p}|{a}"]
                    L.append(f"| {p} | {a} | {c.replace('natural_', '') if c != 'natural' else 'natural'} | {r['runs_over_R']} / {r['runs']} | {r['exceedance']:.4f} | {r['cp95_upper']:.4f} | {r['max_sup_harm']:.1f} | {r['p95_peak_harm']:.1f} | {r['p99_peak_harm']:.1f} | {r['J_over_Jnever']:.3f} |")
    L += ["", "## Cost of the guarantee: change in J/J(never) relative to the observed release times", "",
          "| Pair | Arm | perm minus natural | iid minus natural |", "|---|---|---|---|"]
    for p in PAIRS:
        for h in (14, 50):
            for a in [f"{x}_h{h}" for x in ("full_wald", "paced_wald")]:
                n0 = cells[f"natural|{p}|{a}"]["J_over_Jnever"]
                L.append(f"| {p} | {a} | {cells[f'natural_perm|{p}|{a}']['J_over_Jnever'] - n0:+.3f} | {cells[f'natural_iid|{p}|{a}']['J_over_Jnever'] - n0:+.3f} |")
    unc = [(c, p, a) for c in CONDS for p in PAIRS for a in ("never", "wald_cut")]
    L += ["", "## Unconstrained arms (peak harm only)", "", "| Pair | Arm | Condition | Max peak harm | p95 | p99 | J/J(never) |", "|---|---|---|---|---|---|---|"]
    for c, p, a in unc:
        r = cells[f"{c}|{p}|{a}"]
        L.append(f"| {p} | {a} | {c.replace('natural_', '') if c != 'natural' else 'natural'} | {r['max_sup_harm']:.1f} | {r['p95_peak_harm']:.1f} | {r['p99_peak_harm']:.1f} | {r['J_over_Jnever']:.3f} |")
    MD.write_text("\n".join(L) + "\n")
    full = [cells[k] for k in cells if "|full_wald_h" in k]
    print("repro:", repro)
    print("full-sampling runs over R:", sum(r["runs_over_R"] for r in full), "of", sum(r["runs"] for r in full))
    pc = [cells[k] for k in cells if "|paced_wald_h" in k]
    print("paced runs over R:", sum(r["runs_over_R"] for r in pc), "of", sum(r["runs"] for r in pc), " worst cp95:", max(r["cp95_upper"] for r in pc))


if __name__ == "__main__":
    main()
