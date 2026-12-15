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
| F2 | Comparator presentation: pooled 1-6% range beside worst regime; stop-loss-only-told-R wording | main.tex | none | done (main.tex: pooled 24-regime range and scope sentence after the worst-regime comparison; reserve comparison pointer) |
| F3 | "Registered" clarification paragraph | main.tex | none | done (main.tex Experiments opening: registered = repository record, hashes, seeds frozen, later waves, pooled descriptive) |
| F4 | Four evidence sources kept distinct; 14/12 stream disclosure prominent | main.tex | none | done (main.tex: 14/12 disclosure at the stream description; Scope paragraph now lists four evidence sources) |
| F5 | Cross-paper data overlap table (SHA-256, roles, reuse) | `CROSS_PAPER_OVERLAP.md` + appendix | none | done (`paper/f3_tmlr/CROSS_PAPER_OVERLAP.md`; finding: all 20 label-cost datasets are byte-identical to harm-budget caches: 5 in the registered 14 (rialto, spam, openml_ldpa, metro, bike_hour) and 15 in the 100-stream screen; author confirmation of figure/text overlap added to Needs author) |
| F6 | Literature refresh to submission date, novelty-boundary table | `LITERATURE_REVIEW_<date>.md` | none | done (`paper/f3_tmlr/LITERATURE_REVIEW_2026-12-14.md`: six new works with boundaries, novelty table; no new work found that bounds pathwise harm of a reversible promotion; CMAS to be cited at F7; search repeated at I) |
| A3 | Finite-lambda grid optimisation (target >=10% worst-case width) | script + report; adopt only if target met | A1 | done (`paper/f3_tmlr/LAMBDA_GRID_STUDY.md`: 324 scenarios, best alternative worst-case -1.9%; target not met, production grid kept, no registered number changes) |
| A2 | Time-boxed anytime lower-bound investigation (2 focused days max) | `ANYTIME_LB_NOTES.md` | A1 | done (`paper/f3_tmlr/ANYTIME_LB_NOTES.md`: known LIL scale, numeric check width within ~3-18% of time-uniform scale inside grid range, no theorem claimed; one optional sentence deferred to F7) |
| E1 | Label-price x budget sensitivity (appendix) | script + appendix | B1 | done (protocol LP1 frozen 9edfbfb before run; `paper/f3_tmlr/LABEL_PRICE_SENSITIVITY.md`; 0 of 24,300 shield runs over R at any price/B; paced cheaper than full at h=50 at every price, crossover near c_q .30-.63 at h=14; appendix text deferred to F7) |
| F7 | Manuscript integration of results from B1, C1/C2, D1/D2: macros and appendix tables generated by scripts; one paragraph each | main.tex, make_ext_tables.py, tables | B1,C2,D2 | done (`make_programme_tables.py` -> `tables/programme_numbers.tex`; main text: held-out validation and natural-delay controls paragraphs, CMAS related-work sentence; new appendix `app:programme` incl. exact enumeration and label price; paper builds 66 pages, no undefined references) |
| F1 | Abstract: lower-bound scope, exposure wording per B1 outcome, gainful-pair denominator (6 pairs, 4 groups, 2 families) | main.tex | A1,B1,C2 | done (abstract: scoped lower-bound wording, B1 'partial' exposure wording, gainful denominator via macros; builds 66 pages, no undefined refs) |
| G | Independent review x3 (sequential stats, online learning, empirical ML), no kill-argument shown; issues classified | `reviews/` + fixes | A1,D2,C2,B1,F* | done (3 reviews in `paper/f3_tmlr/reviews/`, 0 Critical; response and fix list in `REVIEW_RESPONSE.md`; remaining items routed to H1/H2) |
| H1 | Figure checks (count reconcile, CIs, n, >=6.2pt where practical) | PRESENTATION_AUDIT update | G | done (`FIGURE_CHECKS.md`: native widths and min font by scan; 8 figures read below 6.2 pt by the scan, left for author decision at I; no data change) |
| H2 | Table checks (denominators, Wilson, bootstrap, macros) | audit note | G | done (`TABLE_CHECKS.md`: ConfAll* denominators reconcile to the pooled summary, CP vs Wilson convention stated in text and table; macros all defined) |
| H3 | Reproducibility manifest (sha, pdf hashes, protocol hashes, seeds, tests, timestamp) | `REPRO_MANIFEST.json` | H1,H2 | done (`paper/f3_tmlr/REPRO_MANIFEST.json`: commit, PDF and tex sha256, 20 protocol hashes, seed blocks, macro/result/report hashes, 171 loss-cache hashes, 391 tests passed; regenerate at I after the final build) |
| I | Clean-checkout build, anonymity scan, supplement <100 MB, main-body page count | final report | H3 | done (`FINAL_PROGRAMME_REPORT.md`: clean-clone build identical, supplement 19 MB scan clean, PDF anonymity clean, main body 33 pages flagged for authors) |

## Needs author (not done by the loop)
- LLM disclosure footnote, OpenReview profiles, COI, publication histories, action-editor suggestions, funding, competing interests, ethics, authorship quotas, concurrent-submission check, confirmation that no figure, table or passage is common to the label-cost manuscript (the two papers share 20 cached loss streams), final submit decision.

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
- 2026-12-14: F2, F3, F4 text edits applied to main.tex (build pending); new ledger item F7 added for integrating B1, C1/C2 and D1/D2 results via script-generated macros.
- 2026-12-14: F5 done: cross-paper overlap script and record. All 20 label-cost datasets share byte-identical caches with this repository (5 registered-14 streams, 15 screen-100 streams); overlap is at the input-data level only (no script here reads label-cost outputs); text/figure overlap is an author check.
- 2026-12-14: F6 done: literature refresh with novelty-boundary table; closest new neighbour is CMAS (2610.31436, empirical calibration). Abstract-level reading only.
- 2026-12-14: A3 done: finite-lambda grid study; no candidate reaches the 10% worst-case target, production grid retained.
- 2026-12-14: A2 done: anytime lower-bound notes, no new theorem; numeric table of width vs time-uniform scale (tables not yet script-generated; F7 to move into a script before any manuscript use).
- 2026-12-14: E1 done: label price x budget sensitivity (54 cells x 50 seeds x 3 B x 5 arms, exact re-pricing verified). Wiring into the appendix goes through F7.
- 2026-12-14: F7 done: results of B1, C1/C2, D1/D2, E1 integrated through script-generated macros (172+ macros generated; programme_numbers.tex). Renamed three macros that collided with ext_numbers.tex.
- 2026-12-14: F1 done: abstract updated; text-only change, tests unchanged since 391-pass run at 31750ea.
- 2026-12-14: G done: three independent reviews (0 Critical; 6/9/6 Major). Fixed: settlement-bound lemma, rescoped necessity and width claims, 'predictable' -> 'empirically organised', zero-count paragraph, abstract qualifiers. Deferred to H: interval conventions, 12/14 headline, table sign conventions.
- 2026-12-14: H1, H2 done: figure and table check scripts and reports; interval convention sentence added to main.tex.
- 2026-12-14: H3 done: reproducibility manifest generator and manifest (391 passed at ee61eb4).
- 2026-12-14: I done: clean-checkout build identical to committed PDF; supplement 19 MB with clean identity scan; main body 33 pages flagged. All non-author items done; loop stopped.
