# Accounting conservatism AC1 (ledger K8, plan T3)

Protocol `configs/tmlr_extension/accounting_AC1.json`, committed before the run. Diagnostics re-run the FX1 tapes (20 seeds per cell) and the natural-delay pairs with the shield's internal state recorded. `analyze_accounting.py`.

## Factorial grid (paced shield)

- Normalised gap (W - (H + k)) / R on deployed rounds: median 0.55, 95th percentile (median over runs) 0.99.
- Share of deployed rounds with W/R >= .8 / .9 / .95: 17% / 9% / 5%.
- Peak realised H/R: median 0.15, maximum 0.92.
- Runs with at least one refused promotion or forced rollback: 53% (full sampling 80%). Hindsight diagnostic: in 90% of those runs the unshielded inner rule stayed within R on the same tape (full sampling: 93%).
- Share of paced queries made with propensity one (fallback): 2%. Mean units pending at promotion: 3.1.

## Natural delays (hotel bookings, NYC 311; paced)

- Median normalised gap 0.42; W/R >= .9 on 13% of deployed rounds; peak H/R 0.83; inner rule within R in 99% of vetoed runs; promotion in 31% of runs.

Per pair and headroom (J/J(never), promotions per run, pending at promotion, peak H/R):

- hotel_bookings__A|14: 1.015, 0.81, 0.4, 0.75
- hotel_bookings__A|50: 1.009, 0.77, 2.4, 0.40
- hotel_bookings__B|14: 1.009, 0.46, 0.8, 0.83
- hotel_bookings__B|50: 0.998, 0.60, 11.3, 0.47
- nyc_311_2024_03__A|14: 1.015, 0.05, 0.0, 0.58
- nyc_311_2024_03__A|50: 1.014, 0.05, 0.0, 0.20
- nyc_311_2024_03__B|14: 1.004, 0.05, 0.0, 0.29
- nyc_311_2024_03__B|50: 1.004, 0.05, 0.0, 0.12

Reading: the booked bound W sits well above the realised harm H+k on most deployed rounds (median gap above), the budget check is active near its limit on a minority of rounds, and the veto counts record how often it acts. The hindsight share is a diagnostic computed with knowledge of the whole tape, not a guarantee. J/J(never) near one on natural delays is a safety validation, not a utility gain.
