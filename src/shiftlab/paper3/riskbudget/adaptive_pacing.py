"""Headroom-aware label pacing (HALP; TMLR extension Stage 2, roadmap WP2).

``HALPShield`` is ``RiskBudgetShieldV2`` with one change: the proposed sampling rate on an exposed
round. The v2 paced controller proposes ``target = labels_remaining / (rate_hat * (T - t + 1))``.
HALP multiplies that target by a factor chosen from the current safety slack

    s_t = (R - W_t) / h_ref,   W_t = the shield's own bound if round t is taken as a sampled round,
    h_ref = max(R - 2k, 1),

and, in variant v3, caps the factor at 1 when pending exposure is large relative to h_ref.

Validity. Every input to the factor (W_t's pieces, labels remaining, pending counts) is fixed before
round t's query coin is drawn, so the rate is predictable. The rate then goes through exactly the
v2 path: floor ``pi_min``, the lookahead check against R, the pi = 1 fallback, then veto / rollback.
Accounting (CoinMixture, settlement, reserves, ride-out) is inherited unchanged, so the guarantee of
the existing theorem (predictable per-round rates) applies as is. The reference module is not edited:
``_choose`` below is a copy of ``RiskBudgetShieldV2._choose`` with only the paced-target lines changed
(and with factor 1 it reproduces v2 exactly; see tests/test_adaptive_pacing.py).

Instrumentation (all variants, including factor 1): forced rollbacks split by whether labels were
exhausted at the time, and the number of rounds on which the factor raised / lowered the rate.
"""

from __future__ import annotations

from ..contracts import Paper3Decision, PolicyAdapter, PolicyView
from .shield_v2 import RiskBudgetShieldV2


class HALPShield(RiskBudgetShieldV2):
    def __init__(
        self,
        inner: PolicyAdapter,
        R: float,
        *,
        m_high: float = 1.0,
        m_low: float = 1.0,
        tau_s: float = 0.15,
        tau_hi: float = 0.75,
        cong_thr: float | None = None,
        **kw,
    ):
        super().__init__(inner, R, **kw)
        if m_high < 1.0 or not 0.0 < m_low <= 1.0 or not 0.0 <= tau_s <= tau_hi:
            raise ValueError("need m_high >= 1, 0 < m_low <= 1, 0 <= tau_s <= tau_hi")
        self.m_high, self.m_low, self.tau_s, self.tau_hi, self.cong_thr = m_high, m_low, tau_s, tau_hi, cong_thr

    def reset(self, spec, rng) -> None:
        super().reset(spec, rng)
        self.h_ref = max(self.R - 2 * self.k, 1.0)
        self.n_rollbacks_exhausted = 0
        self.n_rate_up = 0
        self.n_rate_down = 0
        self.n_cong_capped = 0

    def act(self, view: PolicyView) -> Paper3Decision:
        before = self.n_forced_rollbacks
        dec = super().act(view)
        if self.n_forced_rollbacks > before and view.labels_remaining <= 0:
            self.n_rollbacks_exhausted += 1
        return dec

    # ------------------------------------------------------------------ rate factor
    def _factor(self, prev: int) -> float:
        slack = (self.R - self._W(prev, 1, "sampled")) / self.h_ref
        m = self.m_high if slack < self.tau_s else self.m_low if slack > self.tau_hi else 1.0
        if self.cong_thr is not None and m > 1.0:
            pending = self.P1 + self.U  # exposures still booked at their worst case
            if pending / self.h_ref > self.cong_thr:
                self.n_cong_capped += 1
                m = 1.0
        return m

    def _choose(self, view: PolicyView, t: int, prev: int):
        """Copy of RiskBudgetShieldV2._choose; only the paced target is multiplied by ``_factor``."""
        R, lr = self.R, view.labels_remaining
        if lr <= 0:
            w = self._W(prev, 1, "blind")
            return (1, "blind", None, w) if w <= R else (0, None, None, None)
        if self.blind_margin is not None:
            wb = self._W(prev, 1, "blind")
            if wb <= R and R - wb >= self.blind_margin:
                return 1, "blind", None, wb
        pi_p = 1.0
        if self.pi_min < 1.0:
            if self.paced:
                rate = (self.n_dis + 0.25 * 20.0) / (t + 20.0)
                target = lr / max(rate * (self.T - t + 1), 1.0)
                m = self._factor(prev)
                if m != 1.0:
                    base = min(1.0, max(self.pi_min, target)) if target < 1.0 else 1.0
                    target *= m
                    new = min(1.0, max(self.pi_min, target)) if target < 1.0 else 1.0
                    self.n_rate_up += new > base
                    self.n_rate_down += new < base
                if target < 1.0:
                    pi_p = max(self.pi_min, target)
            else:
                pi_p = self.pi_min
        if self.deterministic:
            w = self._W(prev, 1, "blind")
            return (1, "det", pi_p, w) if w <= R else (0, None, None, None)
        if pi_p < 1.0:
            w = self._W(prev, 1, "sampled")
            if w + self._lookahead(pi_p) <= R:
                return 1, "sampled", pi_p, w
        w = self._W(prev, 1, "pi1")
        if w <= R:
            return 1, "pi1", 1.0, w
        return 0, None, None, None


HALP_DIAG = ("n_rollbacks_exhausted", "n_rate_up", "n_rate_down", "n_cong_capped", "n_forced_rollbacks", "n_vetoed_promotions")


def make_halp_arm(spec: dict, T: int):
    """Arm spec {"type": "halp", "inner": ..., "R": ..., "shield": {...v2 kwargs...}, "halp": {...}}."""
    from ..joint.harness import make_policy

    inner = make_policy(spec["inner"], T)
    return HALPShield(inner, spec["R"], **spec.get("halp", {}), **spec["shield"], name=spec["name"])
