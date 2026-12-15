import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/paper3/riskbudget"))
from analyze_natural_delay_controls import cp_upper  # noqa: E402
from run_natural_delay_controls import control_rng, delays_for  # noqa: E402


def _dall():
    rng = np.random.default_rng(0)
    return rng.integers(1, 5000, size=(4, 300))


def test_natural_is_identity_and_controls_are_reproducible():
    d = _dall()
    assert np.array_equal(delays_for("natural", "p", 1, d), d[1])
    for c in ("natural_perm", "natural_iid"):
        assert np.array_equal(delays_for(c, "p", 2, d), delays_for(c, "p", 2, d))
        assert not np.array_equal(delays_for(c, "p", 2, d), delays_for(c, "p", 3, d))
    assert control_rng("a", 0, "natural_perm").integers(10**9) != control_rng("a", 0, "natural_iid").integers(10**9)


def test_permutation_preserves_the_episode_multiset_and_iid_stays_in_the_pooled_support():
    d = _dall()
    p = delays_for("natural_perm", "p", 0, d)
    assert sorted(p) == sorted(d[0]) and not np.array_equal(p, d[0])
    i = delays_for("natural_iid", "p", 0, d)
    assert set(i) <= set(d.ravel()) and i.shape == d[0].shape and (i >= 1).all()


def test_clopper_pearson_upper_bound():
    assert abs(cp_upper(0, 1000) - (1 - 0.05 ** (1 / 1000))) < 1e-9  # rule of three scale: about 0.0030
    assert cp_upper(5, 1000) > 0.005 and cp_upper(1000, 1000) == 1.0
