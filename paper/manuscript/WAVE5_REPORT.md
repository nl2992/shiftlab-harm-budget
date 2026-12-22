# Wave 5: UNSW-NB15 without the TTL fields (ledger K10, plan T4)

Protocol `configs/tmlr_extension/confirmation_wave5_A5.json`, committed before the build; stream stats committed before any arm ran; seed block ext_wave5. Sensitivity study of one source group; not pooled with the confirmation counts.

| | with all features (wave 3) | without sttl, dttl, ct_state_ttl (wave 5) |
|---|---|---|
| pair A incumbent error | 0.078 | 0.21 |
| pair A disagreement rate | 0.07 | 0.20 |
| pair A exposure ratio x (h=50) | 0.14 | 0.41 |
| pair A Wald's gain against never | 67% | 84% |
| pair A selector J/J(never) | 0.34 | 0.17 |
| pair A share of Wald's gain kept | 98% | 98% |

Runs above R for the full, paced and selector arms across the 6 cells: 0 (95% Wilson upper bound for any pair-cell, 1000 runs each: 0.38%).

Reading: without the TTL fields the incumbent model is weaker and the challenger relatively stronger, so the gain between the two models is larger; the shield keeps 98% of it in both versions. The utility result for this source group does not rely on the TTL fields. Pair B has no gain in either version.
