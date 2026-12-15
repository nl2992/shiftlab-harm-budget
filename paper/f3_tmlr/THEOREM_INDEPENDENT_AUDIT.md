# Theorem independent audit (ledger item A1)

Scope: Theorem 1 (pathwise risk budget), Lemmas 1 and 2 (Bennett width, exact coin mixture), the settlement construction (Appendix v2), and the code `src/shiftlab/paper3/riskbudget/shield_v2.py`, `bounds_v2.py`.
Method: the proofs were re-derived from the definitions without reading the existing proof audit first; the lemma inequalities were then checked by exact two-point enumeration (`scripts/paper3/riskbudget/audit_lemma_checks.py`, 200,000 draws of (pi, chi, lambda), maximum slack of both inequalities is negative: -1.0e-9); the code was read against the stated accounting.
Status: no logical gap in the theorem. Two statement-level clarifications were applied to `main.tex` (items S1, S2). No change to any number, proof step, or experiment.

## Probability space
Probability is over the shield's query coins, the inner rule's randomisation, and any randomisation of the delay rule. Losses and disagreement flags form a fixed sequence; the delay rule is non-anticipating. Filtration F_{t-}: everything observed before the coin q_t (past coins, released labels, the action, flag and predictable propensity of round t). Verified: pi_t, chi_t, the blind/monitored class of round t, and the released-label set at round t are all F_{t-}-measurable.

## Component table
| Component | Verdict | Basis |
|---|---|---|
| Harm definition | Verified | H_t = sum chi_s + k * (number of switches); chi_s = 0 whenever a_s = 0; chi_s in [-1,1] by O4 |
| Martingale decomposition | Verified | chi_s = chi_s q_s/pi_s + xi_s with E[xi_s | F_{s-}] = 0, Var <= 1/pi_s - 1, xi_s <= max(1, 1/pi_s - 1) (both signs of chi checked) |
| Propensity weighting | Verified | any F_{s-}-measurable pi_s in [pi_min,1]; the coin is fresh, so IPW is unbiased conditionally |
| Pending feedback | Verified | queried-pending booked at 1/pi_s >= chi_s/pi_s; never-returning labels stay pending forever, still bounded |
| Rollback reserve | Verified | W_t includes k beyond fees paid; code `_W` adds `self.k`; Step 3 uses it exactly once |
| Anytime width | Verified | V_t is predictable (function of pi_s), phi and psi are valid MGF bounds, mixture weights sum to one, Ville applies to the weighted sum; each lambda then holds on the event; D is nondecreasing in V |
| Adaptive delays | Verified, wording tightened (S1) | filtration reveals only released labels before q_t; outcome-dependent release is allowed |
| Full sampling, delta = 0 | Verified | pi = 1 gives xi = 0, V = 0, D = 0; bound is a deterministic accounting identity |
| Multiple switches | Verified | n_b, A, P, V, N accumulate across spells; Step 3 applies at the last deployed round before t |

## The eight requested conditions
1. Ranges: chi_t in [-1,1], Z_t in [-1,1] from O4. Checked.
2. pi_t predictable: set by the shield from F_{t-} (label balance, running rate); the shield owns the query on exposed rounds, including the promotion round. Checked in `_choose` and `act`.
3. Query coin independent of the current outcome and delay randomisation given the history: O2 and O3. Checked.
4. Delay rules cannot anticipate the current coin: clarified in S1.
5. Mixture weights sum to one: Bennett lemma uses w_lambda summing to one; the coin lemma uses 1/m each; `CoinMixture` uses len(lams) copies. Dense-grid solver `_solve_mixture` finds the smallest d with log-mean-exp >= ln(1/delta) and returns the upper bracket (conservative); verified numerically (mixture value 2.9957 = ln 20 at the returned width).
6. A label that never returns: stays in P at 1/pi_s. Checked.
7. Query budget exhausted: the round is blind (booked at 1) or the shield rolls back; both covered by Step 1. Checked in `_choose` (`lr <= 0`).
8. Horizon boundary: labels pending at T are booked at 1/pi_s; the ride-out test counts exactly T - t + 1 remaining rounds at one unit each and adds no further fees. Checked.

## The O1 distinction
Statement-level handling: before the audit the distinction was in the "Scope of the guarantee" paragraph and the proof, but the Theorem statement listed O1 among its hypotheses without saying what it is used for.
- S2 (applied): the Theorem now ends with: the inequality concerns the realised quantity H_t and uses O1 only to read H_t as the harm against never switching.
- The concentration step needs only that each chi_s, pi_s and the flag are fixed before the coin q_s and that the coin is fresh. Where deployment changes later outcomes, H_t (defined from the realised inputs and the incumbent's loss on those inputs) remains bounded; the counterfactual harm H* is the quantity that needs O1.

## Statement-level changes applied
- S1: O3 now states the operative condition first: the labels released by the start of round t are determined by the history before q_t and by randomisation independent of the coins q_t, q_{t+1}, ... The previous wording (the current round's delay cannot depend on its query coin) is retained as a special case. Reason: a delay rule whose release time for an earlier label depends on a later coin would be covered by neither the old wording nor the proof; the proof uses the stated condition.
- S2: see above.

## Code against the accounting
- `_W` equals k(N + 1[prev=0]) + k + n_b + A1 + P1 + (S or S + g): matches the paced check in the manuscript (settlement check with U^s and g_t, current round booked at 1 while unsettled).
- N counts promotions and rollbacks, so fees paid are k * N plus this promotion.
- Ride-out: `lhs = kN + n_b + A1 + P1 + S + (T - t + 1)`, matches the manuscript test.
- `D_with` returns the minimum of the union-bound width and the pathwise cap; the cap is dropped when look-ahead psi is added without its cap (conservative).
- Constructor refuses pi_min < 1 with delta = 0, so the delta = 0 path is exactly the full-sampling path.
- `width_scale != 1` is diagnostic only and documented as voiding the guarantee; every reported arm uses 1.0.

## Lower-bound proof spot checks (same pass)
- Proposition 3 (first-promotion exposure): the two environments coincide before j and labels requested at or after j cannot be released before j + d, so actions agree through j + d - 1; A is determined by actions through j + m - 1 <= j + d - 1; the rest of the proof is monotone accumulation of harm. Checked.
- Proposition 1 (no payback certificate): pathwise coupling of histories. Checked.

## Remaining items for the later stages (not gaps in the theorem)
- D1 will confirm by exact enumeration that production and an independent reference give identical W_t and violation probabilities.
- A short sentence in the appendix explaining that the settlement window w affects cost, not validity, is already present ("validity does not depend on w").

Unresolved logical gaps: none.
