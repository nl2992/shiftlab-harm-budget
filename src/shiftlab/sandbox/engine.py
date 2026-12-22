"""Run one configuration through the repository's shield and record a trace."""
from __future__ import annotations

import copy
import json

import numpy as np

from shiftlab.harmbudget.contracts import Costs, Paper3Decision, PolicyAdapter, ProblemSpec
from shiftlab.harmbudget.joint.harness import make_policy
from shiftlab.harmbudget.riskbudget.comparators import CusumRollback, StopLossPlugin
from shiftlab.harmbudget.riskbudget.shield_v2 import RiskBudgetShieldV2
from shiftlab.harmbudget.simulation import CONFIG_DIR, run_policy

from .config import RunConfig
from .presets import PRESETS, scenario_tape, stress_tape
from .trace import EVENTS, Trace
from .version import code_version

_ARMS = {a["name"]: a for a in json.loads((CONFIG_DIR / "f3_confirmation_arms_v1.json").read_text())["arms"]}
STRESS_LABEL_FRACTION = 5  # stress tapes: label budget T // 5 (protocol AT1, amendment 1)


class _Scripted(PolicyAdapter):
    """Inner rule on stress tapes: proposes the tape's fixed action sequence."""

    name = "scripted"

    def __init__(self, prop):
        self.prop = prop

    def reset(self, spec, rng):
        pass

    def act(self, view):
        return Paper3Decision(int(self.prop[view.t - 1]), 0)


def _shield_params(cfg: RunConfig) -> dict:
    p = copy.deepcopy(_ARMS["f3v2d_R20"]["shield"])
    if cfg.method == "full":  # every exposed round queried; no sampling width
        p.update(pi_min=1.0, delta=0.0)
    elif cfg.method == "reserve":  # worst-case reserve: unqueried exposed rounds booked at one unit and never credited
        p.update(delta=cfg.delta, deterministic=True)
    else:
        p.update(delta=cfg.delta)
    return p


class _Probe:
    """Wraps ``policy.act`` to record the shield's state after each round without changing any decision."""

    def __init__(self, pol, k):
        self.pol, self.k, self.rows = pol, k, []
        self.is_shield = isinstance(pol, RiskBudgetShieldV2)
        self._act = pol.act
        pol.act = self.act
        self.prev = 0

    def _snap(self):
        p = self.pol
        return {e: getattr(p, a, 0) for e, a in (("veto", "n_vetoed_promotions"), ("forced_rollback", "n_forced_rollbacks"),
                                                 ("full_sampling", "n_pi1"), ("sampled", "n_sampled"), ("blind", "n_blind"))}  # fmt: skip

    def act(self, view):
        b = self._snap() if self.is_shield else {}
        rode = bool(getattr(self.pol, "rode_out", False))
        dec = self._act(view)
        ev = []
        if dec.action == 1 and self.prev == 0:
            ev.append("promotion")
        if dec.action == 0 and self.prev == 1:
            ev.append("rollback")
        W = pend = np.nan
        ride_out = False
        if self.is_shield:
            a = self._snap()
            ev += [e for e in EVENTS if e in a and a[e] > b[e]]
            if not rode and getattr(self.pol, "rode_out", False):
                ev.append("ride_out")
            hb = self.pol.Hb[view.t - 1]
            ride_out = bool(self.pol.riding)
            rollback_reserve = 0.0 if ride_out else self.k  # ride-out is irrevocable: the rollback fee is released
            W = float(hb + rollback_reserve) if np.isfinite(hb) else np.nan
            pend = float(self.pol.P1 + self.pol.Pu + self.pol.U)
        self.rows.append({"released": len(view.released), "W": W, "pending": pend, "riding": int(ride_out), "events": "|".join(sorted(ev, key=EVENTS.index))})
        self.prev = int(dec.action)
        return dec


def run(cfg: RunConfig) -> Trace:
    return _execute(cfg)[2]


def _execute(cfg: RunConfig):
    """Returns (tape, RunRecord, Trace); the first two let tests compare against the repository's own metrics."""
    if cfg.preset not in PRESETS:
        raise KeyError(f"unknown preset {cfg.preset!r}; see preset_names()")
    p = PRESETS[cfg.preset]
    k = p.k
    R = 2 * k + cfg.headroom
    if p.kind == "stress":
        tape, prop, z = stress_tape(p)
        B = cfg.label_budget if cfg.label_budget is not None else max(1, p.T // STRESS_LABEL_FRACTION)
        spec = ProblemSpec(T=p.T, B=B, costs=Costs(c_q=0.0, k=k), delay_known=p.d)
        inner = _Scripted(prop)
    else:
        tape, spec, B0 = scenario_tape(p, cfg.seed)
        B = cfg.label_budget if cfg.label_budget is not None else B0
        spec = ProblemSpec(T=spec.T, B=B, costs=spec.costs, delay_known=spec.delay_known, delay_kind=spec.delay_kind)
        inner = make_policy(_ARMS["wald_cut"]["policy"], p.T)
    if cfg.method == "unconstrained":
        pol = inner
    elif cfg.method == "cusum":
        pol = CusumRollback(inner, 4.0)
    elif cfg.method == "stoploss":
        pol = StopLossPlugin(inner, R)
    else:
        pol = RiskBudgetShieldV2(inner, R, **_shield_params(cfg), name=cfg.method)
    probe = _Probe(pol, k)
    rec = run_policy(pol, tape, spec, cfg.seed)
    a = np.asarray(rec.a, int)
    q = np.asarray(rec.q, int)
    gain = tape.ell[:, 0] - tape.ell[:, 1]
    exposed = tape.disagree.astype(int)
    sw = (a != np.r_[0, a[:-1]]).astype(float)
    H = np.cumsum(np.where((a == 1) & (exposed == 1), -gain, 0.0)) + k * np.cumsum(sw)
    left = B - np.cumsum(q)
    rows = []
    for i in range(p.T):
        r = probe.rows[i]
        W = r["W"]
        rows.append({"t": i + 1, "exposed": int(exposed[i]), "gain": float(gain[i]) if exposed[i] else 0.0, "action": int(a[i]), "query": int(q[i]),
                     "released": int(r["released"]), "labels_left": int(left[i]), "H": float(H[i]), "W": W, "pending": r["pending"], "riding": int(r["riding"]),
                     "remaining": float(R - W) if np.isfinite(W) else float("nan"), "events": r["events"]})  # fmt: skip
    never = float(tape.ell[:, 0].sum())
    sup_H = float(max(0.0, H.max()))
    summary = {"R": R, "sup_H": sup_H, "within_budget": bool(sup_H <= R + 1e-9), "J": float(rec.J), "J_never": never,
               "cost_vs_never": float(rec.J / never) if never > 0 else None, "labels_used": int(q.sum()),
               "promotions": int(sum("promotion" in r["events"] for r in rows)), "rollbacks": int(sum("rollback" in r["events"] for r in rows)),
               "vetoes": int(sum("veto" in r["events"] for r in rows)), "forced_rollbacks": int(sum("forced_rollback" in r["events"] for r in rows))}  # fmt: skip
    meta = {"code_version": code_version(), "preset": p.name, "title": p.title, "kind": p.kind, "T": p.T, "k": k, "R": R, "headroom": cfg.headroom, "delay": p.d, "label_budget": B,
            "c_q": float(spec.costs.c_q), "delta": cfg.delta, "method": cfg.method}  # fmt: skip
    return tape, rec, Trace(cfg, meta, rows, summary)
