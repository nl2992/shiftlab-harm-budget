"""Deliberately defective copies of the shield, used to confirm the suite can fail (mutation tests)."""
from shiftlab.harmbudget.riskbudget.shield_v2 import RiskBudgetShieldV2


class NoRollbackReserve(RiskBudgetShieldV2):
    def _W(self, prev, g, cls):
        return super()._W(prev, g, cls) - self.k


class NoPromotionFee(RiskBudgetShieldV2):
    def _fees(self, prev):
        return self.k * self.N


class PendingLabelsAtZero(RiskBudgetShieldV2):
    def _W(self, prev, g, cls):
        return super()._W(prev, g, cls) - self.P1


class BlindRoundsUnbooked(RiskBudgetShieldV2):
    def _W(self, prev, g, cls):
        return super()._W(prev, g, cls) - self.nb


class UnsettledAtZero(RiskBudgetShieldV2):
    def _S(self, extra=0):
        return max(0.0, super()._S(extra) - self.U - extra)


MUTANTS = {
    "no rollback reserve": NoRollbackReserve,
    "promotion fee omitted": NoPromotionFee,
    "pending labels booked at zero": PendingLabelsAtZero,
    "blind rounds unbooked": BlindRoundsUnbooked,
    "unsettled sampled rounds booked at zero": UnsettledAtZero,
}


def mutant_factory(cls, R, delta, pi_min):
    return lambda inner: cls(inner, R, delta=delta, pi_min=pi_min, paced=True, ride_out=True)
