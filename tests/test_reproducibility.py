import pytest

from shiftlab.sandbox import run
from shiftlab.sandbox.config import RunConfig
from shiftlab.sandbox.presets import PRESETS


@pytest.mark.parametrize("method", ["unconstrained", "full", "paced", "reserve"])
def test_identical_configurations_give_identical_digests(method):
    name = next(iter(PRESETS))
    a = run(RunConfig(name, method, 3, 14.0)).digest()
    b = run(RunConfig(name, method, 3, 14.0)).digest()
    assert a == b


def test_different_seed_changes_a_sampled_trace():
    scen = [n for n, p in PRESETS.items() if p.kind == "scenario"][0]
    assert run(RunConfig(scen, "paced", 1, 14.0)).digest() != run(RunConfig(scen, "paced", 2, 14.0)).digest()
