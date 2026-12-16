"""Sandbox backbone: runs the repository shield, never re-implements it (ledger K16)."""
import copy
import json

import numpy as np
import pytest

from shiftlab.paper3.contracts import Costs, ProblemSpec
from shiftlab.paper3.riskbudget.harness import make_arm
from shiftlab.paper3.riskbudget.metrics import harm_summary
from shiftlab.paper3.simulation import run_policy
from shiftlab.sandbox import METHODS, PRESETS, RunConfig, Trace, run
from shiftlab.sandbox.__main__ import main
from shiftlab.sandbox.engine import _ARMS, _execute, _Scripted
from shiftlab.sandbox.presets import stress_tape
from shiftlab.sandbox.trace import COLUMNS

STRESS = [n for n in PRESETS if n.startswith("stress/")]
SCEN = [n for n in PRESETS if n.startswith("scenario/")]


def test_preset_inventory():
    assert len(STRESS) == 5 and len(SCEN) == 6


@pytest.mark.parametrize("preset", list(PRESETS))
def test_trace_shape_and_determinism(preset):
    c = RunConfig(preset, "paced", seed=3)
    a, b = run(c), run(c)
    assert len(a.rows) == PRESETS[preset].T and a.digest() == b.digest()
    assert set(a.rows[0]) == set(COLUMNS)
    assert all(r["labels_left"] >= 0 for r in a.rows)


@pytest.mark.parametrize("preset", list(PRESETS))
@pytest.mark.parametrize("method", ["full", "reserve"])
@pytest.mark.parametrize("h", [6.0, 14.0, 24.0])
def test_deterministic_arms_stay_within_budget(preset, method, h):
    t = run(RunConfig(preset, method, seed=1, headroom=h))
    assert t.summary["sup_H"] <= t.summary["R"] + 1e-9
    # the bound the shield books is never below the realised harm plus the rollback fee on deployed rounds
    for r in t.rows:
        if np.isfinite(r["W"]):
            assert r["H"] + t.meta["k"] <= r["W"] + 1e-9


@pytest.mark.parametrize("preset", list(PRESETS))
def test_sup_harm_matches_repository_metric(preset):
    for m in METHODS:
        tape, rec, t = _execute(RunConfig(preset, m, seed=2))
        assert t.summary["sup_H"] == pytest.approx(harm_summary(tape, rec, t.meta["k"])["sup_harm"])


def test_unconstrained_exceeds_budget_where_shield_does_not():
    c = RunConfig("stress/A_all_harm", "unconstrained")
    assert not run(c).summary["within_budget"]
    for m in ("full", "paced", "reserve"):
        assert run(RunConfig("stress/A_all_harm", m)).summary["within_budget"]


@pytest.mark.parametrize("preset", STRESS)
def test_full_matches_repository_v1_full_sampling_shield(preset):
    """The sandbox's full-sampling method makes the same decisions as the frozen v1 full-sampling arm."""
    cfg = RunConfig(preset, "full", seed=1)
    _, rec_sb, _ = _execute(cfg)
    p = PRESETS[preset]
    tape, prop, _ = stress_tape(p)
    spec_arm = copy.deepcopy(_ARMS["f3_pi1_R20"])
    spec_arm.update(R=2 * p.k + cfg.headroom, inner={"kind": "always"})
    pol = make_arm(spec_arm, p.T)
    if p.stress[0] == "C_alternating_switching":
        pol.inner = _Scripted(prop)
    spec = ProblemSpec(T=p.T, B=max(1, p.T // 5), costs=Costs(c_q=0.0, k=p.k), delay_known=p.d)
    rec_v1 = run_policy(pol, tape, spec, 1)
    assert np.array_equal(rec_sb.a, rec_v1.a)


def test_json_csv_roundtrip_and_cli(tmp_path):
    out, csvp = tmp_path / "t.json", tmp_path / "t.csv"
    assert main(["run", "--preset", "scenario/adverse_dropout", "--method", "reserve", "--seed", "4", "--out", str(out), "--csv", str(csvp)]) == 0
    t = Trace.read(out)
    assert t.digest() == json.load(open(out))["digest"]
    assert csvp.read_text().splitlines()[0] == ",".join(COLUMNS)
    assert main(["reproduce", str(out)]) == 0
    d = json.load(open(out))
    d["rows"][5][7] += 1.0  # tamper with H
    json.dump(d, open(out, "w"))
    assert main(["reproduce", str(out)]) == 1


def test_config_validation():
    with pytest.raises(ValueError):
        RunConfig("stress/A_all_harm", "nope")
    with pytest.raises(ValueError):
        RunConfig("stress/A_all_harm", "paced", delta=1.0)
    with pytest.raises(KeyError):
        run(RunConfig("no/such", "paced"))
    c = RunConfig("stress/A_all_harm", "paced", seed=9, label_budget=7)
    assert RunConfig.from_json(c.to_json()) == c and "--label-budget 7" in c.reproduce_command()
