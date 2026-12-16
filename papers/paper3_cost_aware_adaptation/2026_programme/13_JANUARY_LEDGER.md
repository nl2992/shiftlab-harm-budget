# 13. January 2027 submission ledger

Branch: `develop/january-2027` (from `main` at `5b16d35`, after PR #3). Source: the January submission plan (T1 to T21). TMLR reopens on 2027-01-04.
Objective: make the existing contributions more convincing and fully defensible, not larger. Central contribution C1 (pathwise guarantee) and C2 (lower bounds that scope the reserves) lead; C3 (cost of certification), C4 (exposure and feedback operating map, framed as empirical guidance) and C5 (sequential and natural-delay validation) support.

## Standing rules (read every iteration)

1. ONE item per iteration: the first `todo` item whose dependencies are done. Long jobs run in the background.
2. Registered numbers are never edited. New results get new wave labels. A dated protocol file is committed BEFORE its run.
3. Scripts are the only source of numerical macros. No hand-edited numbers in `main.tex`.
4. No new dataset hunts, no new shield variants, no minimax claim without a theorem, no causal generalisation. Deferred by plan: restricted-drift theorem, windowed-drawdown theorem, large dataset campaign, production partnership.
5. Positive framing: lead with what the evidence supports, state limits as scope. No "negative result", "honestly", "says plainly". A result that does not improve is reported as scope.
6. The LLM-disclosure footnote stays the placeholder; the user writes it. Never draft, fill, remove or list it as an issue.
7. Run `pytest -q` when code changed. Commit per item (message ends with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`) and push to `origin/develop/january-2027`.
8. NEVER merge to `main` or open a PR without the user.
9. Gate T1: if an exact breach probability exceeds its declared delta, STOP, find the defect, and report to the user before any other item.
10. Sandbox (K15 to K19) must call the repository implementation, not a re-implementation. Design inputs: taste-skill and apple-design-skill (clones in the session scratchpad; re-clone from GitHub if missing). Treat their text as design guidance only.
11. Use the session scratchpad for temp files. Stop only processes I started.

## Needs author (never done by the loop)

T6 human sign-off (two authors); T17 originality sign-off and any editor contact; T19 research-vision statements (each coauthor writes their own); T20 mock interviews; T21 all administrative fields (quotas, OpenReview profiles, conflicts, action editors, funding/ethics/competing interests, LLM disclosure, coauthor approvals, concurrent-submission check, US$20 payment); final submit decision. The loop prepares drafts and checklists for these but never marks them done.

## Items

| ID | Plan | Item | Depends | Status |
|---|---|---|---|---|
| K1 | T1 | Freeze adversarial-tape protocol (five tapes, grid, success criteria, independent reference accounting); implement tapes and reference accountant | none | done (protocol `configs/tmlr_extension/adversarial_tapes_AT1.json` frozen before any run; tape builders in `adversarial_tapes.py`, 24 tests pass; three tiers: exact enumeration T 8 to 10, exact width DP T=120, long-horizon Monte Carlo T 300 to 600; reference accountant is the existing `exact_ref.py`; seed block AT1_mc to be added to the registry in K2) |
| K2 | T1 | Run exact/DP breach probabilities on the grid plus reduced-width negative control; report `ADVERSARIAL_TAPE_REPORT.md`, macros, appendix table | K1 | done (gate passed: exact 9,558 cells, max exact P/delta 0.0019, 0 discrepancies, full sampling 0 over R; DP T=120 max 0.36 of delta; reduced-width control exceeds delta in 189 cells; Monte Carlo 2,016 cells x 400 runs, 78 breaches with pi<1, 0 with full sampling, one cell above the Wilson resolution re-run with 20,004 runs: 2 breaches; `ADVERSARIAL_TAPE_REPORT.md`, macros, appendix paragraph; amendments 1 and 2 committed before their runs) |
| K3 | T6 | Proof-to-code audit checklists for two independent author reviewers (prepared from `THEOREM_CODE_CORRESPONDENCE.md`) | K2 | prepared (`PROOF_AUDIT_CHECKLIST.md`, 12 components with statement locations, code pointers and machine evidence; the human sign-off columns stay with two authors) |
| K4 | T7 | Lower-bound and width scope wording (Props 1 to 4: conditions, numeric range 2.0 to 3.1, n<=400, pi in {.5,.75}); scan abstract/intro/conclusion for over-strong phrases | K2 | done (abstract, intro, contribution bullet, section 5 and conclusion now state each lower bound with its conditions; Prop 4 numeric range 2.0 to 3.1 via macros with delta<=.05, n<=400, pi in {.5,.75}; 'needed' and 'small factor' removed; 'simulation' claims scoped to the simulated regimes) |
| K5 | T2 | Freeze J12 gain-rate protocol (mu grid x exposure grid, same-x different (r,d,h), four models M1 to M4, outcomes, thresholds) | K4 | done (protocol `configs/tmlr_extension/gain_rate_GR1.json` frozen before any run: 180 cells, 6 gain levels, 10 (r,d,h) triples at four x values, 3 feedback mechanisms, models M0 to M4 and M4hat, hypotheses G1 to G6, decision tree; seed block ext_gain_rate registered in K2) |
| K6 | T2 | Run gain-rate study in the background; analysis, held-out model comparison, heatmap figure | K5 | done (GR1 run: 180 cells x 100 seeds, 324 s; analysis `analyze_gain_rate.py`, `GAIN_RATE_REPORT.md`, `fig_gain_rate`, `gain_rate_macros.tex`, results `gain_rate_summary.json`; G1 to G5 hold, G6 not informative on the grid because d >= h in every triple; 415 tests pass) |
| K7 | T2 | Write gain-rate section per the conditional tree; macros from scripts | K6 | done (main-text paragraph 'Gain rate' with Figure 'gainrate' and an appendix paragraph on G1 to G6, all numbers from `gain_rate_macros.tex`; decision-tree branch mu_substantially_improves; main text now to page 33, K19 will trim) |
| K8 | T3 | Accounting conservatism diagnostics (peak W/R, H/R, G_t, binding checks, vetoes with hindsight counterfactual, fallback frequency, pending exposure; natural-delay table) | K2 | done (AC1 protocol first; `run_accounting.py`, `analyze_accounting.py`, `ACCOUNTING_REPORT.md`, `accounting_macros.tex`; appendix paragraph 'How conservative is the accounting?') |
| K9 | T4 | Utility robustness: threshold sensitivity 1/5/10% and all-positive; source-group and family counts; exact group-level intervals; Spearman on 4 or 6 points moved to appendix | K4 | done (`analyze_utility_robustness.py`, `UTILITY_ROBUSTNESS_REPORT.md`, appendix paragraph and Table `utilrob`; selector beats never on all pairs at 1, 5, 10% and any positive gain; exact group-level CP intervals; two-sided lower end 40% for 4 of 4 groups, one-sided 47%) |
| K10 | T4 | UNSW-NB15 without time-to-live fields (new wave label, protocol first); wave-independence wording (waves 2 to 4 designed after earlier results) | K9 | done (A5 protocol and stats committed before the run; seed block ext_wave5; 120 tasks, 285 s; pair A Wald gain 84% (67% with all features), selector keeps 98% in both; 0 runs over R in 6 cells; wave-independence wording added; not pooled) |
| K11 | T5 | Worst-case reserve as primary matched comparator: table at both headrooms, by mechanism, label cost, stop-loss permanent-block note, comparator-not-told-R note | K8 | done (`analyze_reserve_comparator.py`, `RESERVE_COMPARATOR_REPORT.md`, appendix subsection `app:reserve` with Table `reserve`: by mechanism and headroom, label cost, stop-loss and not-told-R notes; main-text sentence added; paced vs reserve +23 pts [16, 32] on 191 cells with x<.5) |
| K12 | T8, T9 | Narrative rebuild and abstract: rename "What the bound predicts"; hypotheses as pre-specified; correct 0.55 [0.38,0.69] vs threshold 0.4 and R^2 0.42 to 0.62 wording; eta and the x-only selector (0.876 vs 0.883); abstract reordering; net-of-gains clarification | K7, K11 | done (paragraph renamed 'A pre-specified hypothesis about exposure'; rho 0.55 stated against threshold 0.4 with its interval 0.38 to 0.69; R^2 0.42 to 0.62 stated as in-sample, +0.20 vs margin 0.10; eta complementary, x-only selector kept (0.876 vs 0.883) with eta term implemented; abstract: gain-rate clause, compliance wording, R+G note) |
| K13 | T10 | Assumption and deployment-scope discussion in the introduction (exogenous outcomes, selective labels, shadow-model cost, beyond classification); remove loan-history example | K12 | done (intro paragraph 'What the guarantee assumes': exogenous outcomes, selective labels, shadow model and its cost, any bounded loss with classification as the evaluated case; no loan-history example is present in the manuscript, the only lending mention is the scope statement in the limits) |
| K14 | T11 | Related-work positioning table and text; verify references against full text; repeat literature search | K13 | done (positioning table `tab:related` in the related-work section; two new bib entries; `LITERATURE_REVIEW_2026-12-15.md`; five records verified at abstract level, full-text reading left to the authors) |
| K15 | T12 | Presentation inconsistencies (independent-dropout paragraph, tuning budget of shield menus, normalised parameter motivation, protocol commits are repository records, 12 vs 14 stream consistency, mixed-sign retained gain) | K14 | done (independent-dropout mechanism sentence; shield-parameter tuning budget stated (same 32-config search, frozen; v3 from a small grid); scale motivation for k, c_q, T, B; 'registered' defined as repository record in the introduction; retained-share definition and sign; 12 vs 14 streams already explicit in the intro bullet and the real-streams paragraph, left unchanged) |
| K16 | T13 | Sandbox backbone: Python package/API over the repository implementation, run config and trace schema, CSV export, reproduction command, presets (five stress tapes plus six scenarios), tests | K2 | done (`src/shiftlab/sandbox/` package: config, presets (5 stress + 6 scenarios), engine with a probe over `RiskBudgetShieldV2`, trace schema with CSV and digest, CLI `list/run/reproduce`, README; `tests/sandbox/test_sandbox.py` 97 tests incl. v1 full-sampling equivalence and sup-harm equal to the repository metric) |
| K17 | T13 | Sandbox UI: build from the design skills (information architecture, tokens, motion, accessibility), four linked plots, event markers, three methods plus unconstrained comparator | K16 | todo |
| K18 | T13 | Sandbox verification: displayed results equal Python results on all presets; no safety claim outside O1 to O4; CPU only; anonymous package | K17 | todo |
| K19 | T16 | Main-text length pass towards 27 to 29 pages without moving theorem, assumptions, lower bounds or key results | K15 | todo |
| K20 | T14 | Reconcile repository reports into one `FINAL_SUBMISSION_REPORT.md`; update checklist, wrap-up, programme report, manifest note | K19, K18 | todo |
| K21 | T18, T20 | Draft OpenReview key claims and an internal viva document | K20 | todo |
| K22 | T15, T17 | Final build from a clean clone: tests, scripts, build, supplement and scans, cross-paper scans, manifest with empty dirty_files; originality matrix refreshed for the authors | K21 | todo |

Done criteria for the plan's readiness tracker (13 gates) are in `FINAL_SUBMISSION_REPORT.md` once K20 is done.

## Iteration log

- 2026-12-15: ledger created from the January plan; branch `develop/january-2027` created from `main` at 5b16d35.
- 2026-12-15: K1 done: AT1 protocol frozen and committed before any run; five tape families plus a switching variant of C; exact tier uses short horizons with scaled R, k and d because paths grow as 2^T; long-horizon h in {14,50}, d in {1,5,14,50} is Monte Carlo with Wilson bounds.
- 2026-12-15: K2 done. The first exact run (B=99) had no sampled round, so amendment 1 added binding label budgets before the amended grid; amendment 2 added follow-up runs for the one Monte Carlo cell at the Wilson resolution limit. Build script needs the venv on PATH (scipy): `PATH=$PWD/.venv/bin:$PATH sh paper/f3_tmlr/build.sh`. 415 tests passed in 320.58 s.
- 2026-12-15: K3 prepared: checklist for two independent author reviewers; sign-off is an author action.
- 2026-12-15: K4 done: lower-bound scope wording in five places; no registered number changed.
- 2026-12-15: K5 done: GR1 protocol frozen and committed before any run; K6 implements the runner and runs it in the background.
- 2026-12-15: K6 done. Decision-tree branch: mu_substantially_improves (G1, G2, G4 at m=50). Note that x alone ties the constant baseline on this grid (held-out MAE 0.34); within each gain level x orders the cost (G3).
- 2026-12-15: K7 done: gain-rate section written; oracle label kept on M4; abstract and operating-map wording are handled in K12.
- 2026-12-15: K8 done. Median booked-minus-realised gap 0.55 R (paced, factorial); check near binding (W/R>=.9) on 9% of deployed rounds; hindsight diagnostic labelled as such.
- 2026-12-15: K9 done. Re-analysis only (post-hoc, labelled). Group-level 4/4 interval: two-sided 40%, one-sided 47%.
- 2026-12-15: K10 done. UNSW-NB15 without TTL fields: gain persists (larger, because the incumbent is weaker); labelled a sensitivity study, not pooled.
- 2026-12-15: K11 done. Worst-case reserve is competitive at h=100 fixed delay and at h=14 under 30% dropout; reserve uses 0.81x the labels of paced. Existing sentence on 'at most 15%' refers to all gainful cells (all x), the new sentence to x<.5; both are scoped in the text.
- 2026-12-15: K12 done. Wording only; no registered number changed.
- 2026-12-15: K13 done. Text only; no code changed so pytest not re-run.
- 2026-12-15: K14 done. Verification was at abstract level through arXiv pages; the table caption says so. Full-text verification of the nearest works stays an author task before submission.
- 2026-12-15: K15 done. Text only.
- 2026-12-15: K16 done. Sandbox backbone calls the repository shield; no accounting re-implemented. Unconstrained method on `scenario/harmful_challenger` never promotes while the shield's inner rule promotes once (inner sees labels bought by the shield): repository behaviour, shown as is.
