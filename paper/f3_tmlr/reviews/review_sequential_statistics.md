# Review (sequential statistics): "A Pathwise Harm Budget for Reversible Model Promotion under Delayed, Missing and Scarce Feedback"

Reviewer focus: Theorem 1 and its proof, Lemmas 1-2, conditions O1-O4, Propositions 1-4, anytime-validity claims, and the statistics used in the experiments.
Material read: the manuscript text, `main.tex` (appendices B, C, D, F, H, L), `bounds.py`, `bounds_v2.py`, `shield.py`, `shield_v2.py`, `shield_selector.py`, and the test list. I recomputed several numbers independently. I did not run the test suite because `pytest` is not installed in the available interpreter.

## Summary

The paper bounds the cumulative harm of a model promotion (excess loss against never switching, plus fees) at every round. The shield books pending feedback at its worst case, holds the rollback fee from promotion, and adds an anytime width for unsampled rounds. Under fixed loss tapes and non-anticipating delays this gives P(sup_t H_t > R) <= delta, and delta = 0 under full sampling. The core argument (an IPW decomposition, a Bennett or exact-coin supermartingale, Ville's inequality, and a last-deployed-round argument for rollbacks) is correct as far as I can verify, and I found no flaw that invalidates Theorem 1. My main concerns are these. (i) The proof written in the paper covers the Lemma 1 check, but nearly every arm that was run uses the settlement check of Appendix C, whose domination property is only asserted. (ii) The lower-bound and "necessity" language in the abstract and Section 5 goes beyond what Propositions 1, 2 and 4 prove. (iii) The empirical "no violation" evidence cannot test the delta-level claim, and several statistical summaries (pooling across adaptively chosen waves, 8-group bootstrap, worst-regime selection, Spearman on 4-6 points) are used more strongly than they support. (iv) Claims about the exposure ratio x and the second axis eta are stronger than the paper's own held-out and registered results.

## Strengths

1. The target is clean and operational. The harm is measured against never switching, the bound is time-uniform, and it is uniform over fixed tapes and over delay rules that depend on outcomes.
2. The proof architecture is sound, and the paper is clear about what the probability is over: the query coins and independent randomisation.
3. The shield is built so that validity depends only on a verified upper bound on H_t + k at each deployed round. This makes the many practical refinements (caps, look-ahead, ride-out, pacing) safe by construction, provided each one is a valid bound.
4. Proposition 2 is a clean indistinguishability argument. Proposition 3 is correct, and its simulation check is honest: the bound is nearly tight at d = 1 and the paper says the exceedances are within noise.
5. The width lower bound (Proposition 4) is a genuinely nontrivial piece of work. I reproduced its tabulated numbers independently.
6. The empirical programme is unusually transparent. It has dated protocols, an explicit admission that "registered" is not external pre-registration, disclosure of post hoc ablations, and an exact enumeration and exact dynamic-programme test of the accounting and the width. Failed registered hypotheses (H5, eta, the held-out map) are reported.
7. The comparison against estimate-based pending rules and a worst-case reserve is the right control for the claim that the pending reserve cannot be replaced by an estimate.

## Issues

### Critical

None found. I tried to break Theorem 1 along the following lines and could not:
- the predictability of pi_t, V_t and D;
- the use of D_delta(V + v_t) before the coin is flipped;
- the rollback step;
- ride-out;
- settlement;
- the dependence of releases on past coins.

See "Checked and fine".

### Major

**M1. The written proof of Theorem 1 does not cover the arms that were actually run.** (Section 4 "Which check each arm runs"; Section 5, proof of Theorem 1; Appendix C "Settlement" and "Exact decision order".)
- The Section 4 text says: "The paced variant and v3 do not run [the Lemma 1 check] with pi < 1. They run the settlement check of Appendix C". It also says the Lemma 1 check with pi < 1 "appears only in the no-width ablation and its matched control".
- The Step 2 proof in Section 5 is an argument for the Lemma 1 check. For the settlement check, Appendix C asserts: "It satisfies H_t + k <= W_t on the event of Lemma 2, so Theorem 1 applies unchanged."
- That sentence is where most of the empirical safety claims rest, and it is not argued. The proof must show that the following objects together give a valid bound on the sum of chi_s:
  - the deterministic settled prefix {s <= t - w};
  - the stopped martingale and its Psi;
  - unsettled rounds booked at 1;
  - the pi = 1 rounds, which are exact;
  - the current round;
  - the two pathwise caps (S = min(A^s + P^s + U^s + D, #sampled exposed rounds), and D = min(D, sum of max{1, 1/pi_s - 1}));
  - the latched ride-out test, which uses S.
- Each of these is plausible, and I checked that `shield_v2.py` implements what the appendix describes. But "Each choice only replaces a valid upper bound on H_t + k by another valid one" is not a proof.
- Why it matters: the headline claim is that every shield arm is valid, and the written theorem proof covers only the arm that is barely used.
- Fix: add a short lemma, "Settlement bound", with a displayed decomposition.
  - For settled sampled rounds: sum chi_s <= A^s + P^s + M_{t-w} and M_{t-w} <= D_t on E.
  - For unsettled rounds: chi_s <= 1.
  - For the caps: justify chi_s q_s/pi_s <= 1/pi_s and xi_s <= max{1, 1/pi_s - 1}.
  - For ride-out: state it with S.
- Then state Theorem 1 over the "check family" W (any verified upper bound on H_t + k on E). This is what the proof actually uses. Consider moving Lemma 1 to the appendix.

**M2. "Lower bounds show that these reserves are needed" / "Each part of the accounting is necessary" is not what Propositions 1, 2 and 4 prove.** (Abstract; Section 5, paragraph "Each part of the accounting is necessary"; Contributions bullet 2.)
- The paragraph says: "Propositions 1, 2 and 4, with the experiments of Section 6, show that none of the shield's three reserves can be dropped or replaced by an estimate." Taking the three reserves in turn:
  - **Pending reserve.**
    - Proposition 1 is a statement about certifying future payback, not about harm control, so it is not evidence for this reserve.
    - Proposition 2 forces the pending reserve only on a first-promotion event of probability above delta, with a blind window of length m <= d and e > R - 2k disagreements in it.
    - In the experimental regime x < .5, rd < h/2, so e <= d < h and the proposition is vacuous. The necessity in the regime that was studied is therefore empirical (ablation C6), not theoretical. The paper partly concedes this ("Proposition 2 concerns first promotions"), but the abstract and Section 5 do not.
  - **Rollback reserve.** Proposition 2 gives the additive k in R >= 2k + e. This is fine, but only for the same event class.
  - **Sampling width.** Proposition 4 does not show the width is necessary for the harm guarantee. A worst-case reserve with no width is valid, and the paper uses one as a comparator. Proposition 4 shows only that a bound that exploits sampling must pay slack.
- The text "any valid bound on the unsampled rounds pays a width of the same order as the shield's" (Section 5) is not proved. Part (i) gives a constant slack of about 2 m_delta, with m_delta ~ ln(1/2delta)/ln(1/(1-pi)). Part (ii) gives a numerically evaluated L*, and Appendix C itself says that the sqrt(n) growth is "a numerical observation, not a proof".
- Why it matters: this is a stated contribution and it is overclaimed.
- Fix:
  - Rewrite the abstract and the Section 5 paragraph as "Proposition 2 shows that any controller meeting the budget must reserve 2k + e for an unseen window of e disagreements when e <= d, on the first-promotion event; the ablations show the reserves matter in the simulated regimes".
  - Remove Proposition 1 from the list of reasons for the pending reserve.
  - Say that the width is the price of using sampling, not a necessary reserve.
  - Either prove Omega(sqrt(n(1-pi)/pi)) for L*, for example by CLT or a two-point prior argument, or state the order claim as numerical only.

**M3. Scope and tightness of the width lower bound are narrower than the abstract suggests.** (Abstract: "within a small factor of the smallest expected slack of any valid bound"; Section 4; Appendix C, width table "tab:width".)
- The comparison class is a bound valid at one fixed horizon n with constant pi, not a time-uniform one. The shield's width is time-uniform, so part of the factor is the price of anytime validity (the paper says so in Appendix C, but not in the abstract).
- The grid is pi in {.5, .75} and n <= 400. The experiments use T up to 2000 and, for v3, lower floors on pi, where no ratio is reported. The "2.0-3.1 for delta <= .05" figure is the range over these cells only.
- The table also has delta = .10 rows with ratios 3.4-4.6. Section 6.6 runs delta = .10, but the headline range quietly stops at .05.
- The metric is minimax expected slack. The shield's slack is loss-independent by design, so this is the right notion for the worst-case claim, but it is not a statement about typical slack.
- I verified the table is internally correct. I recomputed L*(25,.5,.05) = 4.8, L*(100,.5,.05) = 10.6, L*(25,.75,.05) = 3.1 and L*(25,.5,.01) = 7.2 with an independent implementation, and D_25 = 14.8 for pi = .5 at delta = .05 from Lemma 2's formula (psi = ln cosh lambda). The problem is the framing, not the numbers.
- Fix: state "fixed-horizon, constant pi in {.5, .75}, n <= 400, delta <= .05" in the abstract. Report the delta = .10 range. Also report the ratio to the trivial worst-case reserve, whose sup-slack is 2N = 2(1-pi)n, so the reader can see the real saving from sampling. At n = 25 and pi = .5 that is 14.8 against 25, which is small, and it explains why paced sampling does not help at h = 14.

**M4. The empirical "no violation" evidence cannot test the delta-level guarantee, and the criteria are ill-posed for the paced arms.** (Abstract: "no budget violation in 32,400 runs per arm", "No shield arm exceeded its budget in four sequential validation studies"; Sections 6.1, 6.3, 6.5; S1 in Section 6.3.)
- For the full-sampling arm, zero violations is an implementation check of a deterministic bound. The exact enumeration does this better.
- For the paced arms the guarantee allows up to 5% violations on a worst-case tape. Observed rates are about 3e-5 (2 of 60,000 in C2) or exactly 0. Wilson bounds such as 1.3%, 2.5%, 3.7% and 0.4% are all below delta by construction, because the Wilson bound at 0/n is about 3.84/n. They can only exclude gross failure.
- The simulated tapes are random draws from regimes. They are not tapes chosen to make the unsampled martingale term large, which is the only place delta could be approached. The only informative checks of the delta-level claim are the exact DP at T = 120 (in Appendix L) and the "scaled-down width fails" mutation. They are not mentioned in Section 6 and not reported in the abstract.
- Criterion S1 ("no shield arm exceeds its own budget") is, for a valid paced arm, a criterion that holds only with probability depending on delta. The paper handles this ad hoc ("two runs on one stream, within their level").
- Fix:
  - Move the exact-DP and enumeration results into Section 5 or 6.
  - Add one adversarial-tape experiment, for example an all-harm tape at several (pi, R), reporting the attained violation probability against delta.
  - State that empirical zeros show conservatism, not tightness, and remove "no violation" from the abstract's list of main evidence for the paced arms.
  - Redefine S1 as "violation rate <= delta".
  - Report the width conservatism explicitly: the observed violation rate is about 1000 times below delta, yet Proposition 4 is read as near-tightness. Reconcile these by saying that tightness is minimax over tapes and typical tapes are far from the worst case.

**M5. Pooling, selection and small-n statistics are used more strongly than they support.** (Abstract, last sentence; Section 6.3 "By source group"; Section 6.5 waves 1-4; Table 5/6 "worst regime" rows.)
- (a) **"On every new stream-pair where switching pays (6 pairs from 4 source groups ...), the shield cost less than never switching."** This is in the abstract.
  - "Where switching pays" is defined by unconstrained Wald gaining at least 5% of J(never) on the same tape. This is a post-outcome filter.
  - Waves 3 and 4 were targeted at families chosen after waves 1-2 showed gainful pairs only in industrial data. UNSW-NB15 is described as having a time-to-live shortcut: "its large gain reflects the testbed as distributed".
  - The 6 pairs include two pairs from one stream, so there are at most 4 source groups and 3-4 streams of independent evidence.
  - No per-pair uncertainty on J_shield - J_never is given.
  - The paper does say pooled counts are descriptive, but the abstract states the claim without that qualifier.
  - Fix: say "on the 6 pairs found to be gainful, in sources chosen after earlier waves", give per-pair paired CIs over episodes, and move this out of the headline evidence.
- (b) **The group-level bootstrap** (10,000 resamples of 8 source groups, interval 0.864-0.987 for J/Jnever) is a percentile bootstrap on 8 clusters, which is well known to under-cover.
  - The data are also consistent with the fact that the shield beat never in 7 of 8 groups, whose sign-test two-sided p is about .07.
  - Fix: use a t-interval, BCa, or leave-one-group-out, and do not describe the 8-group result as confirming a cost benefit.
- (c) **Worst-regime Wilson intervals** (Tables 5, 6 and C3) report the maximum over 30 regimes with a per-regime interval and no selection correction. The qualitative conclusions survive (rates of 0.6-0.99 against .05), but the intervals are not valid as stated. Say "descriptive".
- (d) **Spearman correlations on 4 and 6 pairs** (Wave 1: "-0.60 over 4 pairs, interval [-0.60, 1.00]"; waves 3-4: "-0.77 over 6 pairs"). A 4-point Spearman has a minimum two-sided p of about .08, and an interval whose endpoint equals the point estimate is a degenerate bootstrap. These carry no information, so drop them or give exact permutation p-values.
- (e) **Mixed interval conventions.** Wilson "95%" is two-sided, so the upper limit is a 97.5% one-sided bound. The natural-delay controls use an "exact 95% upper bound of 0.0030", which is one-sided Clopper-Pearson 95%. The same 0/1000 count gives 0.38% (Wilson) and 0.30% (CP). State the convention once, and prefer exact one-sided intervals for 0/n.
- (f) **Unit of analysis.** The real-stream appendix calls runs-within-tape intervals "optimistic". For the guarantee, which is per fixed tape, the runs are iid given the tape, so pooled Wilson intervals are valid, even conservative, for the tape-average rate. They are optimistic only for generalisation to unseen streams. The paper should name which target each interval addresses.
- (g) **Resampling unit for C4/C5.** The ΔJ CIs are a seed-cluster bootstrap of the equal-weight mean over 30 designed regimes. This is Monte-Carlo variability of a fixed regime mix, not evidence about the cost over a population of deployments. The paper says "supported", which reads as more than descriptive.

**M6. The exposure-ratio and "two-axis map" claims are stronger than the paper's own held-out and registered results.** (Section 1: "The cost of the guarantee is predictable before deployment"; Contributions bullet 3: "identify the exposure ratio x as the leading predictor"; Section 6.4 title "The exposure ratio predicts the cost"; Section 6.4 factorial and held-out paragraphs; abstract.)
- **Held-out.**
  - Pooled MAE is 0.351 for x with eta and 0.435 for x alone, against 0.280 for the trivial 1/h baseline.
  - The paced shield keeps a median 0.17 of Wald's gain where x < .5, against 91% in the factorial study and 74% in the regime study.
  - The paper's own pre-written rule classed this as "partial".
  - The abstract softens this ("organising principle rather than a calibrated predictor") but still says that the two axes "track the cost".
  - The Introduction ("predictable before deployment") and the contributions ("leading predictor") contradict it.
- **The second axis.**
  - The registered eta hypothesis has Spearman 0.27 against a registered threshold of 0.3, so it did not hold.
  - The selector that adds eta is worse than the frozen x-only selector (0.883 against 0.876).
  - Yet Section 6.4 ends with "the practical guidance is the two-axis map", and the abstract and contributions present eta as the second axis.
- **Factorial CI.**
  - "Both registered hypotheses hold by wide margins" is stated for Spearman 0.55 with 95% interval 0.38-0.69 against a threshold of 0.4. The interval contains the threshold.
- Why it matters: this is a stated contribution, and the evidence is mixed in a way that the abstract's single number (91%) hides.
- Fix:
  - Remove "predictable before deployment" and "leading predictor".
  - Report the range of retention at x < .5 across studies (17%, 74%, 88-96%, 91%) wherever 91% is quoted.
  - Say the eta hypothesis failed its registered threshold.
  - Say the 1/h baseline beat x on held-out MAE.
  - Replace "wide margins" with the interval.

### Minor

**m1. O3 is worded inconsistently, and is stronger than the proof uses.** (Section 3, O3 and the "In plain terms" paragraph.)
- Formal O3 allows releases to depend on "the history before q_t", which includes earlier coins. The gloss says "It may not depend on whether we asked for that label", which is incompatible with that, because a label for round s is released only if q_s = 1.
- What the proof needs is non-anticipation: releases by the start of round t are F_{t-}-measurable apart from randomisation independent of (q_t, q_{t+1}, ...). By causality this is automatic once the coins are private and fresh.
- Suggest stating O3 as "the delay process is adapted to the filtration F_{t-} up to randomisation independent of future coins", and dropping the sentence quoted above. Also note that delays that depend on future coins would be a violation (for example, batch release when a later batch fills).

**m2. Proposition 1 is correct, but its framing misattributes the obstacle to delay.** (Section 1: "delayed feedback cannot certify that the switch will repay its cost unless the future is restricted"; Section 3, "Why not certify payback?"; Contributions.)
- The proof works for d = 1, where the two tapes differ only on rounds >= tau. The obstruction is that a payback over a future window is not identified from the past, not that labels are delayed. The same two tapes work with d = 1.
- Delay only enlarges the unobserved window.
- Suggest saying so. The proposition also is a no-free-lunch statement for any future-looking certificate, so the claim "Two environments can agree on every visible label ..." is true without any delay.

**m3. "Pathwise" is used for a (1-delta) statement.**
- Pathwise usually means for every sample path. Here it holds surely only for delta = 0. For delta > 0 the correct term is "uniform-in-time, high-probability, for every fixed tape".
- The title and Theorem 1 use "pathwise" and the abstract calls the cap "pathwise". Add one sentence defining the usage, or retitle.

**m4. Section 1's statement of Proposition 2 drops its qualifiers.** (Introduction: "a controller that meets the budget cannot hold a first promotion through more than R - 2k feedback-blind disagreements".)
- The proposition applies to a first-promotion event of probability above delta, with window m <= d, on 0/1 loss. For delta > 0 a valid controller can exceed that count with probability at most delta.
- Add the probability qualifier, and note that the claim does not apply when d < R - 2k.

**m5. Proposition 3's filtration should include pre-promotion information.**
- G_{i-1} is "generated by y_1,...,y_{i-1} and the controller's coins so far". The first promotion time depends on labels from the incumbent phase, which are not in G. With serial dependence, the condition E[y_i | G_{i-1}] >= mu can fail for the information that decided the promotion.
- Define G_0 as everything observed up to promotion. The proof is otherwise correct, and I confirmed the worked numbers: m = 9 gives (3/7)^10 = 2.1e-4 and exp(-7.2) = 7.5e-4.
- Also note that Proposition 3 is a stochastic-environment statement, while the main model has fixed tapes.

**m6. The Wald/Wilson upper bounds in "paced shield: largest per-regime Wilson upper 0.006" etc. mix several shield variants.** The arms differ in pi_min and window, and v3 was selected on the label-scarce family that is later used to test the exposure map. Say which arm is "paced" in each analysis (v2, v3, selector) and which data it was selected on.

**m7. Abstract's 91% and the contributions' 97% describe different subsets.**
- 91% is the fixed-delay cells at x < .5 (n = 67). 97% is "eta >= .8 and x < .5" (n = 93). Neither number is wrong, but "where x < .5 and labels return" in the abstract suggests the 97% subset.
- Cite the same subset in both places.

**m8. Proposition numbering and placement.** Proposition 4 is cited in the introduction and abstract as a main-text result, but appears only in Appendix C. Either move its statement into Section 5 or label it "Proposition C.1".

**m9. A wording issue in Lemma 1.** "a width that depends only on how the controller sampled and not on the losses" is true of D_delta(V), but the check actually used also depends on losses through the pathwise caps and through which rounds are deployed. Say "the width term".

**m10. The ride-out refinement needs T known and removes the rollback reserve.**
- The paper discusses this ("can be run without a known T at little cost"), but the main theorem is stated for known T and the guarantee does not extend past T.
- For open-ended rollouts, say explicitly that ride-out should be switched off. Table 32 supports this (at most 0.41 cost units).

### Optional

**o1. State the stronger adaptive-adversary version of Theorem 1.** The proof needs only that chi_s is F_{s-}-measurable and q_s is fresh. So losses and flags may depend adaptively on the past coins and actions, as long as O1's counterfactual reading holds. The "fixed sequence" statement is then a special case, and the gap between "design-based" and "adaptive" is smaller than the text implies.

**o2. A one-sentence statement of the regression and multi-class scope.** For continuous-output models the disagreement flag is almost always 1, so every round is exposed and the framework gives no benefit. Say this in Section 7.

**o3. Report the trivial reserve beside the shield's width** in the width table (see M3), so a reader can see where sampling pays and where it does not.

**o4. Replace Wilson with exact one-sided Clopper-Pearson for 0/n** throughout, and give a single table of all zero-violation counts with the same convention.

**o5. The label-free selector uses disagreement rates from earlier episodes.** This is sound and shown not to affect validity. Add the first-episode default and the frozen rho_prior rule to the main text, since it affects the deployability claim.

## Checked and fine

- Theorem 1, Step 1: the decomposition chi_s = chi_s q_s/pi_s + xi_s, with sum chi_s <= n_b + A + P + M_t, is correct, including negative chi on pending rounds (chi_s/pi_s <= 1/pi_s).
- Theorem 1, Step 2: using D_delta(V + v_t(pi_t)) before the coin is flipped is valid, because pi_t is predictable and D_delta is nondecreasing as a minimum of nondecreasing affine functions. Round t contributes at most g_t/pi_t plus its own xi_t.
- Theorem 1, Step 3: the last-deployed-round argument covers rollback, non-exposed deployed rounds (checked with g_t = 0), and the no-deployment case. The ride-out argument (harm so far plus one unit per remaining round) is correct. The code's fee counter N (which counts both promotions and rollbacks) matches the paper's N_t.
- Lemma 1: the Bennett mgf bound with xi_s <= b = max(1, 1/pi_min - 1) and variance proxy 1/pi_s - 1 is correct (the bound is monotone in b), as is the finite-grid weighted mixture with Ville's inequality. The code's intercepts ln(1/(delta w))/lambda and slopes phi/lambda match, and the grid ensures lambda b <= 2.
- Lemma 2: convexity in x gives endpoints +-1, psi >= 0 by Jensen, psi(lambda, 1) = 0, and the lambda_j targets are fixed in advance, so the m-way union is valid. I recomputed D_25 = 14.8 for pi = .5, delta = .05 from the formula and it matches the table.
- The pathwise caps used by the paced arm (xi_s <= max{1, 1/pi_s - 1}) are valid, and taking the minimum of two valid upper bounds is valid.
- The settled-prefix argument is correct in structure: the settled set at time t is the deterministic prefix of the sampled rounds, so its martingale is the stopped martingale at the deterministic time t - w, and validity does not depend on w. (The gap is the missing write-up; see M1.)
- Proposition 2: the E' construction is admissible, the actions through j + d - 1 coincide, the event A has the same probability under E and E', and the two-case argument (rollback gives 2k + e, no rollback gives k + n) is correct. The attainment on the all-harm tape (W_t = 2k + n for every d) is correct.
- Proposition 3: the Hoeffding-lemma step (theta = 2 mu) and the +-1 geometric supermartingale (beta^{floor(m)+1}) are right. The simulated cells near the bound at d = 1 are consistent with the exact hitting probability for that case.
- Table 3 and the running example: I recomputed W for the all-harm and all-benefit tapes at n = 1, 5, 6, 10, 14, 15 and all match.
- Proposition 4: part (i) is valid. Part (ii)'s reduction (prior over signs, conditioning on N, Jensen over the convex envelope, floor adjustment) is valid. The tabulated L* values were reproduced independently, as above.
- Arithmetic of the Wilson/CP numbers quoted in the text (0.38%, 1.26%, 2.5%, 3.7%, 0.19%, 0.0030) and of the gain percentages in Tables 7 and 8 (for example 75.1/178.1 = 42%, 147.4/179.9 = 82%, 12-stream shares 46%, 51%, 82%, 89%).
- The experiments' delay and dropout corruptions are drawn once per tape and independently of policy seeds, so they are consistent with O3 as used.
- The selector is label-free and uses earlier-episode disagreements only. Since arm choice is a function of the fixed tape, it does not affect validity.

## Recommendation

**Major revision.** There is no invalidating flaw in the main theorem as far as I can verify, so the central claim stands. The revision should make the proof cover the arms actually run (M1), bring the necessity and tightness language in line with what is proved (M2, M3), reframe the empirical safety evidence and the pooled and small-n statistics (M4, M5), and align the exposure-map claims with the held-out and registered results (M6). All of these are fixable in text plus one short lemma and one adversarial-tape experiment.

**Confidence:** high (about 4/5) on the correctness assessment of Theorem 1, Lemmas 1-2 and Propositions 2-4. I checked these step by step and, for Proposition 4 and the worked examples, numerically. Medium (about 3/5) on the empirical-statistics points, because I could not inspect the underlying result files or the aggregation scripts.
