# Theorem-to-code correspondence (ledger J2)

Compares Lemma "Settlement bound" (`lem:settle`, Appendix C of `main.tex`) and Theorem 1 with the code that is run: `src/shiftlab/paper3/riskbudget/shield_v2.py` (the paced and full-sampling arms) and `bounds_v2.py` (the width). Read-only audit; no code or manuscript change was needed. Line numbers refer to the files at this commit.

## 1. Terms of the check

| Term in `W_t` (lemma) | Meaning | Code |
|---|---|---|
| `k(N_{t-1} + 1{a_{t-1}=0})` | fees so far plus this round's promotion | `_fees(prev)`: `k*(N + 1 if prev==0)`; `N` is incremented on each promotion and each rollback (bookkeeping block) |
| `+ k` | rollback reserve | `_W`: `+ self.k` |
| `n_b` | blind exposed rounds, booked at 1 | `self.nb`, incremented for class `blind` and for unqueried `det` rounds |
| `A^(1)`, `P^(1)` | pi=1 rounds: released x, pending count | `self.A1`, `self.P1`, updated at release in `act` |
| `A^s`, `P^s` | settled sampled: queried-released `x/pi`; queried-unreleased `1/pi` | `self.As`, `self.Pu` (moved from `Pu` to `As` at release) |
| `U^s` | unsettled sampled rounds booked at 1 | `self.U` |
| `g_t` | current round at worst case | `_W(..., g, cls)`: `+ g` (class `pi1`, `blind`) or `S(extra=g)` (class `sampled`) |
| `D_t` | exact-coin width | `CoinMixture.D()` in `bounds_v2.py` |
| `S` (cap by sample count) | `min(A^s+P^s+U^s+D, n_sampled)` | `_S()`: `min(As + Pu + U + extra + D, n)` |
| width cap `sum max(1, 1/pi-1)` | pathwise cap on the martingale | `CoinMixture.cap_of` and `D_with`: `min(d, cap + extra_cap)` |
| ride-out test | `kN + n_b + A1 + P1 + S + (T-t+1) <= R` | `act`: `lhs = k*N + nb + A1 + P1 + S() + (T-t+1)`, latched in `self.riding` |

## 2. Points checked

1. **Deterministic settled prefix.** Rounds are moved from unsettled to settled when `s + w <= t` (`while self.uns and self.uns[0] + self.w <= t`), a function of `t` only, so the stopped martingale is stopped at a deterministic time.
2. **Queried and released versus unreleased.** A settled queried round is charged `x/pi` if released and `1/pi` if not (`As`, `Pu`); an unqueried settled round adds 0 and is covered by the martingale term. At release, `Pu -= 1/pi` and `As += x/pi`.
3. **Unsettled rounds never released early.** Unsettled rounds stay in `U` (booked at 1) until their settlement time; the release branch only adds to `As` when `e["settled"]` is true.
4. **Current round charged before its coin.** `_W(prev, 1, "sampled")` adds the current round as an unsettled sampled round (`extra=g`), and the coin is drawn after the check, in the bookkeeping block. The propensity (`pi_p`, from the running disagreement rate and labels remaining) is computed from quantities known before the coin, so `pi_s` is predictable.
5. **Caps.** `min(., n_sampled)` holds because `x <= 1` per sampled round, and the width cap holds for either sign of `x` (`cap_of = max(1, 1/pi - 1)`). The cap on `D` is deterministic, so `min(D, cap)` does not enlarge the failure probability.
6. **Union versus mixture width.** In the dense-mixture mode, `_solve_mixture` starts from the union-bound width `hi` and returns a smaller or equal value: at `d = hi` the averaged term is at least `1/delta` because the maximising grid point alone contributes `1/delta`. So the returned width is the mixture width, valid by Ville on the averaged supermartingale, and taking a minimum with the union bound does not double the failure probability. The production grid uses the union form (`mix_m=None`).
7. **Look-ahead.** `_lookahead(pi)` is used only to decide whether to take the sampled branch (`w + lookahead <= R`), not to certify harm. Validity needs only `H_t + k <= W_t` at each deployed round; a later increase in `W` triggers a forced rollback, whose fee is already held in the `+k` reserve. The look-ahead therefore cannot make the check underestimate harm; it only makes the controller more cautious.
8. **Ride-out.** The frozen bound is taken at the latching round; after latching no new sampled rounds are added (later exposed disagreements are blind, `nb += 1`), settlement of earlier unsettled rounds is covered because their frozen contribution is at most `S` on `E`, and no fee is paid while the shield stays deployed.
9. **Forced rollback accounting.** When the check fails at round `t` with the challenger deployed, `H_{t-1} + k <= W_{t-1} <= R` held at the previous deployed round, and the rollback fee at `t` adds `k`, so `H_t <= R`. The same argument covers vetoed promotions (no exposure) and repeated promotions (each promotion increments `N` and the fee term).
10. **Diagnostic scale.** `width_scale != 1` voids the guarantee and is marked `DIAGNOSTIC ONLY` in `bounds_v2.py`; the registered arms use `scale = 1`. The reduced-width mutation in the exact-verification report uses this switch deliberately.

## 3. Assumptions in the code

- O1, O2 and the loss bound: the simulator and the replay harness supply fixed paired losses, flag sequences and delay rules; the controller draws its own coin `rng.random() < pi` after the check. Losses are 0/1, so `x = -z` lies in `[-1, 1]`.
- O3 (non-anticipating delays): the delay rule in the harness sees past coins only; the natural-delay replay uses recorded release times.
- Assumption (L): disagreement flags `g_t` come from the data, and harm is booked only on exposed disagreement rounds (`g = 1`); rounds with `g = 0` add 0 to `x`.

## 4. Independent checks already in the repository

- `exact_ref.py` re-implements the accounting independently; `test_exact_small_horizon.py` compares it with the shield over 6,300 configurations and 7,650 enumerated coin paths with zero discrepancies.
- `test_shield_v2.py`, `test_invariants_properties.py` and `test_bounds_v2.py` check `W <= R` at deployed rounds, ride-out, fees on repeated switches, and the width formula.
- The reduced-width mutation (scale below 1) is detected by the exact dynamic programme, which shows the tests can fail when the width is defective.

## 5. Conclusion

Each term of `W_t` in the lemma has a counterpart in `shield_v2.py` and `bounds_v2.py` with the same sign and timing, and the proof's steps (deterministic prefix, worst-case booking of unsettled and unreleased rounds, valid caps, look-ahead as a choice rule only, latched ride-out) match what the code does. No mismatch was found. A line-by-line human check by a coauthor remains listed under "Needs author".
