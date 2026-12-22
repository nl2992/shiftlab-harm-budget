# Worst-case reserve as the primary matched comparator (ledger K11, plan T5)

Re-analysis of the FX1 factorial runs (post-hoc; same tapes, budget, delay, label budget and seeds for every arm). Median share of Wald's gain kept on gainful cells with x < .5.

| Feedback | h | cells | paced | full | reserve | paced - reserve (median, paired) |
|---|---|---|---|---|---|---|
| fixed | 14 | 15 | 51% | 55% | 1% | +47 pts |
| fixed | 50 | 23 | 97% | 52% | 34% | +32 pts |
| fixed | 100 | 29 | 98% | 61% | 72% | +3 pts |
| dropout30 | 14 | 15 | -3% | 27% | -2% | -0 pts |
| dropout30 | 50 | 23 | 40% | 46% | 13% | +26 pts |
| dropout30 | 100 | 29 | 84% | 56% | 59% | +16 pts |
| dropout_adverse60 | 14 | 13 | 46% | 57% | 0% | +43 pts |
| dropout_adverse60 | 50 | 20 | 96% | 61% | 16% | +36 pts |
| dropout_adverse60 | 100 | 24 | 97% | 76% | 66% | +32 pts |

Pooled over the 191 gainful cells with x < .5: paced keeps 80% and the reserve 24% of Wald's gain; paired median difference 23 points (bootstrap 95% interval 16 to 32); paced is at least as good on 85% of cells. The reserve buys 0.81x the labels of the paced shield. Runs above R over all cells and the three arms: 0.
