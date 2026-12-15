# TMLR review (empirical ML / experimental methodology): "A Pathwise Harm Budget for Reversible Model Promotion under Delayed, Missing and Scarce Feedback"

## Summary

The paper proposes a "shield" that wraps any model-promotion rule and keeps the cumulative harm of a switch (excess loss against never switching, plus switching fees) below a budget R at every round. It does so by booking labels in transit at their worst case, holding the rollback fee from promotion, and adding a time-uniform width for unsampled rounds. The guarantee is a theorem. The experiments are meant to show that (i) no shield arm exceeds its budget in simulation, on cached real streams, on 32 new stream-pairs and under natural label-release times, and (ii) the price of the guarantee is organised by an exposure ratio x = rd/h and by feedback availability. I checked the headline numbers against the result files and they match. My concerns are not about arithmetic. The empirical evidence for the guarantee is largely non-binding, the evidence that the cost is "predictable" is weaker than the abstract, introduction and conclusion suggest, and the utility evidence on new data rests on 6 pairs from 4 source groups in two families, collected over sequential waves that were extended after seeing results.

## Strengths

- The theory-first design is the right one. The core safety claim is a theorem that holds for every fixed tape and delay rule, and the experiments are explicitly described as consistency checks ("this is a consistency check, not independent evidence", Section 6.3).
- The disclosure standard is unusually high. The text defines "registered" as repository-committed rather than external preregistration. It states that later waves were added after earlier results were known. It reports the 10-versus-12 stream shortfall in wave 1, the post hoc status of ablations and matched controls, and that the 14-stream registered analysis contains two streams kept by an outcome-using screen. It reports both the 12-stream and 14-stream views.
- The four evidence sources are named and separated in Section 7, and the "(i)-(iv)" taxonomy is mostly respected in the results sections. Labels such as "descriptive", "exploratory" and "choose the arm on the same data" appear where they should.
- Negative and unfavourable results are reported. Examples: the exposure-ratio regime at x >= 1 where the shield costs more than never switching; H5 failing (median -0.05 against an expected +0.05); the selector with eta not beating the x-only rule; the held-out Spearman range 0.42-0.63; v3 being worse than the earlier paced arm in places; the calibrated stop-loss reaching the target only by never promoting.
- Controlled ablations (no pending reserve, no rollback reserve, no width, plus a matched control that keeps the width) isolate each reserve. A worst-case-reserve comparator, which keeps the budget without sampling, is included.
- The per-regime Wilson bounds, run counts, seeds and denominators are given in the text. The protocol files are hashed.

## Issues

### Major

**1. "The cost of the guarantee is predictable before deployment" is not supported by the held-out validation (Abstract, Intro, Contributions, Section 8 vs Section 6.4).**
- Quoted claims: "The cost of the guarantee is predictable before deployment" (Intro); "identify the exposure ratio x as the leading predictor of the cost of the guarantee" (Contributions); "The cost of the guarantee is predictable before deployment. The exposure ratio x is the leading predictor" (Conclusion).
- Evidence in the paper itself: on the three held-out simulated families, Spearman 0.42-0.63. The paced shield keeps a median of only "0.17 of Wald's gain where x < .5", against the 91% (factorial) and 97% headline numbers. The mean absolute error is 0.351 with x and eta and 0.435 with x alone, while "the simple baseline 1/h predicts L with error 0.280". So a one-variable baseline beats x, and beats x plus eta, on the only genuinely held-out test.
- The abstract hedges ("an organising principle rather than a calibrated predictor"), but the introduction and conclusion revert to "predictable" and "predictor". The abstract's 91% and 97% come from the same factorial study that supplied the fitted predictors.
- The "held-out" families come from the authors' own simulator generator with changed structure. They are not independent data.
- All utility analyses condition on units where Wald gains at least 5% (factorial, regime, held-out) or 10% (Table 34). This drops the cells where the shield's protection matters most and uses different filters in different analyses.
- Fix:
  - Replace "predictable" and "leading predictor" with "ordinal organising variable".
  - State the held-out median (0.17) next to the 91% wherever 91% is quoted.
  - Report the 1/h and d/h comparisons in the main text. Currently they appear only as a post hoc point-estimate comparison in Appendix Table 15 and in one sentence.
  - Use one gain filter throughout, or show sensitivity to it.
  - Quote the abstract's 91% as "in-sample factorial design, fixed delay", or quote the held-out figure too.

