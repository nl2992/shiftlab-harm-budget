# Final programme: close-out of the TMLR submission

Frozen baseline: tag `freeze-pre-programme` (= c6b46fa). Working branch: `develop/tmlr-8of10`.
Status ledger is the table below; the loop updates it after every iteration.

## Standing rules (every iteration)
1. Do exactly ONE ledger item (the first `todo` or `doing` whose dependencies are `done`). Small items may be batched.
2. Fix a proof before adding experiments. Registered numbers are never edited; new results get new wave labels and dated protocol files committed BEFORE the runs.
3. Scripts remain the only source of numerical macros. No hand-edited numbers in `main.tex`.
4. Frame results positively and as scope (see memory `positive-framing`). Never fill, draft or remove the LLM-disclosure footnote (memory `llm-disclosure-placeholder`); it stays a placeholder for the author.
5. No new dataset hunts, no new shield variants, no minimax claim without a theorem, no causal generalisation (programme section 13).
6. Run `pytest -q` before each commit; commit per item with a clear message and push to `origin/develop/tmlr-8of10`. Never merge to main or open a PR without the user.
7. Long jobs (>10 min) run in the background; record the command and output path in the ledger and resume next iteration.
8. If blocked on a user decision (author metadata, OpenReview, disclosure, funding, ethics, COI), record it under "Needs author" and move to the next item.
9. Decision-tree outcomes (strong / partial / weak) are written into the item's report and reflected in abstract wording only at item F1.

## Ledger
| ID | Item | Deliverable | Deps | Status |
|----|------|-------------|------|--------|
| A1 | Independent theorem audit (8 conditions, O1 distinction in statement and discussion) | `paper/f3_tmlr/THEOREM_INDEPENDENT_AUDIT.md` | none | done |
| D1 | Exact small-horizon reference implementation and enumeration test | `tests/paper3/riskbudget/{exact_ref,test_exact_small_horizon}.py`, `paper/f3_tmlr/EXACT_VERIFICATION_REPORT.md` | A1 | done |
| D2 | Property-based invariants, edge-case table, CI hook | `tests/paper3/riskbudget/test_invariants_properties.py`; table in EXACT_VERIFICATION_REPORT.md; CI runs `pytest -q` | D1 | done |
| C1 | Natural-delay controls: original / permuted / outcome-independent | script + results | A1 | done (results: `paper/f3_tmlr/NATURAL_DELAY_CONTROLS.md`; manuscript wording deferred to F1/F4) |
| C2 | Exact binomial upper bounds, peak-harm quantiles, pending %, cost vs never | table + macros | C1 | done (results: `paper/f3_tmlr/NATURAL_DELAY_CONTROLS.md`; manuscript wording deferred to F1/F4) |
| B1 | Held-out exposure-map validation (3 families, 243 cells, 12,150 runs/arm, grouped validation, baselines d/h, r, 1/h, x, x+eta) | protocol file, scripts, report | A1 | done (outcome class: partial; report `paper/f3_tmlr/HELDOUT_EXPOSURE_REPORT.md`; wording for F1 and E1 below) |
| F2 | Comparator presentation: pooled 1-6% range beside worst regime; stop-loss-only-told-R wording | main.tex | none | todo |
| F3 | "Registered" clarification paragraph | main.tex | none | todo |
| F4 | Four evidence sources kept distinct; 14/12 stream disclosure prominent | main.tex | none | todo |
| F5 | Cross-paper data overlap table (SHA-256, roles, reuse) | `CROSS_PAPER_OVERLAP.md` + appendix | none | todo |
| F6 | Literature refresh to submission date, novelty-boundary table | `LITERATURE_REVIEW_<date>.md` | none | todo |
| A3 | Finite-lambda grid optimisation (target >=10% worst-case width) | script + report; adopt only if target met | A1 | todo |
| A2 | Time-boxed anytime lower-bound investigation (2 focused days max) | `ANYTIME_LB_NOTES.md` | A1 | todo |
| E1 | Label-price x budget sensitivity (appendix) | script + appendix | B1 | todo |
| F1 | Abstract: lower-bound scope, exposure wording per B1 outcome, gainful-pair denominator (6 pairs, 4 groups, 2 families) | main.tex | A1,B1,C2 | todo |
| G | Independent review x3 (sequential stats, online learning, empirical ML), no kill-argument shown; issues classified | `reviews/` + fixes | A1,D2,C2,B1,F* | todo |
| H1 | Figure checks (count reconcile, CIs, n, >=6.2pt where practical) | PRESENTATION_AUDIT update | G | todo |
| H2 | Table checks (denominators, Wilson, bootstrap, macros) | audit note | G | todo |
| H3 | Reproducibility manifest (sha, pdf hashes, protocol hashes, seeds, tests, timestamp) | `REPRO_MANIFEST.json` | H1,H2 | todo |
| I | Clean-checkout build, anonymity scan, supplement <100 MB, main-body page count | final report | H3 | todo |

