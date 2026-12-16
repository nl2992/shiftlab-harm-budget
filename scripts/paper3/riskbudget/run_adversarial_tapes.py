"""K2: run the AT1 protocol (configs/tmlr_extension/adversarial_tapes_AT1.json).

    .venv/bin/python scripts/paper3/riskbudget/run_adversarial_tapes.py exact|dp|mc|control [--workers N]

exact  : exact P(sup H > R) by enumerating every coin path of the production shield, with the independent reference audit.
dp     : exact dynamic programme for the anytime width at T = 120 (production CoinMixture).
mc     : production shield on the five tapes at the manuscript's headroom and delay values; Wilson upper bounds.
control: the exact tier with the diagnostic width scale 0.3 (must be detectable).
Writes papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/adversarial_<tier>.json.
"""
import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from math import sqrt
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/paper3/riskbudget"))
from exact_ref import Tape, enumerate_paths, harm_path  # noqa: E402

from shiftlab.paper3.contracts import Costs, Paper3Decision, Paper3Event, PolicyAdapter, PolicyView, ProblemSpec, ReleasedLabel  # noqa: E402
from shiftlab.paper3.riskbudget.adversarial_tapes import AVAILABILITY, TAPES, build_tape  # noqa: E402
from shiftlab.paper3.riskbudget.shield_v2 import RiskBudgetShieldV2  # noqa: E402

OUT = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget"
K = 2.0


def make(R, delta, pi_min, ride, scale=1.0):
    return lambda inner: RiskBudgetShieldV2(inner, R, delta=delta, pi_min=pi_min, paced=True, ride_out=ride, width_scale=scale)


def exact_cell(a):
    name, T, R, d, av, pi_min, delta, ride, scale, B = a
    tape = Tape(*build_tape(name, T, d, av))
    o = enumerate_paths(make(R, delta, pi_min, ride, scale), tape, K, B, d, delta, R)
    return dict(tape=name, T=T, B=B, R=R, h=R - 2 * K, d=d, av=av, pi_min=pi_min, delta=delta, ride=ride, scale=scale,
                p_viol=o["p_viol"], n_paths=o["n_paths"], max_sup=o["max_sup"], disc=len(o["discrepancies"]),
                rode_out=bool(o["rode_out"]), sampled=bool(o["sampled"]))


def exact_grid(scale=1.0):
    cells = []
    for name, R, d, av in itertools.product(TAPES, (5.0, 7.0, 10.0), (1, 2, 3), AVAILABILITY):
        for ride in (True, False):
            cells.append((name, 8, R, d, av, 1.0, 0.05, ride, scale, 99))
            for B in (2, 4, 99):
                for pi_min, delta in itertools.product((0.25, 0.5, 0.75), (0.01, 0.05, 0.10)):
                    cells.append((name, 8, R, d, av, pi_min, delta, ride, scale, B))
        for delta in (0.01, 0.05, 0.10):  # T = 10 only for the half-rate cells with ride-out and a binding budget
            cells.append((name, 10, R, d, av, 0.5, delta, True, scale, 3))
    return cells


class _Inner(PolicyAdapter):
    name = "scripted"

    def __init__(self, prop):
        self.prop = prop

    def reset(self, spec, rng):
        pass

    def act(self, view):
        return Paper3Decision(int(self.prop[view.t - 1]), 0)


def mc_run(tape, R, delta, pi_min, d, seed, T):
    B = T // 5
    spec = ProblemSpec(T=T, B=B, costs=Costs(c_q=0.0, k=5.0), delay_known=d)
    sh = RiskBudgetShieldV2(_Inner(tape[3]), R, delta=delta, pi_min=pi_min, paced=True, ride_out=True)
    rng = np.random.default_rng(seed)
    sh.reset(spec, rng)
    release_at, prev, H, sup, a_prev, nq = {}, 0, 0.0, 0.0, 0, 0
    for t in range(1, T + 1):
        rel = tuple(release_at.pop(t, ()))
        dec = sh.act(PolicyView(t, Paper3Event(t, bool(tape[0][t - 1])), rel, prev, B - nq, 0, None))
        if int(dec.query):
            nq += 1
            dl = tape[2][t - 1]
            if dl is not None and t + dl <= T:
                z = tape[1][t - 1]
                release_at.setdefault(t + dl, []).append(ReleasedLabel(t, t + dl, max(0.0, z), max(0.0, -z)))
        a = int(dec.action)
        if a != a_prev:
            H += 5.0
        if a == 1 and tape[0][t - 1]:
            H += -tape[1][t - 1]
        sup = max(sup, H)
        a_prev, prev = a, a
    return sup


