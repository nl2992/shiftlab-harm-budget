"""Sensitivity (review of 2026-12-13, item 3a): pair B with separate preprocessing for the incumbent.

Compares, for every pair-B stream-pair, cell and arm, the registered run (shared preprocessing fitted on the
first 30%) with the sensitivity run (incumbent's preprocessing fitted on its own first 15%). Same arms, seeds
and analysis code as analyze_confirmation.py; only the data and run directories differ.

    .venv/bin/python scripts/harmbudget/riskbudget/analyze_sens_prepB.py
Writes results/riskbudget/sens_prepB_summary.json.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import analyze_confirmation as AC  # noqa: E402

from shiftlab.harmbudget.riskbudget.harness import ROOT  # noqa: E402

SENS_DATA = ROOT / "data/confirmation_losses_sens_prepB"
SENS_RUN = ROOT / "outputs/harmbudget/riskbudget/tmlr_extension/confirmation_sens_prepB"
ARMS = ("selector", "full_wald", "paced_wald", "wald_cut")


def table(data, run, cond, h):
    AC.DATA, AC.D = data, run
    stats_path = data / "stats.json"
    s = json.loads(stats_path.read_text())
    keep = [x for x in s if x["status"] == "built" and x["pair"] == "B"]
    tmp = run / "_stats_B.json"
    tmp.write_text(json.dumps(keep))
    orig = AC.DATA
    try:
        AC.DATA = _Shim(data, tmp)
        return {r["name"]: r for r in AC.pair_table(cond, h)}
    finally:
        AC.DATA = orig
        tmp.unlink()


class _Shim:
    """Path-like: stats.json resolves to the pair-B subset, everything else to the data folder."""

    def __init__(self, base, stats):
        self.base, self.stats = base, stats

    def __truediv__(self, name):
        return self.stats if name == "stats.json" else self.base / name


def main():
    reg_data, reg_run = ROOT / "data/confirmation_losses", ROOT / "outputs/harmbudget/riskbudget/tmlr_extension/confirmation"
    out = {"cells": {}}
    for cond in AC.CONDS:
        for h in (14, 50):
            a, b = table(reg_data, reg_run, cond, h), table(SENS_DATA, SENS_RUN, cond, h)
            rows = []
            for n in a:
                r = {"name": n, "gainful_registered": a[n]["gainful"], "gainful_sensitivity": b[n]["gainful"]}
                for arm in ARMS:
                    r[f"{arm}_normJ"] = [a[n][f"{arm}_normJ"], b[n][f"{arm}_normJ"]]
                    r[f"{arm}_over"] = [a[n][f"{arm}_n_over"], b[n][f"{arm}_n_over"]]
                rows.append(r)
            ok = [r for r in rows if None not in r["selector_normJ"]]
            out["cells"][f"{cond}_h{h}"] = {
                "rows": rows,
                "shield_over_sensitivity": int(sum(r[f"{x}_over"][1] for r in rows for x in ("selector", "full_wald", "paced_wald"))),
                "wald_over": [int(sum(r["wald_cut_over"][0] for r in rows)), int(sum(r["wald_cut_over"][1] for r in rows))],
                "n_gainful": [sum(r["gainful_registered"] for r in rows), sum(r["gainful_sensitivity"] for r in rows)],
                "selector_beats_never_gainful": [sum(r["gainful_registered"] and r["selector_normJ"][0] < 1 for r in rows),
                                                 sum(r["gainful_sensitivity"] and r["selector_normJ"][1] < 1 for r in rows)],
                "max_abs_change_selector_normJ": max(abs(r["selector_normJ"][1] - r["selector_normJ"][0]) for r in ok),
            }  # fmt: skip
    (AC.RESD / "sens_prepB_summary.json").write_text(json.dumps(out, indent=1))
    for k, c in out["cells"].items():
        print(f"{k:22s} shield over (sens) {c['shield_over_sensitivity']} | wald over reg/sens {c['wald_over']} | gainful {c['n_gainful']} | "
              f"selector beats never on gainful {c['selector_beats_never_gainful']} | max |dJ/Jn| selector {c['max_abs_change_selector_normJ']:.3f}")  # fmt: skip
    for r in out["cells"]["clean_h50"]["rows"]:
        print(f"  {r['name']:24s} gainful {r['gainful_registered']}->{r['gainful_sensitivity']} selector {r['selector_normJ']} wald {r['wald_cut_normJ']}")


if __name__ == "__main__":
    main()
