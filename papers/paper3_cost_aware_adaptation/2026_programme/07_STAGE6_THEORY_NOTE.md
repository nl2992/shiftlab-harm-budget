# Stage 6 — theory note (2026-12-12)

## Decision
Option A in the roadmap (predictable rate selection from a menu within an episode) was scoped to support HALP. HALP was not adopted (Stage 2), so Option A is not pursued. The method that was adopted, the frozen selector, needs only the episode-level statement below. Option B (a broader lower bound in h, d, ρ, B) and Option C (drawdown control) are out of scope for this extension.

## Corollary (episode-level shield selection)
**Setting.** Episodes e = 1, 2, … are run in order. Episode e has a loss sequence and an admissible delay rule. These are fixed given everything that happened before the episode starts: the adversary is oblivious within the episode, as in Theorem 1. Before episode e starts, a selector maps a history 𝓗_{e−1} to a shield S_e ∈ {full, paced}. The history 𝓗_{e−1} may include earlier episodes' losses, labels and coins. Each shield draws fresh query coins in episode e, independent of 𝓗_{e−1}. The full shield has δ_full = 0; the paced shield has δ_paced = 0.05; both use the same R.

**Claim.** For every episode e, P(sup_t H^{(e)}_t > R) ≤ max(δ_full, δ_paced) = 0.05. The same holds conditionally on 𝓗_{e−1}, and in particular for the shield actually chosen: P(sup_t H^{(e)}_t > R | 𝓗_{e−1}) ≤ δ_{S_e}.

**Proof.** Condition on 𝓗_{e−1}. Then S_e is fixed, and so are episode e's loss sequence and delay rule. The coins of episode e are independent of 𝓗_{e−1}, so their conditional law is their law. Theorem 1 holds for every fixed loss sequence and admissible delay rule, so it applies to the shield S_e: P(sup_t H^{(e)}_t > R | 𝓗_{e−1}) ≤ δ_{S_e} ≤ 0.05. Taking expectations over 𝓗_{e−1} gives the unconditional bound. ∎

**What the frozen selector uses.** It uses only the label-free disagreement indicator 1{ℓ0 ≠ ℓ1} on rows before the episode (`episode_features` reads rows < e). It uses no labels, coins or outcomes from the current episode. The test `tests/test_selector_no_leakage.py` checks this (changing the current or a later episode's rows leaves the choice unchanged). The test `tests/test_accounting_invariants.py` checks the guarantee of each frozen shield on edge tapes.

**What it does not cover.**
1. Switching shields within an episode based on that episode's outcomes. Within the episode, the v2 shield already chooses π from a menu predictably each round and is covered by its own theorem. Switching the accounting process itself mid-episode, as in "full until x̂ is known, then paced", would need the single-accounting-process argument of Option A. It is not claimed.
2. Losses that react to the controller within the episode (an adaptive adversary). This is the same scope as Theorem 1.
3. Episodes counted jointly. The guarantee is per episode. Over E episodes, the union bound gives P(some episode exceeds R) ≤ E·0.05 for paced choices and 0 for full choices.

## Proof checks (roadmap list), for the adopted method
- Predictability: π_t is chosen before the coin each round (existing v2 code); S_e is fixed before the episode (corollary).
- Current coin and no retrospective propensities: unchanged frozen code; exhaustive T = 6–7 enumeration (`tests/test_exhaustive_short_horizon.py`) gives an exact violation probability ≤ 0.011 for v2.
- Settlement, budget exhaustion and no error-budget reset: unchanged frozen code. The edge tests cover B = 0 and 1, labels that never arrive, h = 0 and R < 2k.
- Width accumulation and O3: unchanged frozen code; no new accounting was introduced (HALP not adopted).