**2. The utility claim on new data is thin and its statistic is partly conditional on the outcome (Abstract, Intro, Section 6.5).**
- Quoted: "On every new stream-pair where switching pays (6 pairs from 4 source groups in two application families), the shield cost less than never switching."
- Checks against the pooled summary file:
  - The 6 gainful pairs are steel A/B (same stream), metropt3 A/B (same stream), one UNSW-NB15 pair and one CIC-IDS2017 pair. Effective independent units are 4, and two of the four groups are both industrial.
  - "Gainful" is defined by Wald's own gain (>= 5% of J(never)), and the shield follows Wald by design. A 6/6 result is therefore close to guaranteed whenever the gain is large.
  - Metropt3 A has a selector ratio of 0.976 and a Wald gain of 0.054, only just above the 5% threshold.
  - With 4 independent groups, 4/4 is compatible with a true success rate of about 47% at the one-sided 95% level (1 - 0.05^(1/4) = 0.53 failure-rate upper bound). The registered 70% threshold is therefore uninformative, and the pooled P1/P2 pass is not strong evidence. The JSON itself notes "too few for a group-bootstrap interval".
  - Waves 2-4 were added after wave 1's results and an external review were known, explicitly to find gainful families ("The first two waves found gainful pairs in industrial data... targeted further families"). Wave 1 also fell short of the protocol's 12-stream minimum (10 streams). The paper says "each wave is a confirmatory study of its own", but the sequence as a whole is a search for favourable families, so the pooled counts carry a forking-paths component. The UNSW-NB15 gain is partly due to time-to-live fields (disclosed).
  - On the other 26 pairs the shield costs up to 16% more than never switching (CTU-13 s10 B at 1.16; Amazon at 1.05). The abstract does not mention this.
- Fix:
  - Report the exact one-sided interval (rule of three on 4 groups) next to every "6 of 6" or "4 of 4".
  - Replace "On every new stream-pair where switching pays" with "on the 6 pairs (4 groups) where unconstrained Wald gained at least 5%, a threshold fixed in advance".
  - Add one sentence to the abstract saying the shield costs more than never switching on a number of pairs (give the count of pairs with selector J/J(never) > 1).
  - Say plainly that waves 2-4 were designed to find gainful families.

**3. The safety evidence is mostly non-binding, so it cannot distinguish a correct from a very loose shield (Sections 6.1, 6.3, 6.5).**
- Where the guarantee is deterministic (full sampling), zero violations is implied by Theorem 1 and is a software check. For the paced arms the observed violation rate is about 1e-4 against a nominal 0.05, so the empirical results cannot reject a bound that is 10 times too loose.
- On most new streams the models rarely disagree: J(never) is as small as 3.9 against R = 24, and the shield "follows" Wald. Zero violations there is vacuous.
- The natural-delay replay is the setting the paper says the theorem is "built for". There the shield does not promote on pair A (Figure 10). Wald exceeds R in only 24 of 16,000 runs and the shield's cost ratio is 0.998-1.016. So the real-release-time test barely stresses the accounting. Pair B is the one binding case.
- Wilson intervals are computed over runs that share a tape. The appendix admits they are "optimistic because runs in an episode share a tape", but the main text states "0.4%" and "1.3%" without this caveat.
- Fix:
  - Report, per pair and cell, a binding diagnostic: the fraction of runs in which the check W_t came within a stated margin of R, or in which the shield vetoed a proposal or forced a rollback, and the largest observed harm divided by R.
  - Count the pairs where the check was ever binding.
  - Add a stress variant for the real and natural-delay streams: inject a harmful tail into the replayed challenger losses, or choose the stream/pair with the most disagreements.
  - Move the shared-tape caveat into the main text wherever a Wilson bound is cited.

**4. The comparison set mostly shows that unconstrained rules lack a guarantee; the informative comparator nearly ties on new data (Sections 6.1-6.2, Table 9, Figure 9).**
- Four of the five main comparators are not told R, and the stop-loss is by design a rule with no pending reserve. The paper acknowledges this ("exceedance measures the absence of a guarantee, not a design flaw").
- The one informative comparator is the worst-case reserve. In Table 9 it is within 0.5-1 percentage point of the shield on every cell (0.975 against 0.970 at h = 14 clean; 0.964 against 0.956 at h = 50). The headline then uses Wald/stop-loss exceedance counts (2,028 / 1,670 / 7,927 in Figure 9b). In the factorial study the worst-case reserve keeps "at most 15%" of the gain, so there is a real advantage there. On new real streams the advantage is small and unreported with an interval.
- Tuning is asymmetric: shield variants (floor, margins, v3) were selected on the simulation families, then evaluated on the real streams ("a second look"). The comparators were calibrated on separate seeds and frozen. Report the number of configurations and seeds each used.
- Fix:
  - Lead with the worst-case-reserve comparison in the summary table and abstract wording.
  - Give paired differences with cluster-level intervals (shield minus worst-case reserve per pair, per condition).
  - State which shield settings were chosen on which data.

