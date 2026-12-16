"""One request = the four methods on one tape, so the interface can compare them side by side."""
from __future__ import annotations

from .config import METHODS, RunConfig
from .engine import run
from .presets import PRESETS

HEADROOMS = (6.0, 14.0, 24.0)
SEEDS = (1, 2, 3, 4, 5)


def bundle(preset: str, seed: int = 1, headroom: float = 14.0, delta: float = 0.05) -> dict:
    """Run every method on one preset and return their traces keyed by method name."""
    return {m: run(RunConfig(preset, m, seed, headroom, delta)).to_dict() for m in METHODS}


def catalogue() -> dict:
    return {"presets": [{"name": p.name, "kind": p.kind, "title": p.title, "blurb": p.blurb, "T": p.T, "delay": p.d, "k": p.k} for p in PRESETS.values()],
            "methods": list(METHODS), "headrooms": list(HEADROOMS), "seeds": list(SEEDS)}  # fmt: skip
