"""Prospective shield-arm selection (TMLR extension, Stage 1; roadmap WP1).

A selector picks one monitoring mode ("full" = pi = 1 shield, "paced" = frozen v3 paced shield)
for an episode before the episode starts. It may use only information an operator has then:

* rho_hat: disagreement rate of the two models on *earlier* episodes of the same stream. Disagreement
  needs no labels (both models' predictions are logged), so this is observable before the episode.
* d: the declared label delay (known to the operator and to the shield).
* h = R - 2k: the initial harm headroom; B, T: the label budget and horizon.

Nothing here reads the episode's own losses, labels or any arm's outcome. The choice of mode does not
change either shield's guarantee: each arm is a complete shield with its own validity, and the mode is
fixed for the whole episode (no within-episode switching of confidence processes).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

MODES = ("full", "paced")


@dataclass(frozen=True)
class EpisodeFeatures:
    rho_hat: float | None  # None when the stream has no earlier episode
    delay: int
    h: float
    B: int
    T: int

    @property
    def x_hat(self) -> float | None:
        """Exposure-to-headroom ratio rho_hat * d / h (None without history or with h <= 0)."""
        if self.rho_hat is None or self.h <= 0:
            return None
        return self.rho_hat * self.delay / self.h

    @property
    def b_hat(self) -> float | None:
        """Labels per expected disagreement over the episode, B / max(rho_hat T, 1)."""
        if self.rho_hat is None:
            return None
        return self.B / max(self.rho_hat * self.T, 1.0)


def features_from_disagreement(disagree: np.ndarray, e: int, delay: int, h: float, B: int, T: int) -> EpisodeFeatures:
    """Features for episode ``e`` from the prediction-disagreement indicator ``disagree[i, t] = 1{yhat0 != yhat1}``
    (n_ep x T). This is the label-free input: only predictions of episodes ``< e`` are read."""
    if e <= 0:
        return EpisodeFeatures(None, int(delay), float(h), int(B), int(T))
    return EpisodeFeatures(float(np.asarray(disagree[:e], dtype=bool).mean()), int(delay), float(h), int(B), int(T))


def episode_features(l0: np.ndarray, l1: np.ndarray, e: int, delay: int, h: float, B: int, T: int) -> EpisodeFeatures:
    """Features for episode ``e`` from paired per-row 0/1 losses ``l0, l1`` (n_ep x T), for caches that store no
    predictions. For binary classification with 0/1 loss, ``1{l0 != l1} = 1{yhat0 != yhat1}`` (the two models
    disagree exactly when one is right and the other wrong), so this equals the label-free disagreement. Other
    losses are rejected: there the identity fails and the rate would depend on labels.
    """
    if e <= 0:
        return EpisodeFeatures(None, int(delay), float(h), int(B), int(T))
    a, b = np.asarray(l0[:e]), np.asarray(l1[:e])
    if not (np.isin(a, (0, 1)).all() and np.isin(b, (0, 1)).all()):
        raise ValueError("episode_features needs 0/1 losses; pass prediction disagreement to features_from_disagreement")
    return features_from_disagreement(a != b, e, delay, h, B, T)


@dataclass(frozen=True)
class Selector:
    """A prospective rule mapping EpisodeFeatures to a mode.

    kind:
      "fixed"    : always ``mode``.
      "exposure" : x_hat <= tau_x -> ``low``, else the other mode (S2).
      "resource" : scarce labels (b_hat < tau_b) -> ``scarce``; else exposure rule (S3).
    ``default`` is used when the features needed are unavailable (first episode, h <= 0).
    """

    name: str
    kind: str = "fixed"
    mode: str = "full"
    tau_x: float = 0.5
    low: str = "full"
    tau_b: float = 0.25
    scarce: str = "paced"
    default: str = "full"
    rho_prior: float | None = None  # used in place of rho_hat when there is no earlier episode

    def choose(self, f: EpisodeFeatures) -> str:
        if self.kind == "fixed":
            return self.mode
        if f.rho_hat is None and self.rho_prior is not None:
            f = replace(f, rho_hat=float(self.rho_prior))
        x = f.x_hat
        if x is None:
            return self.default
        if self.kind == "resource" and f.b_hat is not None and f.b_hat < self.tau_b:
            return self.scarce
        if self.kind in ("exposure", "resource"):
            return self.low if x <= self.tau_x else _other(self.low)
        raise ValueError(f"unknown selector kind {self.kind!r}")


def _other(m: str) -> str:
    return "paced" if m == "full" else "full"


def candidate_selectors(default: str = "full") -> list[Selector]:
    """The pre-registered Stage 1 candidates (roadmap section 5.2)."""
    out = [Selector("S0_full", "fixed", mode="full"), Selector("S1_paced", "fixed", mode="paced")]
    for tau in (0.25, 0.5, 0.75, 1.0):
        for low in MODES:
            out.append(Selector(f"S2_x{tau}_low{low}", "exposure", tau_x=tau, low=low, default=default))
    for tau in (0.25, 0.5, 1.0):
        for tb in (0.1, 0.25, 0.5):
            for low in MODES:
                out.append(Selector(f"S3_x{tau}_b{tb}_low{low}", "resource", tau_x=tau, low=low, tau_b=tb,
                                    scarce="paced", default=default))  # fmt: skip
    return out
