"""Trace schema, CSV export and digest.

Row fields (one row per round t = 1..T):
  t            round
  exposed      1 if the two models disagree (a disagreement round; only these rounds can add harm or gain)
  gain         realised gain of the challenger on the round, loss(incumbent) - loss(challenger). Known to the
               sandbox, hidden from the controller until a label for that round is released
  action       model acted on: 0 incumbent, 1 challenger
  query        1 if a label was requested in the round
  released     labels released at the start of the round
  labels_left  label budget remaining after the round
  H            realised harm so far: excess loss against never switching on deployed disagreement rounds, plus k per switch
  W            the shield's booked bound on H at the round: Hb plus the rollback fee k in ordinary deployment, Hb alone in ride-out (null when the shield does not deploy the challenger, and always
               null for the unconstrained method)
  pending      feedback in transit booked by the shield, in units of loss (null for the unconstrained method)
  remaining    R - W: budget left after the booking (null when W is null)
  riding       1 while the controller is in ride-out (irrevocable; the rollback fee is no longer reserved), else 0; persistent,
               unlike the one-round ride_out event
  events       '|'-joined names from: promotion, rollback, veto (promotion refused by the budget check), forced_rollback (rollback
               forced by the check), full_sampling (exposed round queried with propensity one), sampled (exposed round handled with
               a sampling coin at propensity below one; the label is requested only if the coin comes up), blind (exposed round
               booked at one unit with no query), ride_out (the shield reached the point where the remaining horizon cannot
               exhaust the budget)
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import dataclass, field

from .config import RunConfig

SCHEMA = "sandbox_trace_v2"
COLUMNS = ("t", "exposed", "gain", "action", "query", "released", "labels_left", "H", "W", "pending", "remaining", "riding", "events")
EVENTS = ("promotion", "rollback", "veto", "forced_rollback", "full_sampling", "sampled", "blind", "ride_out")
SCOPE = ("The harm guarantee holds under the observation model O1 to O4 of the paper (exogenous outcomes; non-anticipating "
         "label and delay rules), with probability at least 1 - delta for the paced shield and surely for full sampling "
         "and the worst-case reserve. These tapes are synthetic and are not evidence about a real deployment.")  # fmt: skip


def _clean(v):
    if isinstance(v, float):
        return None if math.isnan(v) else round(v, 9)
    return v


@dataclass
class Trace:
    config: RunConfig
    meta: dict  # R, k, T, label_budget, delay, preset title
    rows: list[dict]
    summary: dict
    scope: str = SCOPE
    extra: dict = field(default_factory=dict)

    def digest(self) -> str:
        blob = json.dumps([[_clean(r[c]) for c in COLUMNS] for r in self.rows], separators=(",", ":"))
        return hashlib.sha256(blob.encode()).hexdigest()

    def to_dict(self) -> dict:
        return {"schema": SCHEMA, "config": json.loads(self.config.to_json()), "meta": self.meta, "summary": self.summary,
                "scope": self.scope, "digest": self.digest(), "reproduce": self.config.reproduce_command(),
                "columns": list(COLUMNS), "rows": [[_clean(r[c]) for c in COLUMNS] for r in self.rows]}  # fmt: skip

    def to_json(self, path) -> None:
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=None, separators=(",", ":"))

    def to_csv(self, path) -> None:
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(COLUMNS)
            for r in self.rows:
                w.writerow(["" if _clean(r[c]) is None else _clean(r[c]) for c in COLUMNS])

    @classmethod
    def from_dict(cls, d: dict) -> "Trace":
        if d.get("schema") != SCHEMA:
            raise ValueError("unknown trace schema")
        cols = d["columns"]
        rows = [dict(zip(cols, r)) for r in d["rows"]]
        for r in rows:
            for c in ("gain", "H", "W", "pending", "remaining"):
                if r[c] is None:
                    r[c] = float("nan")
        return cls(RunConfig.from_json(json.dumps(d["config"])), d["meta"], rows, d["summary"], d.get("scope", SCOPE))

    @classmethod
    def read(cls, path) -> "Trace":
        return cls.from_dict(json.load(open(path)))
