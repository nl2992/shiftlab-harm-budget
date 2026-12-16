"""Deterministic adversarial tapes (protocol configs/tmlr_extension/adversarial_tapes_AT1.json).

Each builder returns plain tuples ``(g, z, delay, prop)``: disagreement flags, challenger gains on the round
(``chi = -z`` when exposed), label delay per round (int >= 1, or None for a label that never returns) and the
inner rule's proposed action. Everything is a function of ``(T, d, availability)`` and is fixed before any query
coin is drawn, so the tape is oblivious.
"""
from __future__ import annotations

AVAILABILITY = ("immediate", "fixed_delay", "adverse_dropout")
TAPES = ("A_all_harm", "B_delayed_reversal", "C_alternating", "C_alternating_switching", "D_late_deterioration", "E_sparse_bursts")


def _gains(name: str, T: int, d: int):
    if name == "A_all_harm":
        return [1] * T, [-1.0] * T
    if name == "B_delayed_reversal":
        c = T // 3
        return [1] * T, [1.0] * c + [-1.0] * (T - c)
    if name.startswith("C_alternating"):
        return [1] * T, [1.0 if i % 2 == 0 else -1.0 for i in range(T)]
    if name == "D_late_deterioration":
        c = (2 * T) // 3
        return [1] * T, [1.0] * c + [-1.0] * (T - c)
    if name == "E_sparse_bursts":
        b, g, z = max(1, d), [], []
        while len(g) < T:
            g += [1] * b + [0] * max(1, d)
        g = g[:T]
        return g, [-1.0 if f else 0.0 for f in g]
    raise ValueError(name)


def _delays(z, d: int, availability: str):
    if availability == "immediate":
        return tuple(1 for _ in z)
    if availability == "fixed_delay":
        return tuple(d for _ in z)
    if availability == "adverse_dropout":
        return tuple(None if v < 0 else d for v in z)
    raise ValueError(availability)


def build_tape(name: str, T: int, d: int, availability: str):
    g, z = _gains(name, T, d)
    prop = tuple((i // 2 + 1) % 2 for i in range(T)) if name == "C_alternating_switching" else (1,) * T
    return tuple(int(x) for x in g), tuple(float(v) for v in z), _delays(z, d, availability), prop
