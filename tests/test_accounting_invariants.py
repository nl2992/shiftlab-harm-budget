"""Deterministic edge cases for the frozen TMLR-extension method (roadmap "Safety verification").

Frozen full shield (pi = 1, delta = 0): sup H <= R on every tape, surely.
Frozen paced shield (delta = 0.05): violation frequency over coin seeds within delta + 3 se.
Frozen selector: whichever shield it picks keeps the same guarantee, since the pick is made before
the episode from label-free history (it never sees the episode's own outcomes).
Edge tapes: all harm, all gain, alternating, no disagreements, every round a disagreement with
labels that never arrive, sparse bait; budgets h = 0 (R = 2k), R < 2k, B = 0 and B = 1 (immediate
label exhaustion); inner rules that always propose, flip every round, and promote late (ride-out).
"""

import copy
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent / "paper3" / "riskbudget"))
from test_shield import hand_tape

from shiftlab.paper3.baselines import AlwaysChallenger
from shiftlab.paper3.contracts import Costs, Paper3Decision, PolicyAdapter, ProblemSpec
from shiftlab.paper3.riskbudget import RiskBudgetShield, harm_summary
from shiftlab.paper3.riskbudget.harness_v2 import make_arm_v2
from shiftlab.paper3.riskbudget.shield_selector import EpisodeFeatures, Selector
from shiftlab.paper3.riskbudget.shield_v2 import RiskBudgetShieldV2
from shiftlab.paper3.simulation import CONFIG_DIR, run_policy

T, K = 200, 5.0
SRC = {a["name"]: a for a in json.loads((CONFIG_DIR / "f3_confirmation_arms_v1.json").read_text())["arms"]}
FROZEN = json.loads((Path(__file__).parents[1] / "configs/tmlr_extension/frozen_method.json").read_text())


class _Flip(PolicyAdapter):
    name = "flip"

    def reset(self, spec, rng):
        pass

    def act(self, view):
        return Paper3Decision(int(view.t % 2 == 0), query=True)


class _Late(PolicyAdapter):
    name = "late"

    def reset(self, spec, rng):
        self.T = spec.T

    def act(self, view):
        return Paper3Decision(int(view.t >= self.T - 15), query=True)


def tapes():
    alt = np.where(np.arange(T) % 2 == 0, 1.0, -1.0)
    bait = np.r_[np.ones(30), -np.ones(T - 30)]
    return {
        "all_harm_d5": hand_tape(-np.ones(T), 5, T=T),
        "all_harm_never": hand_tape(-np.ones(T), T + 1, T=T),
        "all_gain_d5": hand_tape(np.ones(T), 5, T=T),
        "alternating_d3": hand_tape(alt, 3, T=T),
        "no_disagreement": hand_tape(np.zeros(T), 5, T=T),
        "bait_then_harm_d20": hand_tape(bait, 20, T=T),
        "bait_sparse_never": hand_tape(np.where(np.arange(T) % 3 == 0, bait, 0.0), T + 1, T=T),
    }


def spec(B, d):
    return ProblemSpec(T=T, B=B, costs=Costs(c_q=0.05, k=K, c_compute=0.0), delay_known=d)


def frozen_arm(kind, R, window):
    a = copy.deepcopy(SRC["f3_pi1_R20" if kind == "full" else "f3v2d_R20"])
    a["R"] = R
    if kind == "paced":
        a["shield"]["window"] = int(window)
    return a


def with_inner(kind, R, window, inner):
    sh = make_arm_v2(frozen_arm(kind, R, window), T)
    assert isinstance(sh, RiskBudgetShield if kind == "full" else RiskBudgetShieldV2), type(sh)
    sh.inner = inner
    return sh


INNERS = {"always": AlwaysChallenger, "flip": _Flip, "late": _Late}
RS = (2 * K - 1, 2 * K, 2 * K + 4, 2 * K + 14)  # R < 2k, h = 0, h = 4, h = 14


