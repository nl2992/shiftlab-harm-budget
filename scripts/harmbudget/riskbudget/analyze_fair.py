"""Analyse the Stage 3 comparator suite (run_fair_comparators.py outputs).

    .venv/bin/python scripts/harmbudget/riskbudget/analyze_fair.py sim
    .venv/bin/python scripts/harmbudget/riskbudget/analyze_fair.py real
Per arm: mean J/J_never over units (scenario or stream), runs above R (%), worst unit's rate above R,
largest sup harm / R, mean gain retention vs wald_cut on units where wald_cut gains >= 5% of J_never,
units cheaper than never. Real mode adds the frozen Stage 1 selector (per-episode choice between
full_wald and paced_wald, label-free features). Writes _summary.json next to the outputs.
"""

import argparse
import json
from dataclasses import replace

import numpy as np

from shiftlab.harmbudget.riskbudget.harness import ROOT
from shiftlab.harmbudget.riskbudget.shield_selector import Selector, episode_features

OUT = ROOT / "outputs" / "harmbudget" / "riskbudget" / "tmlr_extension" / "development"
SEL = Selector("S2_x0.5_lowpaced|prior", "exposure", tau_x=0.5, low="paced", default="full", rho_prior=0.118225)


def R_of(name):
    return 10.0 + int(name.rsplit("_h", 1)[1]) if "_h" in name and name.rsplit("_h", 1)[1].isdigit() else None


def load(mode, cond=None):
    d = OUT / f"fair_{mode}"
    arms_meta = {a["name"]: a for a in json.loads((d / "_arms.json").read_text())}
    units = []
    for p in sorted(d.glob("*.json")):
        if p.name.startswith("_"):
            continue
        b = json.loads(p.read_text())
        if mode == "real" and b["key"][0] != cond:
            continue
        cal = d.parent / f"fair_{mode}_cal" / p.name
        if cal.exists():  # recalibrated arms (calibrate_comparators_ext.py) replace the first run's cal arms
            c = json.loads(cal.read_text())
            assert c["index"] == b["index"], p.name
            keep = [i for i, n in enumerate(b["arms"]) if n not in c["arms"]]
            b["arms"] = [b["arms"][i] for i in keep] + c["arms"]
            b["fields"] = {f: [b["fields"][f][i] for i in keep] + c["fields"][f] for f in b["fields"]}
            arms_meta.update({a["name"]: a for a in json.loads((cal.parent / "_arms.json").read_text())})
        units.append(b)
    return arms_meta, units


def unit_arrays(b):
    # fields: (arm, index, seed); collapse index x seed -> runs
    return {f: np.array(v, float).reshape(len(b["arms"]), -1) for f, v in b["fields"].items()}, {f: np.array(v, float) for f, v in b["fields"].items()}


def add_selector(b, F3):
    """Per-episode selector over full_wald_h / paced_wald_h (real mode)."""
    stream = b["key"][1]
    z = np.load(ROOT / "data/screen100_losses" / f"{stream}.npz")
    delay = next(s["delay"] for s in json.loads((ROOT / "data/screen100_losses/stats.json").read_text()) if s["name"] == stream)
    out = {}
    for h in (14, 50):
        i_f, i_p = b["arms"].index(f"full_wald_h{h}"), b["arms"].index(f"paced_wald_h{h}")
        rows = {f: [] for f in F3}
        for k, e in enumerate(b["index"]):
            m = SEL.choose(episode_features(z["l0"], z["l1"], e, delay, h, 200, 2000))
            i = i_p if m == "paced" else i_f
            for f in F3:
                rows[f].append(F3[f][i, k])
        out[f"selector_h{h}"] = {f: np.array(v).reshape(-1) for f, v in rows.items()}
    return out


def summarise(mode, cond=None):
    meta, units = load(mode, cond)
    names = list(units[0]["arms"])
    per = {n: [] for n in names}
    extra_names = ["selector_h14", "selector_h50"] if mode == "real" else []
    for n in extra_names:
        per[n] = []
    for b in units:
        F, F3 = unit_arrays(b)
        cols = {n: {f: F[f][i] for f in F} for i, n in enumerate(names)}
        if mode == "real":
            cols.update(add_selector(b, F3))
        Jn = cols["never"]["J"].mean()
        wg = Jn - cols["wald_cut"]["J"].mean()
        for n, c in cols.items():
            R = R_of(n)
            g = Jn - c["J"].mean()
            per[n].append({"normJ": c["J"].mean() / Jn, "over": float((c["sup_harm"] > R + 1e-9).mean()) if R else None,
                           "max_sup_over_R": float(np.nanmax(c["sup_harm"]) / R) if R else None,
                           "ret": g / wg if wg >= 0.05 * Jn else None, "beats_never": c["J"].mean() < Jn,
                           "labels": float(np.nanmean(c["n_queries"]))})  # fmt: skip
    group = {n: meta.get(n, {}).get("group", "safe" if n.startswith("selector") else "?") for n in per}
    S = {}
    for n, rows in per.items():
        R = R_of(n)
        rets = [r["ret"] for r in rows if r["ret"] is not None]
        S[n] = {"group": group[n], "h": None if R is None else int(R - 10), "units": len(rows),
                "mean_normJ": float(np.mean([r["normJ"] for r in rows])),
                "pct_runs_over_R": None if R is None else 100 * float(np.mean([r["over"] for r in rows])),
                "worst_unit_over_R": None if R is None else float(max(r["over"] for r in rows)),
                "max_sup_over_R": None if R is None else float(max(r["max_sup_over_R"] for r in rows)),
                "median_retention": float(np.median(rets)) if rets else None, "n_gainful": len(rets),
                "beats_never": int(sum(r["beats_never"] for r in rows)), "labels": float(np.mean([r["labels"] for r in rows]))}  # fmt: skip
    return S


def show(S, title):
    print(f"=== {title}")
    for h in (14, 50, None):
        print(f"-- h={h}")
        for n, s in sorted(S.items(), key=lambda x: (x[1]["group"], x[1]["mean_normJ"])):
            if s["h"] != h:
                continue
            over = "" if s["pct_runs_over_R"] is None else f"over {s['pct_runs_over_R']:6.2f}% worst {s['worst_unit_over_R']:.2f} maxsup/R {s['max_sup_over_R']:.2f}"
            ret = "  -  " if s["median_retention"] is None else f"{s['median_retention']:.2f}"
            print(f"  [{s['group']:4s}] {n:20s} J/Jn {s['mean_normJ']:.4f} ret {ret} beats {s['beats_never']:3d}/{s['units']} lab {s['labels']:5.0f} {over}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("sim", "real"))
    a = ap.parse_args()
    out = {}
    if a.mode == "sim":
        out["sim"] = summarise("sim")
        show(out["sim"], "synthetic grid (32 scenarios x 50 seeds)")
    else:
        for c in ("clean", "dropout_adverse", "delay_adverse"):
            out[c] = summarise("real", c)
            show(out[c], f"screen100 {c}")
    (OUT / f"fair_{a.mode}" / "_summary.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    _ = replace
    main()
