"""Pending-estimate comparator (protocol 05H): the full-sampling shield with one change.

Deployed disagreement rounds without a label, and the current round, are booked at an estimated
harm rate q instead of 1. ``mode="one"`` (q = 1) reproduces the full-sampling shield and is used
only to test that. No guarantee: the estimate uses the labels that happened to arrive.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..contracts import Paper3Decision, PolicyAdapter, PolicyView, ProblemSpec

Z95 = 1.6448536269514722


def wilson_upper(successes: int, n: int, z: float = Z95) -> float:
    if n == 0:
        return 1.0
    p = successes / n
    centre = p + z * z / (2 * n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return float(min(1.0, (centre + half) / (1 + z * z / n)))


class PendingEstimate(PolicyAdapter):
    def __init__(
        self,
        inner: PolicyAdapter,
        R: float,
        mode: str = "mean",
        label_reserve_frac: float = 0.25,
        name: str | None = None,
    ):
        if mode not in ("mean", "ucb", "one"):
            raise ValueError(f"unknown mode {mode}")
        self.inner, self.R, self.mode = inner, float(R), mode
        self.label_reserve_frac = label_reserve_frac
        self.name = name or f"pending_{mode}[{inner.name}|R={R:g}]"

    def reset(self, spec: ProblemSpec, rng: np.random.Generator) -> None:
        self.k, self.T = spec.costs.k, spec.T
        self.L_res = max(0, round(self.label_reserve_frac * spec.B))
        self.inner.reset(spec, np.random.default_rng(int(rng.integers(2**63))))
        self.A = 0.0
        self.N = self.U = 0  # switches; deployed disagreement rounds without a label
        self.n_lab = self.n_bad = 0  # all released disagreement labels; those with x = +1
        self.exposed: set[int] = set()
        self.riding = False
        self.n_forced_rollbacks = 0
        self.n_vetoed_promotions = 0

    def q(self) -> float:
        if self.mode == "one" or self.n_lab == 0:
            return 1.0
        if self.mode == "mean":
            return max(0.0, (2 * self.n_bad - self.n_lab) / self.n_lab)
        return max(0.0, 2.0 * wilson_upper(self.n_bad, self.n_lab) - 1.0)

    def act(self, view: PolicyView) -> Paper3Decision:
        t, prev, g = view.t, view.prev_action, int(view.event.disagree)
        for lab in view.released:
            x = -lab.z
            if x != 0:
                self.n_lab += 1
                self.n_bad += int(x > 0)
            if lab.t_request in self.exposed:
                self.exposed.discard(lab.t_request)
                self.A += x
                self.U -= 1
        v_in = view
        if prev == 0:
            v_in = replace(view, labels_remaining=max(0, view.labels_remaining - self.L_res))
        dec = self.inner.act(v_in)
        base_k = {"compute": dec.compute, "retrain": dec.retrain}
        q = self.q()

        if not self.riding and prev == 1:
            if self.k * self.N + self.A + q * self.U + (self.T - t + 1) <= self.R:
                self.riding = True
        if self.riding:
            return Paper3Decision(1, 0, **base_k)

        action = 0
        if dec.action == 1:
            fees = self.k * (self.N + (1 if prev == 0 else 0)) + self.k
            if fees + self.A + q * (self.U + g) <= self.R:
                action = 1
            elif prev == 1:
                self.n_forced_rollbacks += 1
            else:
                self.n_vetoed_promotions += 1

        query = 0
        if action != prev:
            self.N += 1
        if action == 1:
            if g:
                self.U += 1
                if view.labels_remaining > 0:
                    query = 1
                    self.exposed.add(t)
        elif prev == 0 and dec.query and v_in.labels_remaining > 0:
            query = 1
        return Paper3Decision(action, query, **base_k)
