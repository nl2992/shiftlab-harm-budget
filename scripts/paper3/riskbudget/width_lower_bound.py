"""Sampling-width tightness (8/10 programme, Stage 5a).

Constant propensity pi, n exposed rounds, chi_s in [-1, 1] fixed, Bernoulli(pi) query coins. Any upper
confidence bound U (a function of which rounds were sampled and their chi) with P(S > U) <= delta for every
fixed sequence, S = sum chi_s, also satisfies it on average over a prior on sequences. Under the prior
chi_s = +1 w.p. p else -1, i.i.d., the unsampled sum T given the data is a sum of N = n - Q i.i.d. signs,
independent of the data, so

    sup_seq E[U - S] >= L*(n, pi, delta) = max_p  min_{delta(.)} E_N[ q_{1 - delta(N)}(T - E T | N) ],
    subject to E_N[delta(N)] <= delta,

solved exactly by a Lagrangian sweep. The shield's slack on any fixed sequence is E[D - M_n] = D_n (E M_n = 0),
with D_n the exact-coin width (bounds_v2.CoinMixture, as in the paced shield). Output: the ratio D_n / L*.
Also the two-point bound: P(U - S >= 2m) >= (1 - pi)^m - delta on the all-favourable sequence.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import binom

from shiftlab.paper3.riskbudget.bounds_v2 import CoinMixture

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/width_lower_bound.json"


def tail_table(N: int, p: float):
    """Centered sum of N signs: support values u_j and survival P(Tc > u_j)."""
    j = np.arange(N + 1)  # number of +1 among N
    vals = 2 * j - N - N * (2 * p - 1)
    pm = binom.pmf(j, N, p)
    sf = np.cumsum(pm[::-1])[::-1] - pm  # P(J > j)
    return vals, sf


def lstar(n: int, pi: float, delta: float, p: float) -> float:
    pN = binom.pmf(np.arange(n + 1), n, 1 - pi)  # N = unsampled count ~ Bin(n, 1 - pi)
    tabs = [tail_table(N, p) for N in range(n + 1)]

    def solve(lam):
        cost, risk = 0.0, 0.0
        for N, (v, sf) in enumerate(tabs):
            if pN[N] < 1e-15:
                continue
            # choose threshold u among support points (or below): minimise u + lam * P(Tc > u)
            obj = v + lam * sf
            i = int(np.argmin(obj))
            cost += pN[N] * v[i]
            risk += pN[N] * sf[i]
        return cost, risk

    lo, hi = 0.0, 1e6
    for _ in range(80):  # smallest lam whose risk <= delta
        mid = (lo + hi) / 2
        _, r = solve(mid)
        if r <= delta:
            hi = mid
        else:
            lo = mid
    c_hi, r_hi = solve(hi)
    c_lo, r_lo = solve(lo)
    if r_lo > r_hi + 1e-12:  # randomise between the two allocations to hit risk = delta exactly
        w = (r_lo - delta) / (r_lo - r_hi)
        w = min(max(w, 0.0), 1.0)
        return (1 - w) * c_lo + w * c_hi
    return c_hi


def width(n: int, pi: float, delta: float) -> float:
    cm = CoinMixture(delta)
    for _ in range(n):
        cm.add(pi)
    return cm.D()


def main() -> None:
    rows = []
    for pi in (0.5, 0.75):
        for delta in (0.01, 0.05, 0.10):
            for n in (25, 100, 400):
                L = max(lstar(n, pi, delta, p) for p in np.linspace(0.05, 0.95, 19))
                D = width(n, pi, delta)
                m = int(np.floor(np.log(1 / (2 * delta)) / -np.log(1 - pi)))  # (1-pi)^m >= 2 delta -> P(slack >= 2m) >= delta
                rows.append({"pi": pi, "delta": delta, "n": n, "D_shield": D, "L_star": L, "ratio": D / L if L > 0 else None, "two_point_2m": 2 * m})
                print(rows[-1], flush=True)
    OUT.write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    main()
