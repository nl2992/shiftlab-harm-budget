import numpy as np

from shiftlab.paper3.riskbudget.heldout_families import FAMILIES, burst_rates, heldout_tape, realised_eta

T = 2000


def _many(family, r, d, eta, n=60):
    return [heldout_tape(family, "c", r, d, eta, 1000 + s) for s in range(n)]


def test_burst_rates_keep_the_mean():
    for r in (0.03, 0.10, 0.25):
        hi, lo = burst_rates(r)
        assert abs(0.2 * hi + 0.8 * lo - r) < 1e-12 and 0 <= lo < hi <= 0.95


def test_long_run_rate_is_r_in_every_family():
    for fam in FAMILIES:
        for r in (0.03, 0.25):
            m = np.mean([t.disagree.mean() for t in _many(fam, r, 25, 1.0)])
            assert abs(m - r) < 0.15 * r + 0.004, (fam, r, m)


def test_clustering_and_drift_are_real():
    def window_var(fam):
        v = []
        for t in _many(fam, 0.1, 25, 1.0):
            c = t.disagree.reshape(-1, 100).sum(1)
            v.append(c.var())
        return np.mean(v)

    assert window_var("F1_clustered") > 2.0 * window_var("F3_heavy_tailed")  # bursts vs Bernoulli windows
    f2 = _many("F2_drifting", 0.1, 25, 1.0)
    assert np.mean([t.disagree[T // 2 :].mean() / max(t.disagree[: T // 2].mean(), 1e-9) for t in f2]) > 1.6


def test_delays_and_availability():
    for fam in FAMILIES[:2]:
        d = np.concatenate([t.delay for t in _many(fam, 0.25, 25, 0.5)])
        assert set(np.unique(d)) <= {25, T + 1} and abs((d == T + 1).mean() - 0.5) < 0.03
        assert abs(np.mean([realised_eta(t) for t in _many(fam, 0.25, 25, 1.0)]) - (1 - 25 / T / 2)) < 0.02
    f3 = _many("F3_heavy_tailed", 0.25, 25, 1.0)
    d = np.concatenate([t.delay for t in f3])
    fin = d[d <= T]
    assert np.quantile(fin, 0.99) > 8 * np.median(fin) and d.min() >= 25
    adv_means, fav_means = [], []
    for t in f3:
        correct = t.ell[:, 0] == 1.0  # on a disagreement, model 0 errs iff the challenger is correct
        dis = t.disagree
        adv_means.append(np.minimum(t.delay[dis & ~correct], T).mean())
        fav_means.append(np.minimum(t.delay[dis & correct], T).mean())
    assert np.mean(adv_means) > 1.5 * np.mean(fav_means)  # outcome dependence
    assert np.mean([realised_eta(t) for t in _many("F3_heavy_tailed", 0.25, 25, 0.25)]) < np.mean([realised_eta(t) for t in f3])


def test_reproducible_and_family_specific():
    a, b = heldout_tape("F1_clustered", "c", 0.1, 25, 0.5, 7), heldout_tape("F1_clustered", "c", 0.1, 25, 0.5, 7)
    assert np.array_equal(a.disagree, b.disagree) and np.array_equal(a.delay, b.delay)
    assert not np.array_equal(a.disagree, heldout_tape("F2_drifting", "c", 0.1, 25, 0.5, 7).disagree)
