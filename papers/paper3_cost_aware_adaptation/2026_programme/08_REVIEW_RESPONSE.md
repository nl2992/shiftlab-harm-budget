# External review of the TMLR extension (received 2026-12-13): response plan and log

Review of branch develop/tmlr-adaptive-shield at fe4b4d7. Its assessment: a credible submission candidate with independent validation as the main weakness (6/10). Recommendations: no new algorithm work (HALP stopped); fix statistics and data audit; strengthen confirmation with a clearly separate second wave; manuscript wording.

## Rules for this round
- The completed confirmation (P1-P4, 20 pairs, ext_confirmation offset 0-49) stays as it is: no rerun or edit of its frozen outputs. Analysis corrections are post hoc and labelled as such. Every changed number is listed with its before and after values.
- A second validation wave is a new, separately labelled study. Before any of its data is downloaded, write its protocol (streams, pairs, delays, seeds from a new, unused offset, the same frozen method and thresholds) and log its sha256.
- **Downloads need the user's approval of the candidate list (file, source, size).** Prepare the list, then ask; meanwhile do everything else.
- Sell the paper honestly: the lead claim is the pathwise guarantee, confirmed on new data with zero violations where unconstrained rules fail; utility is the regime result (simulation) plus real-data evidence stated at its true strength.
- Commit each finished item; push to the PR branch (nl2992/shiftlab-harm-budget#1). Never merge, never push to main.
- Writing: use the paper-polish, pre-submission-reviewer and paper-writer skills when wording or structure is in doubt.

## Checklist
### Priority 1: analysis corrections
- [x] 1a P1/P2: drop bootstrap intervals as inference (they discard resamples where the statistic is undefined, so they condition on the positive groups). Report P1 as 4/4 descriptive successes and P2 as 2 observations from one source group; say there are too few independent clusters for an interval. Keep P4's interval. Same fix anywhere else `boot()` drops undefined resamples (check analyze_regime.py, analyze_fair.py).
- [x] 1b Violation-rate diagnostic: Wilson upper bound (U95 <= 0.05) instead of lower bound in analyze_confirmation.py and analyze_regime.py; regenerate summaries and macros; state as empirical diagnostic, not a substitute for the theorem.
- [x] 1c Label-free selector input explicit: build_confirmation.py saves `disagree = pred0 != pred1`; shield_selector / episode_features take the disagreement array; analysis uses it; test that it equals (l0 != l1) for binary 0/1 loss and that non-binary losses are rejected or documented. Caches change format only by an added array: confirm l0/l1 byte-identical.
- [x] 1d Regression tests for 1a-1c.
### Priority 2: second validation wave (HOLD for downloads)
- [x] 2a Candidate list: >= 2 more unique streams (to reach >= 12), favouring sources where a challenger plausibly helps (natural drift, retraining on more data) outside industrial data; >= 3 source groups with useful gains overall. Overlap check with check_candidate_overlap.py. Ask the user to approve downloads.
- [ ] 2b (HOLD: user approval of configs/tmlr_extension/wave2_candidates.md) Wave-2 protocol and amendment written and hashed before download; new seed offset.
- [ ] 2c Build, run, analyse; report as wave 2, separately from wave 1, plus a pooled descriptive view.
### Priority 3: dataset audit
- [ ] 3a Pair B preprocessing: currently featuriser fit on first 30% for both models. Document as unsupervised preprocessing on unlabelled covariates; add a sensitivity run with separate pipelines (incumbent's fit on first 15%) on wave-1 pairs, reported as sensitivity, frozen result unchanged.
- [x] 3b NYC TLC: label tip/fare > 0.2 with fare_amount and trip_distance as predictors. Define the prediction time (trip end, before tip is recorded); fare and distance are known at drop-off for metered trips, tip is not. State this; if any feature is not available at that time, run a sensitivity without it.
- [x] 3c Actual vs declared delay: document per stream (all wave-1 delays are declared fixed under the clean condition; adverse conditions change them) in a table in the appendix.
- [x] 3d All dataset-level exclusions reported (CIC-IDS2017, UNSW-NB15 not obtained; CTU-13 s1 unbuildable; ctu13_s10__A J_never = 0).
### Priority 4: manuscript
- [ ] 4a Remove inferential language around P1/P2 (abstract, §6.5, conclusion, claims ledger, FINAL_AUDIT).
- [x] 4b State that the planned minimum of 12 new streams was not reached in wave 1 (10).
- [ ] 4c Keep H5 and HALP negative results in the record (paper: H5 already; HALP: one sentence in appendix if absent).
- [ ] 4d Qualify the abstract's development-screen results (selected on the same data).
- [ ] 4e Selling pass: abstract, introduction and conclusion lead with the guarantee and the confirmation's safety result; regime result as mechanism-level operating guidance; utility claims at their real strength. Run pre-submission-reviewer at the end.
### Also
- [x] CI on the PR: check the GitHub Actions result once it completes; fix failures.

## Log
- 2026-12-13 (round 1). 1a: analyze_confirmation.py boot() now returns {ci, n_valid, B}; P1/P2 have ci = null with a note, the conditional bootstrap kept for the record (P1 n_valid 4651/5000 -> [1, 1]; P2 3357/5000 -> [0.978, 0.978]); P4 keeps its interval [-0.60, 1.00] (n_valid 3253/5000, also conditional on >= 3 gainful pairs; noted). analyze_regime.py and analyze_fair.py have no bootstrap that drops undefined resamples for reported intervals (regime H-tests use bin medians; checked). Verdict values unchanged: P1 1.00, P2 0.978, P3 supported, P4 -0.60 not supported.
  1b: wilson_hi added; registered P3 criterion (lower bound) kept and labelled; post hoc upper-bound check added: confirmation max over pairs and cells 1.26% (0 of 300), regime paced max 3.70% (0 of 100); both <= 5%. Paper: new sentences in §6.5 (confirmation) and the regime paragraph, macros ConfWilsonHi, ConfMinRuns, RegWilsonHi, RegRunsPerScenario. The original paper's registered C2 already used the upper bound.
  4b: §6.5 now says 10 streams, fewer than the protocol's minimum of 12; FINAL_AUDIT likewise. P1/P2 text now says the results are descriptive with no interval (part of 4a; abstract and conclusion still to do).
  Tests: tests/test_review_corrections.py (3 tests). No existing paper number changed (ext_numbers.tex: 6 macros added, none changed).
- 2026-12-13 (round 2). 1c: build_confirmation.py saves `disagree = (yhat0 != yhat1)` (int8, episode x T) with each pair; CONF_OUT env var lets it rebuild elsewhere. Rebuilt all 23 entries into a scratch folder: the 20 content_sha256 values of (l0, l1, starts) equal the committed stats.json; l0/l1/starts arrays identical; disagree == (l0 != l1) on every row of every pair. The committed caches got the disagree array added (l0/l1/starts unchanged; stats.json unchanged, sha 03f58e64 still valid). shield_selector.py: new features_from_disagreement(disagree, ...) is the label-free entry point; episode_features(l0, l1, ...) now documents the 0/1-loss identity and raises ValueError for non-binary losses (used only by the screen100 development caches, which store no predictions). analyze_confirmation.py reads z["disagree"]; confirmation_summary.json byte-identical before/after (no number changed).
  1d: tests/test_review_corrections.py now 7 tests (identity on random binary data, rejection of non-binary loss, no look-ahead, caches store the disagreement). All pass.
- 2026-12-13 (round 3). CI: GitHub Actions `tests` passed on every pushed commit (rounds 1 and 2 and the PR head).
  3b: TLC audit. Prediction time defined as drop-off, before payment; all features (metered fare, distance, passengers, rate code, PU/DO zones, pickup hour/weekday) are known then; the tip (label numerator) is entered at payment. No feature unavailable at prediction time, so no sensitivity run needed. Stated in new Appendix "Confirmation streams" (app:confstreams).
  3c: Delays. Sources carry no label-availability times; d is declared per source (A1) and feedback simulated: clean = exactly d, shield told d; dropout_adverse = labels of challenger-wrong/incumbent-right rows lost w.p. 0.6; delay_adverse = those labels +400; shield not told d in either adverse condition. Stated in the appendix with "not authentic label latency".
  3d: Exclusions. New generated Table tab:confstreams (export_ext_summary.py -> tables/tab_ext_confstreams.tex) lists all 10 built streams (rows after thinning, thinning factor, episodes, d, label, prediction time/features) and the 3 excluded entries with reasons; appendix text adds ctu13_s10__A (J_never = 0, excluded from ratio means). Paper 56 pages, no undefined references, no overfull boxes.
  3a (in progress): build_confirmation.py gains CONF_SEPARATE_PREP_B=1 (pair B incumbent's preprocessing fitted on its own first 15%); default path reproduces the registered build. Sensitivity data in data/confirmation_losses_sens_prepB/ (pair B incumbent error changes <= 0.009; disagreement 0.034 -> 0.060 on amazon_magazines, 0.017 -> 0.029 gift cards, 0.039 -> 0.056 all beauty, others within 0.007). Run (pair B only, 513 tasks, same seeds; ledger stage sensitivity_pairB_separate_prep) started; results next round.
- 2026-12-13 (round 5). 2a: configs/tmlr_extension/wave2_candidates.md: hotel booking demand (hospitality, 16.9 MB), Chicago crimes 2023 (public safety, 263,908 rows), NYC 311 March 2024 (civic services, 266,667 rows), optional Austin animal outcomes (173,775 rows). Overlap check: no hits; Online News Popularity dropped (used in another of the authors' projects). Sizes from content-length or row-count queries only; nothing downloaded. Asked the user for approval; 2b-2c on hold until then.
  3a: sensitivity run still in progress (400/513 at 923 s).
