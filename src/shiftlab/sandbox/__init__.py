"""Harm-budget sandbox backbone.

Runs the repository's own shield implementation (``shiftlab.harmbudget.riskbudget``) on a named preset tape and returns a
round-by-round trace. Nothing here re-implements the accounting: the shield, the inner rule, the tape generator and the
simulation loop are imported from the repository, and this package only records what they do.

    python -m shiftlab.sandbox list
    python -m shiftlab.sandbox run --preset stress/B_delayed_reversal --method paced --seed 1 --out trace.json --csv trace.csv
    python -m shiftlab.sandbox reproduce trace.json

Scope: the guarantee shown by the sandbox holds under the observation model O1 to O4 of the paper (exogenous outcomes,
non-anticipating delay and label rules). Presets are synthetic tapes; no preset is evidence about a real deployment.
"""
from .config import METHODS, RunConfig
from .engine import run
from .presets import PRESETS, preset_names
from .trace import Trace

__all__ = ["METHODS", "PRESETS", "RunConfig", "Trace", "preset_names", "run"]