**5. The 14-versus-12 stream handling is honest but the headline numbers use the favourable post hoc view (Abstract, Intro, Section 6.3, Conclusion).**
- Quoted: "On 12 cached real streams of recorded provenance, the paced shield keeps 82% of the unconstrained rule's gain at h = 50."
- The registered analysis covers 14 streams. On those the equivalent figure is 147.4/194.1 = 76% (Table 8 against the result files). The 12-stream view was promoted to "primary" after the screening problem was identified, in the same document that reports all 14. The text does say both views are reported and that the two removed streams "do not drive the result", which is true.
- "Recorded provenance" is not defined where it is used. It reads as if the two dropped streams lack provenance. The actual issue is that they were selected on outcomes favourable to switching.
- The result files show high per-stream heterogeneity. At h = 14 the full-sampling shield is significantly better than never switching on 4 of the evaluable streams and significantly worse on 4 more. The 14-stream pooled number is driven by a few streams. Several streams have 1-4 episodes (spam 1, weather 3, elec2 4, bank 8, appliances 6), and each stream is weighted equally in the pooled mean.
- Fix:
  - Quote the registered 14-stream figure in the abstract and conclusion (76% and 39%), with the 12-stream figure as a sensitivity result, or give both together.
  - Define "recorded provenance" in one clause ("excluding two streams retained by an outcome-based screen").
  - Put per-stream cluster intervals (they are in the released files) in the main text or one compact figure, and say how many streams are significantly better or worse than never switching.

**6. Statistical reporting for the real-stream and cross-study results needs intervals, a stated unit of analysis and consistent definitions (Tables 7-8, 34, Section 6.4).**
- Table 7 and Table 8 report point estimates of pooled differences with no intervals, although the main text elsewhere gives intervals for simulation ("−2.10 [−2.22, −1.98]").
- Spearman correlations use units (regime, arm, headroom) that share tapes; the paper states this ("units share tapes within a regime or stream") but gives 502 units as if independent.
- The exposure-ratio analyses use three different gain filters (5%, 10%) and different ratio definitions (L and 1 - L, with opposite signs). The Conclusion mixes "-0.77" and "0.55" in one sentence.
- Table 8 puts comparators at R = 24 beside shield rows at R = 24, 60 and 110, without an explicit warning that the harm and cost columns are not like-for-like.
- The correlation thresholds (x = .5 and 1) and prediction were "fixed before the analysis script ran, not before the runs" for the 502-unit study. This is disclosed, but the 502-unit result should not appear in the abstract as confirming a pre-registered prediction. The regime and factorial studies are the genuine pre-run tests.
- Fix:
  - Add cluster-bootstrap intervals (by stream or regime) to Tables 7 and 8 and to the headline retention percentages.
  - Fix one sign convention for the Spearman figures.
  - State the unit count per analysis as "n regimes / streams" rather than "502 units".
  - Add a one-line note to Table 8 on the unlike R values.

### Minor

**7. Abstract and Section 6.4 conflate three different "retention" numbers.** "The paced shield kept a median 91% of the unconstrained rule's gain where x < .5 and labels return" mixes the fixed-delay figure (91%, n = 67) with the eta >= .8 condition (97%, n = 93, all mechanisms). Other studies give 74% (regime study, x < .5), 88-96% (Table 34) and 17% (held-out). Fix: name the study and condition for each figure, and give the range across studies.

**8. Section 6.4, "Full sampling is the better arm under this mechanism. On the beneficial paths it is deployed 13% of the time against 29% for full sampling."** The first "it" is the paced arm; as written the sentence compares full sampling with itself. Fix: write "the paced arm".

**9. Wave-1 and pooled rank statistics on 4 or 6 pairs are not informative.** "Spearman -0.60 over 4 pairs, interval [-0.60, 1.00]" and "Spearman -0.77 (P4) over 6 pairs" have intervals of essentially [-1, 1] (the summary file marks P4 as not supported). Fix: drop these correlations from the main text, or mark them clearly as non-inferential.

**10. Figure and table clarity.**
- Figure 5 truncates the cost axis to 68.4-72.1, which visually magnifies differences of 1-3% of cost.
- Figure 1b uses a "share within budget" scale where nearly all shield bars saturate at 1.
- Table 9 has twelve numeric columns with repeated "ratio / > R" headers; a compact plot of the paired difference (shield minus worst-case reserve) would be easier to read.
- Figure 8b prints cell counts (n = 93, 23, 16, 98, 25, 17) that show how thin the x >= .5 cells are; say so in the caption.

