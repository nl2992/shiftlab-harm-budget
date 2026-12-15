# Anytime lower-bound notes (ledger A2, time-boxed, 2026-12-14)

Scope. Proposition 3 is a fixed-horizon, constant-propensity lower bound on the expected slack of a valid sampling bound. This note records what an anytime (time-uniform) counterpart would need, what is known, and a numeric check. No new theorem is claimed and the manuscript's statement of Proposition 3 stays as it is.

## What is known
- For sums of bounded martingale increments, any bound valid at all times at level delta must exceed the fixed-horizon scale by an iterated-logarithm factor: the width is of order sqrt(V (ln ln V + ln(1/delta))) rather than sqrt(V ln(1/delta)) (law of the iterated logarithm; time-uniform boundaries of Howard et al., 2021, already cited as `howard2021time`). This is a statement about unbounded horizons.
- The shield runs on a finite horizon T and its width is evaluated at every round, so the relevant benchmark is the time-uniform one up to T. The finite grid of m=5 variance targets replaces the ln ln V term with ln m, a fixed constant.

## Numeric check (production grid, delta=.05, constant pi)
Ratio of the sampling width D (mixture width, no cap) to the fixed-horizon scale sqrt(2V ln(1/delta)) and to the time-uniform scale sqrt(2V(ln ln V + ln(1/delta))), V = n(1/pi - 1):

| pi | n sampled | V | D | D / fixed scale | D / time-uniform scale |
|---|---|---|---|---|---|
| .5 | 200 | 200 | 43.1 | 1.25 | 1.00 |
| .5 | 2000 | 2000 | 143.3 | 1.31 | 1.01 |
| .25 | 200 | 600 | 78.7 | 1.31 | 1.03 |
| .25 | 1000 | 3000 | 199.5 | 1.49 | 1.14 |
| .1 | 200 | 1800 | 158.2 | 1.52 | 1.18 |
| .1 | 1000 | 9000 | 596.7 | 2.57 | 1.95 |

(Computed with `CoinMixture(0.05).D_mix()`; further rows for n=50 and n=2000 were run and are consistent.)

Reading. Where the accumulated variance V lies inside the grid's range (V up to 1024; the v3 variant extends it to 4096), the width is within about 3% to 18% of the time-uniform scale, which is the scale any anytime bound must respect asymptotically. The ratio grows only where V exceeds the top grid point (pi=.1 with n >= 1000), a region the paced arms rarely reach because the paced rate rises as labels are spent; extending the grid (v3) is the available lever there.

## What a proof would need (not attempted here)
1. A lower bound for the expected slack at a fixed stopping time, uniform over all valid time-uniform bounds, matching Proposition 3 up to the ln ln V term. Candidate route: reduce to the two-point coin family of Proposition 3 and apply a Gaussian-limit LIL lower bound along the variance clock; the pathwise cap and the one-sided structure of the harm need care.
2. Handling of adaptive propensities (paced rate depends on the past), which breaks the constant-pi reduction.

## Decision
No anytime minimax claim is made. The manuscript keeps the fixed-horizon Proposition 3 and may add one sentence: the finite grid stays within a small factor of the time-uniform scale wherever the accumulated variance lies in the grid's range. That sentence needs the macro-generation path (ledger F7) so the factor is script-computed.
