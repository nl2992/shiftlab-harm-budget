import json

import pytest

from shiftlab.sandbox import run
from shiftlab.sandbox.config import RunConfig
from shiftlab.sandbox.presets import PRESETS
from shiftlab.sandbox.trace import COLUMNS, Trace
from shiftlab.sandbox.version import _paths, code_version


@pytest.mark.parametrize("preset", list(PRESETS))
@pytest.mark.parametrize("method", ["full", "paced", "reserve"])
def test_displayed_bound_never_exceeds_R(preset, method):
    tr = run(RunConfig(preset, method, 1, 14.0))
    assert all(r["W"] <= tr.meta["R"] + 1e-6 for r in tr.rows if r["W"] == r["W"])


def test_riding_column_in_schema_and_exports(tmp_path):
    tr = run(RunConfig(next(iter(PRESETS)), "paced", 1, 14.0))
    assert "riding" in COLUMNS
    tr.to_json(tmp_path / "t.json")
    tr.to_csv(tmp_path / "t.csv")
    assert "riding" in (tmp_path / "t.csv").read_text().splitlines()[0]
    assert Trace.read(tmp_path / "t.json").digest() == tr.digest()


def test_cost_metadata_matches_simulation_spec():
    for name, p in PRESETS.items():
        tr = run(RunConfig(name, "full", 1, 14.0))
        if p.kind == "stress":
            assert tr.meta["c_q"] == 0.0
        else:
            assert tr.meta["c_q"] == pytest.approx(p.c_q)


def test_source_fingerprint_covers_dependencies():
    rel = {p.as_posix() for p in _paths()}
    for need in ("bounds_v2.py", "regime_experiments.json", "index.html", "f3_confirmation_arms_v1.json"):
        assert any(r.endswith(need) for r in rel), need
    assert len(code_version()["source_sha256"]) == 16


@pytest.mark.parametrize("preset", list(PRESETS))
@pytest.mark.parametrize("method", ["cusum", "stoploss"])
def test_existing_rules_run_on_every_tape_and_are_reproducible(preset, method):
    a = run(RunConfig(preset, method, 1, 14.0))
    b = run(RunConfig(preset, method, 1, 14.0))
    assert a.digest() == b.digest()
    assert a.summary["labels_used"] <= a.meta["label_budget"]


def test_bundle_holds_every_method_and_shields_stay_within_budget():
    from shiftlab.sandbox.bundle import bundle
    from shiftlab.sandbox.config import ALL_METHODS

    b = bundle("stress/A_all_harm", 1, 14.0)
    assert set(b) == set(ALL_METHODS)
    for m in ("full", "paced", "reserve"):
        assert b[m]["summary"]["within_budget"]
    assert "H" in b["cusum"]["columns"] and "W" not in b["cusum"]["columns"]  # rules without a shield keep only what the page draws