def wilson_hi(x, n, z=1.96):
    p = x / n
    c = (p + z * z / (2 * n) + z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)
    return min(1.0, c)


def mc_cell(a):
    name, T, h, d, av, pi_min, delta, runs, base = a
    R = h + 10.0
    tape = build_tape(name, T, d, av)
    viol = sum(mc_run(tape, R, delta, pi_min, d, base + i, T) > R + 1e-9 for i in range(runs))
    return dict(tape=name, T=T, h=h, R=R, d=d, av=av, pi_min=pi_min, delta=delta, runs=runs, breaches=viol, wilson_hi=wilson_hi(viol, runs))


def dp_tier():
    sys.path.insert(0, str(ROOT / "tests/paper3/riskbudget"))
    from test_exact_small_horizon import exact_violation_probability

    rows = []
    for d in (0.01, 0.05, 0.10):
        for pi in (0.25, 0.5, 0.75):
            for chi in (1.0, 0.5, -0.5, -1.0):
                rows.append(dict(delta=d, pi=pi, chi=chi, T=120, p_viol=exact_violation_probability(pi, chi, d, 120, True)))
    ctl = [dict(pi=pi, chi=chi, scale=0.3, p_viol=exact_violation_probability(pi, chi, 0.05, 120, True, scale=0.3)) for pi in (0.25, 0.5) for chi in (1.0, -1.0)]
    return dict(rows=rows, control=ctl)


if __name__ == "__main__":
    tier = sys.argv[1]
    w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    OUT.mkdir(parents=True, exist_ok=True)
    if tier in ("exact", "control"):
        cells = exact_grid(0.3 if tier == "control" else 1.0)
        if "--limit" in sys.argv:
            cells = cells[:: max(1, len(cells) // int(sys.argv[sys.argv.index("--limit") + 1]))]
        with ProcessPoolExecutor(w) as ex:
            res = list(ex.map(exact_cell, cells, chunksize=8))
    elif tier == "mcfollow":
        prev = json.loads((OUT / "adversarial_mc.json").read_text())
        cells, base = [], 5318900000
        for x in prev:
            if x["pi_min"] < 1 and x["wilson_hi"] > x["delta"]:
                cells.append((x["tape"], x["T"], x["h"], x["d"], x["av"], x["pi_min"], x["delta"], 20000 // 6 + 1, base))
                base += 20000
        # split each cell into six chunks so that the workers share the load
        cells = [c[:7] + (c[7], c[8] + i * c[7]) for c in cells for i in range(6)]
        with ProcessPoolExecutor(w) as ex:
            res = list(ex.map(mc_cell, cells, chunksize=1))
    elif tier == "dp":
        res = dp_tier()
    elif tier == "mc":
        runs = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 400
        cells, base = [], 5318000000
        for T, h, d, av, pi_min, delta, name in itertools.product((300, 600), (14, 50), (1, 5, 14, 50), AVAILABILITY, (0.5, 0.75, 1.0), (0.01, 0.05, 0.10), TAPES):
            if pi_min == 1.0 and delta != 0.05:
                continue
            cells.append((name, T, h, d, av, pi_min, delta, runs, base))
            base += runs
        with ProcessPoolExecutor(w) as ex:
            res = list(ex.map(mc_cell, cells, chunksize=2))
    else:
        raise SystemExit(__doc__)
    (OUT / f"adversarial_{tier}.json").write_text(json.dumps(res))
    print(tier, "done", len(res) if isinstance(res, list) else "")
