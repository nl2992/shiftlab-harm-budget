# 05H: pending-estimate comparator (post hoc, written before any run)

Date: 2026-11-28. Status: post hoc. All earlier F3 results were already known.

## Question
What does booking unseen deployed rounds at the worst case (1) buy, compared with booking them at a
rate estimated from the labels that have arrived?

## Rules (no tuned parameter)
Both are the full-sampling shield (pi = 1, delta = 0; same inner Wald+cutoff, same label reserve,
same rollback reserve, same ride-out) with one change: every deployed disagreement round whose label
has not arrived (pending, never arriving or unqueried), and the current round, is booked at q, not 1.
- `pend_mean`: q = max(0, mean of x over all disagreement labels released so far); q = 1 before the
  first label.
- `pend_ucb`: q = max(0, 2 u - 1), u = one-sided 95% Wilson upper bound for P(x = +1); q = 1 before
  the first label.
x = +1 when the challenger is wrong and the incumbent right, -1 in the reverse case. Labels released
while undeployed are used too (favourable to the comparator).
Check: with q forced to 1 the actions must equal the full-sampling shield's on every tape.

## Runs
Simulation: 30 regimes, T = 300, the 1,000 confirmation seeds (offset 500000), R in {12, 20, 30};
never, wald_cut, f3_pi1 and stoploss re-run alongside for pairing.
Real streams: 14 streams, 3 feedback conditions, h in {6, 14, 24, 50, 100} (R = 2k + h), 20 policy
seeds (offset 60000), same tapes as the registered real-stream run.

## Reported whatever the outcome
Per arm and budget: share of runs with sup H > R (pooled and worst regime / stream), number of
regimes or stream-budget units above 5%, mean gain over never switching, and gain as a share of
Wald+cutoff's. Output: outputs/harmbudget/riskbudget/pending_estimate/.
