"""A3: finite-lambda grid study. Compares the production 5-point grid with alternatives on width D (with pathwise cap).

Scenarios: constant propensity pi in PIS, n sampled rounds in NS, delta in DELTAS. Candidates keep the same validity
argument (union over m lambdas, or the exact averaged mixture), so any of them is a valid width; the question is size.
Writes paper/manuscript/LAMBDA_GRID_STUDY.md. Adoption rule (ledger A3): worst-case (over all scenarios) relative
improvement >= 10%, i.e. 1 - max ratio >= 0.10; otherwise keep the production grid.
"""
import itertools
from pathlib import Path

import numpy as np

from shiftlab.harmbudget.riskbudget.bounds_v2 import CoinMixture

ROOT = Path(__file__).resolve().parents[3]
PIS = (0.05, 0.1, 0.2, 0.35, 0.5, 0.75)
NS = (5, 10, 20, 50, 100, 200, 500, 1000, 2000)
DELTAS = (0.05, 0.1)


def width(delta, pi, n, **kw):
    cm = CoinMixture(delta, **kw)
    for _ in range(n):
        cm.add(pi)
    return cm.D()


cands = {
    "union m=3 V{8,64,512}": dict(v_targets=(8.0, 64.0, 512.0)),
    "union m=5 production": dict(),
    "union m=8 V geom 2..4096": dict(v_targets=tuple(np.geomspace(2, 4096, 8))),
    "union m=3 V{4,64,1024}": dict(v_targets=(4.0, 64.0, 1024.0)),
    "mixture m=16 (exact avg)": dict(mix_m=16),
    "mixture m=48 (exact avg)": dict(mix_m=48),
}
base = {}
res = {k: [] for k in cands}
for d, pi, n in itertools.product(DELTAS, PIS, NS):
    base[(d, pi, n)] = width(d, pi, n)
    for k, kw in cands.items():
        res[k].append(width(d, pi, n, **kw) / base[(d, pi, n)])
L = ["# Finite-lambda grid study (ledger A3)", "",
     "Script: `scripts/harmbudget/riskbudget/lambda_grid_study.py`. Width D of the sampling mixture (with the pathwise cap) at constant propensity, "
     f"pi in {PIS}, n in {NS} sampled rounds, delta in {DELTAS}; ratio = candidate width / production width, over {len(base)} scenarios.", "",
     "Every candidate is a valid width by the same argument as the production grid (a union over m exponential supermartingales, or the exact average for the mixture rows), so the comparison is about size only.", "",
     "| Candidate | median ratio | best ratio | worst ratio | worst-case improvement (1 - max ratio) |", "|---|---|---|---|---|"]
adopt = []
for k, r in res.items():
    r = np.asarray(r)
    L.append(f"| {k} | {np.median(r):.3f} | {r.min():.3f} | {r.max():.3f} | {1 - r.max():+.1%} |")
    if k != "union m=5 production" and 1 - r.max() >= 0.10:
        adopt.append(k)
L += ["", f"Adoption rule: worst-case improvement >= 10%. Candidates meeting it: {adopt if adopt else 'none'}.", "",
      "Decision: " + ("adopt " + ", ".join(adopt) + " only after a registered re-run." if adopt else
                      "keep the production grid. Alternatives change width by a few percent in typical scenarios and some are wider in others; the registered arms and all reported numbers are unchanged."), "",
      "Note: the exact-mixture option (`mix_m`) already exists in code as a diagnostic and is not used by any registered arm."]
(ROOT / "paper/manuscript/LAMBDA_GRID_STUDY.md").write_text("\n".join(L) + "\n")
print("\n".join(L[6:]))
