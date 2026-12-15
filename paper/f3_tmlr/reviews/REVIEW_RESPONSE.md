# Response to the three independent reviews (ledger G)

Reviewers (no access to the kill-argument notes): sequential statistics, online learning and safe deployment, empirical ML. Full reviews are in this folder. Counts: Critical 0 / 0 / 0; Major 6 / 9 / 6; Minor 10 / 6 / 8; Optional 5 / 4 / 4. All three recommend major revision; none found a flaw in Theorem 1.

## Fixed in the manuscript (this iteration)
| Issue (reviewer) | Change |
|---|---|
| Proof covers only the Lemma 1 check, not the settlement check that runs (sequential M1) | New Lemma "Settlement bound" with proof in Appendix C; Theorem 1 stated to hold for any check with `H_t + k <= W_t` on the event |
| "Reserves are necessary" overstated; Prop. 2 vacuous at x < .5 (all three) | Section 5 paragraph, abstract and conclusion rescoped: event class, fixed horizon, ablations for the studied regimes; width described as the price of sampling |
| Width lower bound scope (sequential M3) | Abstract and Section 5 state fixed horizon, constant propensity, n <= 400, pi in {.5,.75} |
| "Predictable before deployment" / "leading predictor" vs held-out result (all three) | Introduction, contributions, section title, conclusion: "empirically organised"; held-out retention and the 1/h baseline reported next to the factorial figure; eta hypothesis miss stated |
| Zero-violation counts cannot test the delta-level claim (sequential M4, empirical 3) | New paragraph "What the zero counts show" using the exact enumeration, exact DP and scaled-width control |
| Gainful-pair claim in the abstract (sequential M5a, empirical 2) | Abstract qualifies: pairs identified after the unconstrained gain was known, utility counts descriptive |
| Give-back of R + G only in scope section (OL 5) | One sentence in the Introduction |
| Natural-delay replay shows validity, little benefit (OL 8) | Sentence with the shield's cost range (script-generated) |
| Worst-case reserve nearly ties on real streams (OL 7, empirical 4) | Sentence in the zero-count paragraph with the generated difference |
| Positioning (OL 4) | One related-work sentence on label-efficient prediction and safe policy improvement |

## Deferred to later ledger items
- Interval conventions, unit of analysis, Clopper-Pearson for 0/n, group bootstrap alternative, drop 4-point Spearman intervals (sequential M5b-g, empirical 6): H2.
- Figure and table checks, 12- versus 14-stream headline numbers, gain-filter and sign conventions in real-stream tables (empirical 5, 6): H1, H2.
- Proposition 4 location label (sequential m8), O3 wording (m1), "pathwise" usage (m3): minor wording pass in H.

## Not changed (with reason)
- Cost-side theory for x and the challenger's gain rate (OL 2) is outside the ledger's scope ("no minimax claim without a theorem", no new theory programme); the manuscript states x as empirical.
- Adversarial-tape experiment for the delta level (sequential M4): the exact DP at T = 120 and the scaled-width control already provide it; a new experiment would need its own protocol and is left to the authors' judgement.
