"""Recompute the paired reserve comparison and both bootstrap intervals from reserve_paired_cells.csv (no raw runs needed).
The cell-level bootstrap resamples cells; the grouped bootstrap resamples the (r, h) scenario groups. The paper's numbers use
the same function."""
import csv
from pathlib import Path

import numpy as np

CSV = Path(__file__).resolve().parents[3] / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/reserve_paired_cells.csv"


def intervals(diff, keys, B=5000, seed=0):
    """Median paired difference with its cell-level and grouped 95% bootstrap intervals."""
    diff = np.asarray(diff)
    rng = np.random.default_rng(seed)
    ci = lambda s: [float(np.percentile(s, q)) for q in (2.5, 97.5)]  # noqa: E731
    cell = [np.median(rng.choice(diff, len(diff))) for _ in range(B)]
    groups = {}
    for k, d in zip(keys, diff):
        groups.setdefault(k, []).append(d)
    g = list(groups.values())
    grouped = [np.median(np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))])) for _ in range(B)]
    return float(np.median(diff)), ci(cell), ci(grouped), len(g)


if __name__ == "__main__":
    rows = list(csv.DictReader(open(CSV)))
    diff = [float(r["paced_retained"]) - float(r["reserve_retained"]) for r in rows]
    med, cell, grouped, n_groups = intervals(diff, [(r["r"], r["h"]) for r in rows])
    print(f"{len(rows)} cells in {n_groups} groups; median paired difference {100 * med:.0f} points")
    print("cell-level 95% interval", [round(100 * v) for v in cell], "| grouped 95% interval", [round(100 * v) for v in grouped])
    # the published values: 191 cells, median paired difference 23 points, grouped 95% interval 7 to 38
    got = (len(rows), round(100 * med), [round(100 * v) for v in grouped])
    if got != (191, 23, [7, 38]):
        raise SystemExit(f"reserve comparison differs from the published values: {got}")
