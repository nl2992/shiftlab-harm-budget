"""One request = every method on one tape, so the interface can compare them side by side."""
from __future__ import annotations

from functools import lru_cache

from .config import ALL_METHODS, METHODS, RIVALS, RunConfig
from .engine import run
from .presets import PRESETS

HEADROOMS = (6.0, 14.0, 24.0)
SEEDS = (1, 2, 3, 4, 5)
_PLAIN_COLUMNS = ("t", "exposed", "gain", "action", "query", "H", "events")  # all the interface draws for a rule without shield state


def _compact(d: dict) -> dict:
    """Keep only the columns the page draws for a rule without shield state (it has no shield state), so the exported file stays small."""
    idx = [d["columns"].index(c) for c in _PLAIN_COLUMNS]
    return {**d, "columns": list(_PLAIN_COLUMNS), "rows": [[r[i] for i in idx] for r in d["rows"]]}


def bundle(preset: str, seed: int = 1, headroom: float = 14.0, delta: float = 0.05) -> dict:
    """Run every method on one preset and return their traces keyed by method name."""
    out = {}
    for m in ALL_METHODS:
        d = run(RunConfig(preset, m, seed, headroom, delta)).to_dict()
        out[m] = d if m in METHODS[1:] else _compact(d)  # the three shields keep their full state; the other rules have none
    return out


@lru_cache(maxsize=1)
def scoreboard(seeds: tuple = SEEDS, headrooms: tuple = HEADROOMS) -> dict:
    """Summary of every method on every preset: peak harm over seeds and the number of runs within the budget R."""
    cells = {}
    for h in headrooms:
        by_preset = {}
        for name, p in PRESETS.items():
            row = {"R": 2 * p.k + h}
            for m in ALL_METHODS:
                s = [run(RunConfig(name, m, sd, h)).summary for sd in seeds]
                row[m] = {"peak": max(x["sup_H"] for x in s), "within": sum(bool(x["within_budget"]) for x in s), "n": len(s)}
            by_preset[name] = row
        cells[f"{h:g}"] = by_preset
    return {"seeds": list(seeds), "headrooms": list(headrooms), "methods": list(ALL_METHODS), "cells": cells}


def catalogue() -> dict:
    return {"presets": [{"name": p.name, "kind": p.kind, "title": p.title, "blurb": p.blurb, "T": p.T, "delay": p.d, "k": p.k} for p in PRESETS.values()],
            "methods": list(ALL_METHODS), "shields": list(METHODS[1:]), "rivals": list(RIVALS), "headrooms": list(HEADROOMS), "seeds": list(SEEDS)}  # fmt: skip
