"""A1 audit: numerical checks of Lemma (Bennett) and Lemma (exact coin) against production code.

Exact enumeration (no Monte Carlo): for each pi, chi, lambda the moment E exp(lam*xi) is computed over
the two coin outcomes and compared with the claimed bounds. Also checks the code's psi, grid weights and
that the finite-m mixture width solves the stated Ville condition.
"""
from __future__ import annotations

import numpy as np

from shiftlab.harmbudget.riskbudget.bounds_v2 import CoinMixture

rng = np.random.default_rng(0)
worst_b = worst_c = -np.inf
n = 0
for _ in range(200_000):
    pi = float(rng.uniform(0.05, 1.0))
    chi = float(rng.uniform(-1, 1))
    lam = float(rng.uniform(1e-3, 2.0))
    xi1, xi0 = chi * (1 - 1 / pi), chi  # q=1 (prob pi), q=0 (prob 1-pi)
    mgf = pi * np.exp(lam * xi1) + (1 - pi) * np.exp(lam * xi0)
    b = max(1.0, 1 / pi - 1)
    phi = (np.exp(lam * b) - 1 - lam * b) / b**2
    # Bennett: log mgf <= phi(lam) * Var, Var = chi^2 (1/pi - 1) <= 1/pi - 1  (b taken at this pi: <= b at pi_min)
    worst_b = max(worst_b, np.log(mgf) - phi * (1 / pi - 1))
    psi = CoinMixture(0.05, lams=[lam]).psi(pi)[0]
    worst_c = max(worst_c, np.log(mgf) - psi)
    n += 1
print(f"draws={n}  max[log mgf - Bennett] = {worst_b:.3e} (<=0 required)")
print(f"draws={n}  max[log mgf - psi]     = {worst_c:.3e} (<=0 required)")
assert worst_b <= 1e-12 and worst_c <= 1e-12

# increment upper bound xi <= b = max(1, 1/pi_min - 1)
for pi in (0.05, 0.25, 0.5, 0.9):
    for chi in np.linspace(-1, 1, 41):
        assert chi * (1 - 1 / pi) <= max(1, 1 / pi - 1) + 1e-12 and chi <= max(1, 1 / pi - 1) + 1e-12 or chi > 1

# psi >= 0 with equality at pi = 1; weights sum to one; mixture width solves Ville condition
cm = CoinMixture(0.05)
assert np.all(cm.psi(1.0) == 0) and np.all(cm.psi(0.3) > 0)
for m in (None, 32):
    cm = CoinMixture(0.05, mix_m=m)
    for pi in (0.25, 0.5, 0.8):
        for _ in range(60):
            cm.add(pi)
    d = cm.D_mix() if m is None else cm.D_with()
    lams, P = cm.lams, cm.Psi
    mix = np.logaddexp.reduce(lams * d - P) - np.log(len(lams))
    union_ok = np.max(lams * d - P - np.log(len(lams))) >= -np.log(0.05) - 1e-9 if m is None else True
    print(f"m={m}: width={d:.4f}  log-mixture-at-width={mix:.4f}  target={-np.log(0.05):.4f}")
    assert mix >= -np.log(0.05) - 1e-6 or cm.D() <= cm.cap + 1e-9 and union_ok
print("OK")
