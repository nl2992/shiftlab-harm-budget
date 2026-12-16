import pytest
from exact_ref import Tape, enumerate_paths
from test_exact_small_horizon import K, factory

from shiftlab.paper3.riskbudget.adversarial_tapes import AVAILABILITY, TAPES, build_tape


@pytest.mark.parametrize("name", TAPES)
@pytest.mark.parametrize("av", AVAILABILITY)
def test_tape_is_well_formed_and_oblivious(name, av):
    g, z, delay, prop = build_tape(name, 9, 2, av)
    assert len(g) == len(z) == len(delay) == len(prop) == 9
    assert all(f in (0, 1) for f in g) and all(-1 <= v <= 1 for v in z)
    assert all(x is None or x >= 1 for x in delay) and all(p in (0, 1) for p in prop)
    assert build_tape(name, 9, 2, av) == (g, z, delay, prop)


@pytest.mark.parametrize("name", TAPES)
def test_full_sampling_never_exceeds_budget(name):
    t = Tape(*build_tape(name, 8, 2, "fixed_delay"))
    out = enumerate_paths(factory(7.0, 0.05, 1.0), t, K, 99, 2, 0.05, 7.0)
    assert out["max_sup"] <= 7.0 + 1e-9 and out["discrepancies"] == []
