"""Held-out mechanism families for the exposure-map validation (protocol heldout_exposure_HV1).

Persistent-benefit regime (p = 0.75) with the base regime simulator's loss construction; only the
disagreement process and the delay process change:
  F1_clustered    Markov-modulated bursts of disagreements, fixed delay d, outcome-independent dropout
  F2_drifting     disagreement rate drifting linearly from 0.4 r to 1.6 r, fixed delay d, dropout
  F3_heavy_tailed stationary disagreements, outcome-dependent heavy-tailed delays and dropout
Delays live on the tape and are drawn without reference to any policy coin (admissible under O3).
"""
from __future__ import annotations

import zlib

import numpy as np
from scipy.special import ndtr

from ..simulation import Tape

FAMILIES = ("F1_clustered", "F2_drifting", "F3_heavy_tailed")
P_BENEFIT, E_BOTH = 0.75, 0.1
BURST_SHARE, BURST_LEN, BURST_MULT, BURST_CAP = 0.2, 50.0, 3.0, 0.95
PARETO_ALPHA, ADVERSE_SCALE, P_DROP_ADV, P_DROP_FAV = 1.5, 2.0, 1.5, 0.5


def burst_rates(r: float) -> tuple[float, float]:
    hi = min(BURST_CAP, BURST_MULT * r)
    return hi, (r - BURST_SHARE * hi) / (1.0 - BURST_SHARE)


def _disagree(family: str, r: float, T: int, rng: np.random.Generator) -> np.ndarray:
    if family == "F1_clustered":
        hi, lo = burst_rates(r)
        p_leave = 1.0 / BURST_LEN
        p_enter = p_leave * BURST_SHARE / (1.0 - BURST_SHARE)  # stationary share of the burst state = BURST_SHARE
        u, v = rng.random(T), rng.random(T)
        s = rng.random() < BURST_SHARE
        rate = np.empty(T)
        for t in range(T):
            rate[t] = hi if s else lo
            s = (u[t] >= p_leave) if s else (u[t] < p_enter)
        return v < rate
    if family == "F2_drifting":
        t = (np.arange(T) + 0.5) / T
        return rng.random(T) < r * (0.4 + 1.2 * t)
    return rng.random(T) < r


def heldout_tape(family: str, cell_id: str, r: float, d: int, eta: float, seed: int, T: int = 2000) -> Tape:
    if family not in FAMILIES:
        raise ValueError(family)
    rng = np.random.default_rng([int(seed), zlib.crc32(f"{family}|{cell_id}".encode()), 17])
    challenger_correct = ndtr(rng.standard_normal(T)) < P_BENEFIT
    disagree = _disagree(family, r, T, rng)
    shared_err = (rng.random(T) < E_BOTH).astype(float)
    ell0 = np.where(disagree, challenger_correct.astype(float), shared_err)
    ell1 = np.where(disagree, 1.0 - ell0, shared_err)
    x = np.column_stack([rng.standard_normal(T), rng.standard_normal(T)])
    u_drop, u_tail = rng.random(T), rng.random(T)  # drawn last, independent of everything above
    if family == "F3_heavy_tailed":
        adverse = disagree & ~challenger_correct  # labels unfavourable to the challenger
        scale = d * np.where(adverse, ADVERSE_SCALE, 1.0)
        base = np.ceil(scale * (1.0 - u_tail) ** (-1.0 / PARETO_ALPHA))  # classical Pareto, minimum = scale
        p_drop = np.where(adverse, min(1.0, P_DROP_ADV * (1 - eta)), P_DROP_FAV * (1 - eta))
        delay = np.where(u_drop < p_drop, T + 1, np.minimum(base, T + 1))
    else:
        delay = np.where(u_drop < (1.0 - eta), T + 1, d)
    return Tape(np.column_stack([ell0, ell1]), disagree, x, delay.astype(int), {"family": family, "cell": cell_id, "seed": int(seed)})


def realised_eta(tape: Tape) -> float:
    T = tape.T
    dis = np.asarray(tape.disagree, bool)
    if not dis.any():
        return 1.0
    return float(((np.arange(1, T + 1) + np.asarray(tape.delay))[dis] <= T).mean())
