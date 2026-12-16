# Proof-to-code audit checklist for two author reviewers (ledger K3, plan T6)

Purpose: give two authors a fixed, independent checklist so that the human sign-off can be completed quickly. The loop does not sign off; the sign-off columns are for the authors. Each reviewer fills in their own copy without reading the other's.

Reference documents (read after your own pass, not before): `THEOREM_CODE_CORRESPONDENCE.md` (term-by-term code map), `THEOREM_INDEPENDENT_AUDIT.md` (earlier component audit), `ADVERSARIAL_TAPE_REPORT.md` (implementation checks on fixed tapes), `EXACT_VERIFICATION_REPORT.md`.

Locations in `main.tex`: Theorem 1 `thm:main`; Lemma 1 `lem:bennett`; Lemma 2 `lem:coin`; Settlement lemma `lem:settle` (Appendix C); Propositions `prop:nocert`, `prop:reserves`, `prop:price`, `prop:width`; remaining proofs in Appendix B (`app:proofs`).

| # | Component | What to verify (from the statement and proof alone) | Code location | Machine evidence | Reviewer 1 | Reviewer 2 |
|---|---|---|---|---|---|---|
| 1 | Theorem 1 statement | The probability space (query coins, inner randomisation, delay randomisation), the fixed sequences, Assumption (L), O1 to O4, and the event E on which `H_t + k <= W_t` holds. Probability at least 1 - delta, deterministic at delta = 0. | `shield_v2.py` class docstring and `act` | exact enumeration: 0 discrepancies, 9,558 cells | | |
| 2 | Lemma 1 (Bennett mixture, Ville) | `V_t` predictable; `phi` and `psi` are valid moment-generating-function bounds for both signs of the gain; mixture weights sum to one; Ville's inequality applies to the weighted supermartingale; each lambda holds on E. | `bounds_v2.py` `CoinMixture`, `_psi` | width DP at T=120: largest 0.36 of delta; control (scale 0.3) fails | | |
| 3 | Lemma 2 (exact-coin mixture, predictable propensity) | Propensity `pi_s` is measurable with respect to the past; the coin is fresh; the exact-coin cumulant is used; the union form and the dense mixture both give `d_mix <= d_union`. | `bounds_v2.py` `_solve_mixture`, `D_with` | `LAMBDA_GRID_STUDY.md` | | |
| 4 | Settlement lemma | The settled prefix `s <= t - w` is a deterministic function of t, so the stopped martingale over it is valid at every t; unsettled rounds are booked at one unit. | `shield_v2.py` `while self.uns and self.uns[0] + self.w <= t` | `exact_ref.py` independent reference, 0 discrepancies | | |
| 5 | `A^s, P^s, U^s` bookkeeping | Queried and released: `x/pi`; queried and unreleased: `1/pi`; unqueried settled: 0 (covered by the martingale); unsettled: 1; never-returning labels stay pending. | `As`, `Pu`, `U` | adverse-dropout and never-return tapes in AT1 | | |
| 6 | Width caps | The two deterministic caps (`min(., n_sampled)` and `sum max(1, 1/pi - 1)`) preserve validity for either sign of the gain. | `_S`, `cap_of` | same tapes | | |
| 7 | Look-ahead | Used only to choose the monitoring class; validity needs only `H_t + k <= W_t` at each deployed round. | `_lookahead`, `_choose` | selector-leakage tests | | |
| 8 | Ride-out | Frozen bound at the latching round; no new sampled rounds after latching; no additional promotion or rollback fee; valid until T. | `act` ride-out block | `rode_out` cells in AT1: 1,210 in the B=99 run, more in the amended grid | | |
| 9 | Rollback | The fee `k` is reserved before promotion; a forced rollback at round t charges one switch, already covered by `W_{t-1} <= R`. | `_W`, bookkeeping | `test_invariants_properties.py` | | |
| 10 | Selector | The arm is chosen before the episode from information that does not include the episode's labels. | `shield_selector.py` | `test_selector_no_leakage.py` | | |
| 11 | Code correspondence | Each term of `W_t` in the lemma has a counterpart with the same sign and timing (see the table in `THEOREM_CODE_CORRESPONDENCE.md`). | `shield_v2.py`, `bounds_v2.py` | `exact_ref.py` | | |
| 12 | Lower bounds (scope) | `prop:nocert`: no certification of future payback without restricting the future. `prop:reserves`: `R >= min(2k+e, k+n)` for a first-promotion event of probability above delta with a feedback-blind window of length at most d. `prop:price`: conditional positive gain, fixed delay. `prop:width`: fixed horizon, constant propensity, n <= 400 grid, pi in {.5, .75}. Check that each is claimed only within its assumptions. | n/a | `check_props.py` | | |

## Sign-off record (authors complete)

| Reviewer | Date | Discrepancies found (list, or "none") | Resolved |
|---|---|---|---|
| 1 | | | |
| 2 | | | |

Acceptance criterion (plan T6): two independently completed checklists with no unresolved mathematical discrepancy. No new theorem is added to enlarge the theory section.
