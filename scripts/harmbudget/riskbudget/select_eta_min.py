"""Selector v2 threshold (configs/tmlr_extension/factorial_FX1.json, 'selector.v2'), chosen on development data before FX1 runs.

For every E4 scenario of the regime study (existing outputs), eta = share of disagreement rounds whose label would be released
within the episode if requested, averaged over the scenario's seeds (tapes regenerated with the same seeds). v1 picks paced iff
x <= .5; v2 additionally needs eta >= eta_min. eta_min in {0.5, ..., 1.0} maximises the mean over E4 scenarios of
J/J(never)[v1] - J/J(never)[v2]; ties go to the larger value. Writes configs/tmlr_extension/selector_v2.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shiftlab.harmbudget.contracts import Costs  # noqa: E402
from shiftlab.harmbudget.riskbudget.harness import ROOT  # noqa: E402
from shiftlab.harmbudget.simulation import Regime, generate_tape  # noqa: E402

TX = ROOT / "configs/tmlr_extension"
RUN = ROOT / "outputs/harmbudget/riskbudget/tmlr_extension/regime"


def eta_of(tape, T):
    dis = np.asarray(tape.disagree, bool)
    rel = np.arange(1, T + 1) + np.asarray(tape.delay)
    return float((rel[dis] <= T).mean()) if dis.any() else 1.0


def main():
    base = json.loads((TX / "regime_experiments.json").read_text())["base"]
    sc = json.loads((RUN / "scenarios.json").read_text())
    z = np.load(RUN / "runs.npz", allow_pickle=True)
    X, arms, fields, seeds = z["X"], list(z["arms"]), list(z["fields"]), list(z["seeds"])
    fi = {f: i for i, f in enumerate(fields)}
    rows = []
    for i, s in enumerate(sc):
        if s["exp"] != "E4":
            continue
        reg = Regime(s["id"], {**{k: base[k] for k in ("r", "e_both", "rho", "x_scale")}, "delay": s["delay"],
                               "path": {"type": "steps", "knots": base["paths"][s["path"]]}}, Costs(c_q=base["c_q"], k=s["k"]), s["B"])  # fmt: skip
        eta = float(np.mean([eta_of(generate_tape(reg, int(sd), base["T"])[0], base["T"]) for sd in seeds]))
        Jn = X[i, :, arms.index("never"), fi["J"]].mean()
        nj = {a: X[i, :, arms.index(a), fi["J"]].mean() / Jn for a in ("full", "paced")}
        rows.append({"id": s["id"], "x": s["x"], "feedback": s["feedback"], "eta": eta, **{f"{a}_normJ": v for a, v in nj.items()}})
    pick = lambda r, emin: "paced" if (r["x"] <= 0.5 and (emin is None or r["eta"] >= emin)) else "full"  # noqa: E731
    v1 = np.mean([r[f"{pick(r, None)}_normJ"] for r in rows])
    res = {}
    for emin in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        res[emin] = v1 - np.mean([r[f"{pick(r, emin)}_normJ"] for r in rows])
    best = max(res.items(), key=lambda kv: (round(kv[1], 12), kv[0]))[0]
    out = {"version": "selector_v2", "written": "2026-12-13, before any FX1 run", "rule": "paced iff x_hat <= .5 and eta_hat >= eta_min, else full",
           "eta_min": best, "selection": "factorial_FX1.json selector.v2 on E4 scenarios of the regime study",
           "improvement_over_v1_by_eta_min": {str(k): float(v) for k, v in res.items()},
           "e4_scenarios": rows}  # fmt: skip
    (TX / "selector_v2.json").write_text(json.dumps(out, indent=1) + "\n")
    for fb in sorted({r["feedback"] for r in rows}):
        rr = [r for r in rows if r["feedback"] == fb]
        print(f"{fb:22s} eta {np.mean([r['eta'] for r in rr]):.3f}  full {np.mean([r['full_normJ'] for r in rr]):.3f}  paced {np.mean([r['paced_normJ'] for r in rr]):.3f}")
    print("improvement over v1 by eta_min:", {k: round(v, 4) for k, v in res.items()}, "-> eta_min", best)


if __name__ == "__main__":
    main()