## Needs author (not done by the loop)
- LLM disclosure footnote, OpenReview profiles, COI, publication histories, action-editor suggestions, funding, competing interests, ethics, authorship quotas, concurrent-submission check, final submit decision.

## Iteration log
(append one line per iteration: date, item, outcome, commit)

- 2026-12-14: A1 audit written; no logical gap; two statement clarifications (O3 operative condition, Theorem O1 sentence); lemma numeric check script added. Build clean (63 pages, no undefined refs); 212 tests pass.
- 2026-12-14: D1 built: independent reference accounting, exact coin-path enumeration (6,300 configs, 0 discrepancies, max exact violation probability 4.2e-05), exact width DP at T=120. 218 tests pass.
- 2026-12-14: D2: 8 invariant tests (164 incl. seeds); five deliberate defects in the shield are each caught; CI already runs pytest -q so no workflow change was needed. 382 tests pass.
- 2026-12-14: C1/C2: ND2 protocol frozen and committed before any run; runner run_natural_delay_controls.py (smoke: natural reproduces ND1); full 240-task run started; analysis script written.
- 2026-12-14: C1/C2 done. natural re-run reproduces ND1 exactly (4/4 pairs). Full sampling 0 of 24,000 and paced 0 of 24,000 runs above R across natural/perm/iid (largest exact 95% upper bound 0.0030 per cell); shield J/J(never) changes by at most 0.015 between conditions; comparators exceed in some cells (stoploss_h14 20/19/36, cusumrb_cal_h14 113/135/150 of 4,000). Outcome-dependence is visible at tape level (NYC: 0.83 of wrong-challenger labels arrive after the episode vs 0.65 permuted) but does not change the shield's cost. 385 tests pass.
- 2026-12-14: B1: protocol heldout_exposure_HV1.json (sha256 dce2f5da...) frozen and committed before any held-out tape exists; seed block ext_heldout_exposure 5316000000-5316999999 registered.
- 2026-12-14: B1: generator heldout_families.py (+5 property tests), runner run_heldout_exposure.py (smoke ok) and analyze_heldout_exposure.py written; outcome-class rule fixed in code before the run finished; full run (243 cells x 50 seeds) started.
- 2026-12-14: B1 done. Held-out Spearman(x, L) 0.53/0.42/0.63 (paced; pooled 0.53, CI 0.38-0.64; full 0.64); low-x retention above high-x in every family; x+eta beats x alone in every family; x alone does not beat the best single-variable baseline (1/h) on MAE, so outcome class = partial: present the map as an empirical organising principle with eta complementary, not a calibrated predictor (use at F1). Headroom boundary: h=6 retains ~none whatever x; h=50 low-x median retention 0.78. Safety: 0 runs over R for full, paced and reserve shields in all three families (12,150 runs per arm); unconstrained Wald exceeded in 4 runs.