@pytest.mark.parametrize("inner", list(INNERS))
@pytest.mark.parametrize("B", [0, 1, 200])
def test_full_shield_never_exceeds_budget(inner, B):
    for name, tape in tapes().items():
        d = int(tape.delay[0]) if tape.delay[0] <= T else None
        for R in RS:
            sh = with_inner("full", R, 5, INNERS[inner]())
            rec = run_policy(sh, tape, spec(B, d), 0)
            sup = harm_summary(tape, rec, K)["sup_harm"]
            assert sup <= R + 1e-9, (name, R, B, inner, sup)
            assert rec.ledger["n_queries"] <= B
            if R < 2 * K:
                assert rec.ledger["n_switches"] == 0, (name, R)


@pytest.mark.parametrize("inner", list(INNERS))
def test_paced_shield_violation_rate(inner):
    n, worst = 150, 0.0
    for name, tape in tapes().items():
        d = int(tape.delay[0]) if tape.delay[0] <= T else 5
        for R in RS:
            over = 0
            for s in range(n):
                sh = with_inner("paced", R, d, INNERS[inner]())
                rec = run_policy(sh, tape, spec(60, d), s)
                over += harm_summary(tape, rec, K)["sup_harm"] > R + 1e-9
                assert rec.ledger["n_queries"] <= 60
            worst = max(worst, over / n)
            assert over / n <= 0.05 + 3 * np.sqrt(0.05 * 0.95 / n), (name, R, inner, over)
    print("worst paced violation frequency", worst)


def test_no_disagreement_costs_only_fees():
    tape = tapes()["no_disagreement"]
    for kind in ("full", "paced"):
        sh = with_inner(kind, 2 * K + 14, 5, AlwaysChallenger())
        rec = run_policy(sh, tape, spec(200, 5), 0)
        assert harm_summary(tape, rec, K)["sup_harm"] <= K * rec.ledger["n_switches"] + 1e-9


def test_frozen_selector_matches_frozen_file_and_picks_before_episode():
    p = FROZEN["primary"]
    assert "tau_x=0.5" in p["module"] and "rho_prior=0.118225" in p["module"]
    sel = Selector("frozen", "exposure", tau_x=0.5, low="paced", default="full", rho_prior=0.118225)
    assert sel.choose(EpisodeFeatures(None, 24, 14, 200, 2000)) == "paced"  # 0.118 * 24 / 14 = 0.20
    assert sel.choose(EpisodeFeatures(None, 100, 14, 200, 2000)) == "full"  # 0.84
    assert sel.choose(EpisodeFeatures(0.3, 100, 50, 200, 2000)) == "full"  # 0.6
    assert sel.choose(EpisodeFeatures(0.2, 100, 50, 200, 2000)) == "paced"  # 0.4
    assert sel.choose(EpisodeFeatures(0.2, 100, 0, 200, 2000)) == "full"  # h <= 0


def test_frozen_arm_parameters_match_frozen_file():
    full, paced = SRC["f3_pi1_R20"]["shield"], SRC["f3v2d_R20"]["shield"]
    assert full["pi_menu"] == [1.0] and full["delta"] == 0.0 and full["label_reserve_frac"] == 0.25
    assert paced["delta"] == 0.05 and paced["pi_min"] == 0.5 and paced["label_reserve_frac"] == 0.25
    assert FROZEN["setting"]["k"] == K


def test_flip_inner_is_used_and_fees_cap_switching():
    """Guards against a vacuous pass: the injected inner must drive repeated promote/rollback,
    and the switching fees (charged to the budget) must cap how often."""
    tape = tapes()["all_gain_d5"]
    for kind in ("full", "paced"):
        rec = run_policy(with_inner(kind, 24, 5, _Flip()), tape, spec(200, 5), 0)
        assert 3 <= rec.ledger["n_switches"] <= 24 // K
        assert harm_summary(tape, rec, K)["sup_harm"] <= 24 + 1e-9
