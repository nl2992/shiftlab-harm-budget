# OpenReview key claims (draft for the authors)

Draft material for the submission form and the cover note. The authors edit it, and the numbers below are the ones the PDF prints (macros in `tables/*.tex`). The abstract is pasted from the PDF, and the LLM disclosure and every administrative field are the authors' to complete.

## One-sentence claim
A shield wrapped around any model-promotion rule keeps the realised cumulative harm of a reversible switch, meaning excess loss against never switching plus switching fees, at most a chosen budget R at every round with probability at least 1 − δ, under delayed, missing and purchased-only feedback, for every fixed loss sequence and admissible delay rule (δ = 0 with full sampling).

## Key claims, evidence and scope
| # | Claim | Evidence in the paper | Scope stated in the paper |
|---|---|---|---|
| C1 | Pathwise harm-budget guarantee | Theorem 1 with the Bennett and exact-coin lemmas; registered simulation of 30 regimes, 0 violations for full sampling; adversarial-tape study (exact enumeration and DP, 9,558 exact cells, no breach above its declared δ) | observation model O1 to O4: exogenous outcomes, non-anticipating delay, bounded losses; the probability is over the query coins |
| C2 | Lower bounds that scope the reserves | Proposition 2: a controller meeting the budget cannot hold a first promotion through more than R − 2k feedback-blind disagreements when the rollback branch binds, and full sampling attains it; Proposition 4: the sampling width is within 2.0 to 3.1 times the smallest expected slack of any valid bound on the grid n ≤ 400, π ∈ {.5, .75}; Proposition 1: delayed feedback cannot certify a switch | conditions stated with each result; the width ratio is tabulated on a grid, not claimed beyond it |
| C3 | What the guarantee costs, and when | worst-case reserve comparator; accounting diagnostics (median gap between booked bound and realised harm about half the budget); utility robustness at four gain thresholds | a cost statement about the paper's arms and streams, with the comparator told R only where stated |
| C4 | An empirical operating map: exposure ratio x, feedback availability, gain rate | factorial study of 324 cells (32,400 runs per arm, no shield violation), Spearman 0.55 with interval [0.38, 0.69] against a pre-stated threshold of 0.4; gain-rate study of 180 cells; held-out families rated partial | an organising principle with empirical guidance, not a calibrated predictor; on three held-out families the median share kept at x < .5 is 17% |
| C5 | Sequential and natural-delay validation | 32 new stream-pairs from 16 streams in 8 application families: no shield arm above R; shield cost below never switching on all 6 gainful pairs (4 source groups); real release times on hotel and NYC 311: 0 of 16,000 shield runs above R | waves 2 to 4 were designed after earlier results, so the waves are sequential validation studies and the pooled counts are descriptive |
| C6 | A reproducible demonstration | sandbox package and interface calling the repository shield; 11 presets, 4 methods, digests reproduced from the command line | synthetic tapes, CPU only; the interface states the O1 to O4 scope |

## What this paper does not claim
- No certificate that a challenger is better. Proposition 1 shows delayed feedback cannot give one without restricting the future.
- No minimax optimality of the shield; the lower bounds scope the reserves on stated conditions.
- No causal generalisation: where the deployed model changes the outcome, a causal reference is needed.
- No calibrated forecast of cost from x alone.

## Suggested keywords (author to confirm)
model promotion, harm budget, delayed feedback, label scarcity, safe deployment, sequential decision making, pathwise guarantee.

## Reviewer-facing pointers
Claims and evidence: Appendix `app:claims` (Table `tab:claims`). Proof-to-code correspondence: `THEOREM_CODE_CORRESPONDENCE.md`. Registered protocols and hashes: `configs/tmlr_extension/` and the appendix on protocols. Reproduction: `REPRO_MANIFEST.json` after K22, and `src/shiftlab/sandbox/README.md`.
