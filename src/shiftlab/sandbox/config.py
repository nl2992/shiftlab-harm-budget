"""Run configuration: everything needed to reproduce a trace."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass

SCHEMA = "sandbox_run_config_v1"
# unconstrained: the inner promotion rule alone (no budget); full: shield with every exposed round queried (delta = 0);
# paced: the paced shield (delta > 0, sampled labels, settlement check); reserve: worst-case reserve (deterministic form of paced).
METHODS = ("unconstrained", "full", "paced", "reserve")
# Existing rules wrapped around the same inner rule: a CUSUM monitor that forces a rollback (h = 4), and a naive stop-loss at the same R
# (books resolved harm and fees only: no reserve for labels in transit). Neither carries a pathwise guarantee; they are shown for comparison.
RIVALS = ("cusum", "stoploss")
ALL_METHODS = METHODS + RIVALS


@dataclass(frozen=True)
class RunConfig:
    preset: str
    method: str = "paced"
    seed: int = 1
    headroom: float = 14.0  # h = R - 2k, so R = 2k + h
    delta: float = 0.05  # level for the paced shield (full and reserve are not randomised in their guarantee)
    label_budget: int | None = None  # None: the preset's own budget

    def __post_init__(self):
        if self.method not in ALL_METHODS:
            raise ValueError(f"method must be one of {ALL_METHODS}, got {self.method!r}")
        if not 0.0 <= self.delta < 1.0:
            raise ValueError("delta must lie in [0, 1)")
        if self.headroom <= 0:
            raise ValueError("headroom must be positive")

    def to_json(self) -> str:
        return json.dumps({"schema": SCHEMA, **asdict(self)}, sort_keys=True)

    @classmethod
    def from_json(cls, s: str) -> "RunConfig":
        d = json.loads(s)
        if d.pop("schema", SCHEMA) != SCHEMA:
            raise ValueError("unknown run-config schema")
        return cls(**d)

    def reproduce_command(self, trace_path: str = "trace.json") -> str:
        b = f" --label-budget {self.label_budget}" if self.label_budget is not None else ""
        return (f"python -m shiftlab.sandbox run --preset {self.preset} --method {self.method} --seed {self.seed} "
                f"--headroom {self.headroom:g} --delta {self.delta:g}{b} --out {trace_path}")  # fmt: skip
