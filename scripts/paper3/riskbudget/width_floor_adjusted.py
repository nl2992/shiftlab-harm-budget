"""Floor-adjusted width comparison for prop:width (milestone M1).

Prop. width (ii) bounds sup_seq E[U - S] for valid bounds with U >= s_obs - N. The shield's bound U = S_hat + D_n
(S_hat the inverse-propensity estimate) need not satisfy that floor, so the comparable quantity is the slack of
U_tilde = max(U, s_obs - N): E[U_tilde - S] = D_n + E[(s_obs - N - U)_+]. With constant pi,
s_obs - N - U = -(1/pi - 1) s_obs - N - D_n, which is pointwise largest (same coins) when every chi_s = -1; then it equals
B/pi - n - D_n with B ~ Bin(n, pi). So sup_seq E[U_tilde - S] = D_n + E[(B/pi - n - D_n)_+], computed exactly here.
Also checked by brute force over all count vectors (a, z, b) for n <= 25.
Output: results/riskbudget/width_floor_adjusted.json (rows of width_lower_bound.json plus the adjusted slack and ratio).
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path

import numpy as np
from scipy.stats import binom

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"


def excess_all_minus(n, pi, D):
    b = np.arange(n + 1)
    return float(np.sum(binom.pmf(b, n, pi) * np.maximum(b / pi - n - D, 0.0)))


def excess_counts(a, z, bm, pi, D):
    """E[(s_obs - N - U)_+] for a sequence with a (+1), z (0), bm (-1) entries."""
    tot = 0.0
    for qa, qz, qb in itertools.product(range(a + 1), range(z + 1), range(bm + 1)):
        p = binom.pmf(qa, a, pi) * binom.pmf(qz, z, pi) * binom.pmf(qb, bm, pi)
        s_obs = qa - qb
        N = (a + z + bm) - (qa + qz + qb)
        tot += p * max(-(1 / pi - 1) * s_obs - N - D, 0.0)
    return tot


def main():
    rows = json.loads((RES / "width_lower_bound.json").read_text())
    for r in rows:
        n, pi, D, L = r["n"], r["pi"], r["D_shield"], r["L_star"]
        ex = excess_all_minus(n, pi, D)
        if n <= 25:  # brute-force check that all -1 is the worst sequence
            worst = max(excess_counts(a, z, n - a - z, pi, D) for a in range(n + 1) for z in range(n + 1 - a))
            assert abs(worst - ex) < 1e-9, (worst, ex)
        r.update(floor_excess=ex, slack_adjusted=D + ex, ratio_adjusted=(D + ex) / L)
        print(f"pi {pi} delta {r['delta']} n {n}: D {D:.2f} excess {ex:.4f} L* {L:.2f} ratio {r['ratio']:.3f} -> {r['ratio_adjusted']:.3f}")
    (RES / "width_floor_adjusted.json").write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    main()
