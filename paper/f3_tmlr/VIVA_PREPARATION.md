# Internal viva preparation (not for submission)

For the authors' own preparation and the mock interviews (plan item T20, an author task). Each entry gives the question a reviewer or action editor is likely to ask, a short answer grounded in the paper, and where to find the support. The answers are drafts for the authors to put in their own words.

## The guarantee
1. **What exactly is guaranteed?** For every fixed loss and disagreement sequence and every non-anticipating delay rule, P(sup_t H_t > R) ≤ δ, where H_t is excess loss against never switching plus switching fees; δ = 0 with full sampling. The probability is over the query coins and any independent randomisation. Theorem 1; Section 3.
2. **Why is the budget measured from never switching, and what does a gain do?** A challenger that has banked a gain G may give back up to R + G from its peak before rollback; this is stated in the scope section. Section 8.
3. **Where does exogeneity enter?** O1: the outcome of a round occurs whichever model is deployed. Where the deployed model changes the outcome, a causal reference is needed and is outside the scope. Introduction, "What the guarantee assumes".
4. **What does the shield cost you in monitoring?** The shadow model runs every round so the disagreement flag exists before acting; this is part of monitoring, not charged to harm, and excluded from J. State it before being asked.
5. **Why does paced sampling carry δ and where is the slack?** The width term is time-uniform (Bennett lemma plus exact-coin lemma). Accounting diagnostics: median gap about 0.55 R, so the bound is conservative in typical runs. Appendix paragraph "How conservative is the accounting?".

## Lower bounds
6. **Is the shield optimal?** No minimax claim. Proposition 2 says no budget-meeting controller can hold a first promotion past R − 2k feedback-blind disagreements when the rollback branch binds and the first promotion has probability above δ, and full sampling attains it. Proposition 4 gives a width within 2.0 to 3.1 times the best expected slack on a stated grid.
7. **Why can delayed feedback not certify a switch?** Two environments can agree on every visible label while the advantage persists in one and reverses in the other. Proposition 1.

## Empirical claims
8. **Is the exposure map a predictor?** No. It is an empirical organising principle: Spearman 0.55, interval [0.38, 0.69], against a pre-stated threshold of 0.4, the lower end near the threshold; held-out families rate it partial and headroom alone, 1/h, is a strong baseline. Say this first.
9. **Why does the held-out retained share (17%) differ from the factorial (91%)?** Different families (clustered, drifting, heavy-tailed outcome-dependent delay) and a harder regime for the x-only predictor, which under-predicts L at x < .5. The paper reports both. Section 6.4.
10. **Are the validation waves independent?** No. Waves 2 to 4 were designed after earlier results were known; each was fixed before any file of its wave was obtained. They are sequential validation studies and pooled counts are descriptive. Wave 5 is a sensitivity check and is not pooled.
11. **Only 6 gainful pairs from 4 source groups: is utility established?** The paper calls the utility results thin and presents the safety result as the main evidence on new data. The selector beats never switching on every gainful pair at four gain thresholds (robustness appendix); the group-level exact intervals are in the same appendix.
12. **Fair comparators?** Only the stop-loss is told R; the calibrated stop-loss and CUSUM were run on separate seeds; a worst-case reserve is the matched budget-aware comparator, and the paced shield is ahead of it by 23 points of retained gain on gainful cells with x < .5 (bootstrap interval in the appendix). The comparison shows where a pathwise guarantee matters, not a ranking against every controller.
13. **Registered, in what sense?** A protocol committed with a hash of its configuration before the runs it governs; a repository record, not an external preregistration. Stated in the introduction.
14. **Why do independent dropouts favour full sampling?** A lost label is lost whether it would have shown benefit or harm, so the paced estimate loses its evidence of benefit; full sampling still sees every label that returns.

## Positioning
15. **How does this differ from DISCERN and other audits?** DISCERN decides whether an update is no worse from labelled disagreements; the harm budget bounds the cost of deploying while that question is open. Complementary objectives table in the appendix.
16. **Nearest bandit or constrained-learning work?** Positioning table in the related-work section: the harm budget is the only entry that bounds the realised cumulative harm of a reversible promotion pathwise with fees, a rollback reserve, delayed or missing purchased labels and a reserve lower bound. The search was repeated on 2026-12-15 (`LITERATURE_REVIEW_2026-12-15.md`).

## Sandbox
17. **Is the interface a second implementation?** No. It calls the repository shield through a probe that records state without changing a decision; digests from the server equal direct runs (tests in `tests/sandbox/`).

## Questions to prepare an answer for in your own words
- A deployment where the loss is unbounded or the disagreement flag is not available before acting.
- Why a budget in loss units rather than a relative one.
- How R and δ would be chosen in practice (Section on choosing the risk level).