**11. "Real streams" for simulated feedback.** The real-stream feedback conditions (delay d, adverse dropout 0.6, adverse delay of 400 events) are authored by the paper, and releases come at event t + d with no authentic release times. The paper says so in Section 6, but the abstract and conclusion use "real streams" and "outcome-dependent" language close together. Fix: say "cached real streams with simulated feedback" in the abstract, and reserve "real" for the natural-release replay.

**12. Reproducibility statement is not in the main text.** There is no code/data availability statement or link in the main manuscript. Protocol timestamps are repository commits ("not externally timestamped") and can be rewritten. Fix: add a short artifact statement, provide an anonymised repository containing the protocol files, their hashes and the full commit log, and note which results are computed by committed scripts (as the paper does for Figure 2 and the number macros).

**13. "Registered" is easy to over-read.** Although defined in Section 6, the words "registered confirmation", "registered simulation" and "registered analysis" appear dozens of times, including in the abstract. Consider "pre-specified (repository-committed)" in the abstract and first use in each section.

**14. Unreported tuning counts.** The inner rule is "tuned by a 32-configuration random search"; comparators got "the same search budget". The text does not say how many configurations or seeds were used to select the shield's own settings (floor, margin 8, rate menus). Fix: add one table row or sentence.

### Optional

**15.** Add a "binding fraction" column (how often the shield's check W_t came within a stated margin of R) to Table 9 and Table 5 (see issue 3).

**16.** Add leave-one-group-out utility numbers for the 6 gainful pairs to the main text (they exist in the summary file, with every value 1.0).

**17.** Report a sensitivity analysis to the gain threshold (5%, 10%) for the gainful-pair statistics, and a version that excludes the UNSW time-to-live fields.

**18.** Add one prospective test: a new stream-pair set with a pre-specified x range, evaluated in the same way as the factorial study, so that the exposure-ratio claim has at least one non-simulated confirmation.

## Checked and fine

- Wilson upper bounds quoted for zero-violation counts match the stated run counts: 0/150 gives 2.5%, 0/300 gives 1.3%, 0/1,000 gives 0.4%, 0/2,000 gives 0.19%, 0/100 gives 3.7%.
- Run counts are consistent: 4 pairs x 2 headrooms x 1,000 runs x 2 arms = 16,000; 4 pairs x 3 conditions x 2 headrooms x 1,000 x 3 arms = 72,000; 20 + 6 + 4 + 2 = 32 pairs; 10 + 3 + 2 + 1 = 16 streams.
- The 12-stream and 14-stream figures in Section 6.3 match the result tables: 456 against 475 Wald exceedances at R = 24; full sampling at h = 14 gaining 82 (46%) against 75.1 (39%); paced at h = 50 gaining 147 on both views, which is 82% of a 180-unit gain on 12 streams and 76% of a 194-unit gain on 14.
- Table 7 ratios (2.10/2.74 = 77%; 75.1/178.1 = 42%; 102.1/179.9 = 57%; 147.4/179.9 = 82%) are correct.
- The pooled new-stream summary file matches the paper: P1 is 6 of 6 from 4 groups; the selector kept a median 0.98 of Wald's gain on 4 pairs; MetroPT-3 retention is 44% and 69%; the -0.77 rank correlation is flagged as descriptive.
- The exceedance ranges of 64-99% (worst regime), 64-85% (adverse dropout) and 1-6% (pooled original regimes) are consistent between Figure 1, Table 5 and the introduction.
- Ablation post hoc status is disclosed, and the matched no-width control is correctly described as outside the registration.
- Separation of the four evidence sources is maintained: the development screen is not used as validation evidence, and the "better of two arms" figures are labelled exploratory.
- The proof-level claims I checked (Theorem 1 step structure, Proposition 2) are consistent with the experiments' use of them. I did not audit the theory in depth.

## Recommendation

Major revision. The guarantee and the ablations are solid and the disclosure is careful. Before acceptance the abstract, introduction and conclusion need to match the evidence: the exposure-ratio claim should be stated as an organising principle that the held-out test only partly supports; the utility claim on new data should be stated with its true effective sample size and selection history; and the safety experiments should show that the shield's check actually bound. Real-stream results need intervals, and the headline numbers should be tied to the registered 14-stream analysis. I expect these to be wording and reporting changes plus some re-analysis of existing runs, not new experiments, apart from the optional stress variants.

Confidence: 4/5 (high on experimental design and reporting; I did not audit the proofs in detail).
