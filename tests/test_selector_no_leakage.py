import numpy as np
import pytest

from shiftlab.paper3.riskbudget.shield_selector import (
    Selector,
    candidate_selectors,
    episode_features,
)


def _stream(seed=0, n=6, T=50):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 2, (n, T)), rng.integers(0, 2, (n, T))


def test_features_ignore_current_and_future_episodes():
    l0, l1 = _stream()
    for e in range(l0.shape[0]):
        f = episode_features(l0, l1, e, 24, 50, 200, 50)
        m0, m1 = l0.copy(), l1.copy()
        m0[e:] = 1 - m0[e:]  # change the episode itself and everything after it
        m1[e:] = 0
        g = episode_features(m0, m1, e, 24, 50, 200, 50)
        assert f == g


def test_features_use_only_disagreement():
    l0, l1 = _stream(1)
    f = episode_features(l0, l1, 3, 24, 50, 200, 50)
    # swapping which model is right on each round keeps disagreement (and so the features) unchanged
    g = episode_features(l1, l0, 3, 24, 50, 200, 50)
    assert f == g
    assert f.rho_hat == pytest.approx((l0[:3] != l1[:3]).mean())


def test_first_episode_and_nonpositive_headroom_use_default():
    l0, l1 = _stream(2)
    f0 = episode_features(l0, l1, 0, 24, 50, 200, 50)
    assert f0.rho_hat is None and f0.x_hat is None
    fz = episode_features(l0, l1, 2, 24, 0, 200, 50)
    assert fz.x_hat is None
    for s in candidate_selectors(default="paced"):
        if s.kind != "fixed":
            assert s.choose(f0) == "paced" and s.choose(fz) == "paced"


def test_exposure_and_resource_rules():
    l0 = np.zeros((2, 100), int)
    l1 = np.zeros((2, 100), int)
    l1[0, :10] = 1  # rho_hat = 0.1 from episode 0
    f = episode_features(l0, l1, 1, 10, 4, 200, 100)  # x = 0.1 * 10 / 4 = 0.25 ; b = 200 / 10 = 20
    assert f.x_hat == pytest.approx(0.25) and f.b_hat == pytest.approx(20)
    assert Selector("a", "exposure", tau_x=0.25, low="full").choose(f) == "full"
    assert Selector("b", "exposure", tau_x=0.2, low="full").choose(f) == "paced"
    assert Selector("c", "resource", tau_x=0.2, low="full", tau_b=50, scarce="full").choose(f) == "full"
    assert len(candidate_selectors()) == 2 + 8 + 18


def test_rho_prior_replaces_missing_history_only():
    l0, l1 = _stream(3)
    f0 = episode_features(l0, l1, 0, 10, 4, 200, 50)
    f2 = episode_features(l0, l1, 2, 10, 4, 200, 50)
    s = Selector("p", "exposure", tau_x=0.5, low="paced", default="full", rho_prior=0.1)  # x = 0.25
    assert s.choose(f0) == "paced"
    assert s.choose(f2) == Selector("q", "exposure", tau_x=0.5, low="paced").choose(f2)
