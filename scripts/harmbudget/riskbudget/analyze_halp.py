"""Analyse HALP development rounds against the advance rule of configs/tmlr_extension/development_grid.json.

    .venv/bin/python scripts/harmbudget/riskbudget/analyze_halp.py --round 1
Writes outputs/harmbudget/riskbudget/tmlr_extension/development/halp_r<round>/_summary.json.
"""

import argparse
import json
import re

import numpy as np

from shiftlab.harmbudget.riskbudget.harness import ROOT

OUT = ROOT / "outputs" / "harmbudget" / "riskbudget" / "tmlr_extension" / "development"
DELTA = 0.05


def load(rnd):
    d = OUT / f"halp_r{rnd}"
    files = sorted(p for p in d.glob("*.json") if not p.name.startswith("_"))
    data = [json.loads(p.read_text()) for p in files]
    arms = data[0]["arms"]
    F = {f: np.array([[[np.nan if v is None else v for v in row] for row in x["fields"][f]] for x in data], float)
         for f in data[0]["fields"]}  # fmt: skip  (scenario, arm, seed)
    return arms, [x["scenario"] for x in data], F


def base_of(name):
    if name.startswith(("v1_", "v2_", "v3_paced", "v3_v3")) and not re.fullmatch(r"v3_h\d+", name):
        b = name.split("_")[1]
        return ("paced" if b == "paced" else "v3") + "_h" + name.rsplit("_h", 1)[1]
    return None


def summarise(arms, scen, F):
    Jn = F["J_never"]
    nJ = F["J"] / Jn  # (s, a, seed)
    iw = arms.index("wald_cut")
    wald_gain = (Jn[:, iw] - F["J"][:, iw]).mean(1)  # per scenario
    jn_s = Jn[:, iw].mean(1)
    gainful = wald_gain >= 0.05 * jn_s
    out = {}
    for i, a in enumerate(arms):
        h = int(a.rsplit("_h", 1)[1]) if "_h" in a else None
        R = 10.0 + h if h is not None else None
        viol = (F["sup_harm"][:, i] > R + 1e-9).mean(1) if R is not None else np.zeros(len(scen))
        gain = (Jn[:, i] - F["J"][:, i]).mean(1)
        ret = np.where(gainful, gain / np.where(gainful, wald_gain, 1.0), np.nan)
        out[a] = {"h": h, "mean_normJ": float(np.nanmean(nJ[:, i])), "labels": float(np.nanmean(F["n_queries"][:, i])),
                  "exh_rollbacks": float(np.nanmean(F["n_rollbacks_exhausted"][:, i])) if not np.all(np.isnan(F["n_rollbacks_exhausted"][:, i])) else None,
                  "forced_rollbacks": float(np.nanmean(F["n_forced_rollbacks"][:, i])) if not np.all(np.isnan(F["n_forced_rollbacks"][:, i])) else None,
                  "retention": float(np.nanmean(ret)) if gainful.any() else None,
                  "max_viol": float(viol.max()), "per_scenario_normJ": nJ[:, i].mean(1).tolist()}  # fmt: skip
    return out, int(gainful.sum())


def decide(S, n_seeds):
    tol = DELTA + 3 * np.sqrt(DELTA * (1 - DELTA) / n_seeds)
    adv = {}
    for a, s in S.items():
        b = base_of(a)
        if b is None or b not in S:
            continue
        B = dict(S[b])
        ident = S.get(b.replace("_h", "_ident_h").replace("paced_ident", "v1_paced_ident").replace("v3_ident", "v1_v3_ident"))
        if ident is not None and B.get("exh_rollbacks") is None:
            B["exh_rollbacks"] = ident["exh_rollbacks"]
        dJ = s["mean_normJ"] - B["mean_normJ"]
        crit = {
            "a_labels": dJ <= 0.002 and s["labels"] <= 0.90 * B["labels"],
            "b_cost": dJ <= -0.01,
            "c_exhaust": (B["exh_rollbacks"] or 0) > 0 and s["exh_rollbacks"] is not None and s["exh_rollbacks"] <= 0.85 * B["exh_rollbacks"] and dJ <= 0.002,
            "d_retention": s["retention"] is not None and B["retention"] is not None and s["retention"] >= B["retention"] + 0.05,
        }
        safe = s["max_viol"] <= tol
        s.update({"base": b, "dJ": dJ, "label_ratio": s["labels"] / max(B["labels"], 1e-9), "criteria": crit, "safe": safe,
                  "advance_eligible": safe and any(crit.values())})  # fmt: skip
        if s["advance_eligible"]:
            adv.setdefault(b, []).append(a)
    picked = {b: sorted(v, key=lambda a: S[a]["mean_normJ"])[:3] for b, v in adv.items()}
    return picked, tol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    a = ap.parse_args()
    arms, scen, F = load(a.round)
    S, n_gainful = summarise(arms, scen, F)
    picked, tol = decide(S, F["J"].shape[2])
    body = {"round": a.round, "scenarios": scen, "n_gainful_scenarios": n_gainful, "viol_tol": tol, "advance": picked, "arms": S}
    (OUT / f"halp_r{a.round}" / "_summary.json").write_text(json.dumps(body, indent=1, default=float))
    print(f"{len(scen)} scenarios, {n_gainful} wald-gainful, seeds {F['J'].shape[2]}, viol tol {tol:.3f}")
    for h in sorted({s["h"] for s in S.values() if s["h"]}):
        refs = [f"full_h{h}", f"paced_h{h}", f"v3_h{h}"]
        print(f"--- h={h}: " + " | ".join(f"{r} J/Jn {S[r]['mean_normJ']:.4f} lab {S[r]['labels']:.0f} ret {S[r]['retention']:.3f} exh {S[r]['exh_rollbacks']} maxv {S[r]['max_viol']:.3f}" for r in refs))
        rows = [(n, s) for n, s in S.items() if s.get("base", "").endswith(f"_h{h}")]
        for n, s in sorted(rows, key=lambda x: x[1]["mean_normJ"])[:12]:
            print(f"  {n:42s} dJ {s['dJ']:+.4f} lab x{s['label_ratio']:.2f} ret {s['retention']:.3f} exh {s['exh_rollbacks']:.2f} maxv {s['max_viol']:.3f} {'ADV' if s['advance_eligible'] else ''} {[k for k, v in s['criteria'].items() if v]}")
    print("advance:", json.dumps(picked))


if __name__ == "__main__":
    main()
