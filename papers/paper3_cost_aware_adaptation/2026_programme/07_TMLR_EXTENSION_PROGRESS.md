# TMLR extension: progress log

Plan: `07_TMLR_EXTENSION_ROADMAP.md`. Branch `develop/tmlr-adaptive-shield`. Python: `.venv/bin/python` (3.12.2).
Each loop iteration: read this file, do the next unchecked item, append results under the stage, tick it, then stop.

## Holds (need the user; never do these unattended)
- Downloading any dataset (Stage 4): list file, source, size; wait for approval.
- git commit / push: not authorised yet. Work stays uncommitted on the branch.
- Opening sealed seed block `ext_confirmation` before frozen_method.json + confirmation_protocol.json are hashed here.

## Stage 0 — baseline
- [x] Branch `develop/tmlr-adaptive-shield` from `ef30adc548c93d382213d0b7f218c844328981fd` (main), with the uncommitted working tree carried over (pending-estimate work, paper edits, Colab files).
- [x] Manuscript checksums (working tree, 2026-12-12): main.tex sha256 25ec0d78…6637; main.pdf (pre-rebuild) 0aed740d…2e63.
- [x] Env: numpy 2.5.5, scipy 1.18.1, pandas 3.1.2, sklearn 1.10.0.
- [x] Tests: 158 passed (141 s).
- [x] Tables: `build.sh` regenerates all 38 table files + table_real48.tex byte-identical to the working copies; PDF builds (49 pp, no errors). Screen macros: 57/100 supported (oracle of two arms), full 0 / paced 2 violations of 24,465 runs each.
- [x] Seed registry `configs/tmlr_extension/seed_registry.json` (new blocks 5304–5309; old 5300–5303 consumed).
- [x] Figures: all 10 data-driven figure scripts run; every figure the manuscript includes regenerates pixel-identical. Two non-manuscript images differ (fig_calib_frontier.png, not in main.tex: 1.3% of pixels; assets_raw/motif_3.png, input to fig_pipeline via compose_composites.py: 1.4%). Both restored to the frozen files; fig_pipeline.pdf itself unchanged. Open question for Stage 7: recompose fig_pipeline from current motifs or keep.
- [x] Spot re-run: 6 screen100 streams (forex, air_multisite, electricity, tetouan, openml_events, seoul_bike) x 3 conditions x all episodes x 10 arms x 5 seeds = 52,800 values; max abs diff vs saved outputs = 0 (43 s, 9 workers).
- [x] Inventory (riskbudget, 1,849 lines): shield.py (v1, Bennett mixture), shield_v2.py (settlement accounting + pacing + ride-out; `deterministic=True` = deterministic worst-case reserve comparator, already implemented), bounds.py / bounds_v2.py (CoinMixture: per-round predictable pi allowed), comparators.py (CUSUM, stop-loss), comparators_cal.py (budget-calibrated stop-loss margin, CUSUM budget), comparators_pending.py (05H, uncommitted), harness / harness_v2 / harness_v3 (synthetic, scarce family of 47 regimes), real_streams.py (14 streams, 3 conditions, arms from f3_confirmation_arms_v1.json, 18 arms), metrics.py. Synthetic: regimes_f3_v1 (6), regimes_f3_scarce_v1 (47), regimes_v1. Screen arms: full = f3_pi1_h*, paced = f3v2d_h* (v2 paced: pi_min 0.5, label_reserve 0.25, default v_targets; the paper's "paced variant"). The frozen v3 (pi_min 0.25, wider grid) is a separate arm, run only in simulation (scarce family, orig30). [Corrected 2026-12-12 during Stage 2; an earlier version of this line wrongly called f3v2d the frozen v3. Stage 1 numbers used f3v2d and are unaffected.]
- [x] Overlap: Label Cost uses 20 of our development streams (its registry names source shift-paper3-f3); Failure Atlas uses the 9 atlas_v2 streams; RB-DP / Harm Monitoring carry no shared stream caches (Harm Monitoring: own electricity-demand paths). Manifest field `also_used_by`: 20 label_cost, 9 failure_atlas. Stage 4 streams must be disjoint from all 119 caches and these projects.
- [x] Manifest `configs/tmlr_extension/dataset_manifest.json` via `scripts/paper3/riskbudget/build_tmlr_manifest.py`: 119 caches (14 original + 5 twins + 100 screen) with sha256, group, source_group, delay, shape, role = development; regime/frozen-config sha256; reference-implementation sha256 (riskbudget/*.py, simulation, contracts, baselines). New methods go in new modules only.
- [x] Stage 0 report (below).

### Stage 0 report (2026-12-12)
Completed: branch, checksums, env, tests, table/figure/PDF rebuild, determinism spot check, inventory, overlap, manifest, seed registry.
Files: configs/tmlr_extension/{seed_registry,dataset_manifest}.json; scripts/paper3/riskbudget/build_tmlr_manifest.py; this log; 07_TMLR_EXTENSION_ROADMAP.md; empty outputs/paper3/riskbudget/tmlr_extension/{development,confirmation,robustness,summaries}.
Tests: 158 passed. Quantitative: tables byte-identical; manuscript figures pixel-identical; screen slice exact (0 diff over 52,800 values).
Failures / gaps: (1) stats.json disagreement is computed over the whole replay: not usable by a prospective selector. Disagreement is label-free, so Stage 1 estimates rho from earlier episodes of the same stream (episode 0: no history -> default arm, reported separately). (2) Screen outputs store only J/J_never/sup_harm/frac_deployed: label counts and forced-rollback causes need a re-run for Stage 2 metrics. (3) n_forced_rollbacks does not record whether labels were exhausted. (4) Two non-manuscript images not reproducible pixel-for-pixel.
Decision: baseline reproduced; proceed to Stage 1.
Next: Stage 1 feature table + selectors on screen100 (h = 14 and 50, clean condition primary).

## Stage 1 — prospective selection
- [x] Feature table per (stream, episode): rho_hat from previous episodes' l0 != l1 (label-free), declared delay d, h = R - 2k, B; x_hat = rho_hat d / h; b_hat = B / max(rho_hat T, 1). Episode 0 flagged (no history).
- [x] Oracle diagnostic from saved screen: per stream/episode J of full (f3_pi1_h*) and paced (f3v2d_h*); eligible = oracle gain > 5% of J_never (state rule before computing).
- [x] Selectors S0, S1, S2 (tau in {0.25,0.5,0.75,1.0}, both directions), S3 grid (12-24 configs incl. blind/full hybrid if an existing arm provides it); evaluate eta, Delta, vs best fixed arm, on screen100 (dev) with 14 original streams as held-out dev check.
- [x] Selector choice rule written before looking at the 14-stream check; S4 tree only if S2/S3 miss targets.
- [x] Code: src/shiftlab/paper3/riskbudget/shield_selector.py + tests/test_selector_no_leakage.py; script run_selector_dev.py; ledger rows.
- [x] Stage 1 report + decision.

### Stage 1 selection rule (written 2026-12-12 before any selector result was computed)
- Data: saved screen100 outputs (dev seeds 5301061000-04, no new runs; the arm run on an episode does not depend on the selector, so J of the chosen arm is what deployment would yield). Modes: full = f3_pi1_h{h}, paced = f3v2d_h{h}.
- J_sel(stream) = mean over episodes and seeds of J[mode chosen for episode e]. Oracle (paper's) = min of the two arms' stream means; also reported: per-episode oracle.
- Eligible stream: oracle gain G_oracle = J_never - J_oracle > 0.05 J_never. eta = G_sel / G_oracle (eligible only); Delta = (J_sel - J_oracle) / J_never (all streams).
- Candidates: candidate_selectors() (S0, S1, 8 S2, 18 S3) x episode-0 default in {full, paced}.
- Choice: highest median eta over eligible streams, screen100, clean, h = 50. Ties within 1 pp -> simpler (fixed > S2 > S3), then smaller median Delta. Choice is final before the check below.
- Held-out dev check (not used for choice): the 14 original streams at h in {6, 14, 24, 50, 100}, all 3 conditions; screen100 at h = 14 and adverse conditions.

### Stage 1 selection rule, revision 1 (written after seeing the first result; see report)
- Why: the registered rule chose on h = 50 only and picked S1_paced (fixed). Its check showed the better fixed arm flips with h (full at h <= 14, paced at h >= 24), so a rule chosen at a single h cannot test selectors whose input is h. Seen before writing this: S0/S1/S2_x0.5_lowpaced|d0paced at screen h = 14 (all conditions) and S0/S1 on original14 (all h, conditions). Not seen: any other selector at h = 14, any S2/S3 on original14.
- Rule: highest mean over h in {14, 50} of median eta (screen100, clean). Ties within 1 pp -> simpler -> smaller mean Delta. The original (S1_paced) choice is kept on record and reported alongside.
- Check unchanged: original14 at h in {6, 14, 24, 50, 100}, 3 conditions, and screen adverse conditions.

### Stage 1 revision 2 (written after the revision-1 check; final dev revision)
- Why: revision 1 chose S2_x0.5_lowpaced|d0full. On original14 its gap to fixed paced at h >= 24 comes mostly from `spam` (one episode, so no history, so default arm full: 472 vs 213). A fixed default arm ignores h and d, which the rule otherwise uses.
- Change: no-history episodes use rho_prior = median stream disagreement over the 100 screen streams (development data) in the same exposure rule. Nothing else changes. No further dev revisions in Stage 1; the next test of the rule is Stage 4 confirmation.

### Stage 1 report (2026-12-12)
Completed: label-free per-episode features (rho_hat from earlier episodes, d, h, B); 28 candidate selectors x 2 episode-0 defaults on saved screen100 outputs (3 conditions x h in {14, 50}); held-out dev check on the 14 original streams (h in {6, 14, 24, 50, 100}, 3 conditions); two logged revisions.
Files: src/shiftlab/paper3/riskbudget/shield_selector.py; tests/test_selector_no_leakage.py (5 tests: features ignore the current and later episodes, use only disagreement, prior used only without history); scripts/paper3/riskbudget/run_selector_dev.py; outputs/paper3/riskbudget/tmlr_extension/development/selector/{choice,grid,grid_per_stream_primary,check}.json; ledger rows stage = selector_dev (4 runs: registered rule, rev 1, rev 2, rerun after lint; same numbers).
Tests: 5 new pass; ruff clean on new files. No new simulation seeds used (saved outputs only).
Results:
- The oracle problem is small. At h = 50 clean, fixed paced alone beats never on 56/100 streams vs 57 for the two-arm oracle (the paper's ScreenPacedAlone macro already says 56); median oracle gap 0.
- The better fixed arm depends on headroom: full at h <= 14 (screen h = 14: paced keeps median eta 0.43 vs full 1.00), paced at h >= 24 (original14 h = 50: full mean J/J_never 0.818 vs paced 0.754). No single fixed arm is safe to recommend across h.
- Registered rule (h = 50 only) chose S1_paced: fails at small h. Revision 1 (pool h = 14, 50) chose S2_x0.5_lowpaced (x_hat <= 0.5 -> paced, else full; first episode full): mean J up to 2.5 pp of J_never worse than paced on original14 at h >= 24, almost all from `spam` (one episode, no history).
- Revision 2 (frozen): S2_x0.5_lowpaced|prior, rho_prior = 0.1182 (median screen disagreement). Over all 21 cells (screen100: 3 conditions x 2 h; original14: 3 conditions x 5 h): gap to the better fixed arm in mean J/J_never between -0.31 and +0.38 pp; median eta >= 0.876 (worst: original14 delay_adverse h = 6), median Delta <= 0.23%. Targets: median eta >= 70% met, and >= 85% met in every cell (min 0.876); Delta <= 3% met (<= 1% met); within 1% of best fixed met; one interpretable rule. It does not beat the best fixed arm by 2%: its value is that the best fixed arm is not known in advance.
- Safety: unchanged by construction (each episode runs one complete shield; no within-episode switching). Violations are those of the arms: screen full 0, paced 2 of 24,465.
Limitations: median eta saturates at 1 when both arms are near-identical, so mean J/J_never is reported alongside; the selection data (screen) and the check (original14) are both development data, and two revisions were made after seeing results, so this is development evidence only. Episode-level selection uses earlier episodes of the same stream, which exist in replay but may not in a first deployment (the prior covers that case).
Decision: freeze S2_x0.5_lowpaced|prior as the Stage 1 deployable selector (to be confirmed in Stage 4). No S4 tree (targets met; a tree would overfit 100 streams).
Next: Stage 2 (HALP) on synthetic regimes, then real streams; the selector's per-h behaviour is a Stage 5 regime-map input.

## Stage 2 — HALP
- [x] Instrumentation: subclass/wrapper recording labels used, forced rollbacks with labels exhausted vs not, vetoed promotions, slack S_t / h_ref at decision times (new module adaptive_pacing.py; reference modules untouched).
- [x] HALP-v1/v2/v3 as subclasses of RiskBudgetShieldV2 overriding only the paced target rate; same CoinMixture, lookahead check, hard budget, fallback (pi = 1, then keep incumbent / roll back).
- [x] Validity tests: deterministic edge cases + exhaustive T <= 8 exact violation probability vs the paced baseline (tests/test_adaptive_pacing.py, tests/test_exhaustive_short_horizon.py).
- [x] Scenario grid (24-36 scenarios) from existing generators (harness_v3 scarce family + regimes_f3_v1) — write config configs/tmlr_extension/development_grid.json before running.
- [x] Round 1: 30 seeds (ext_dev_screen), v1 grid (8-16), v2 (3), against paced (frozen v3c) and full.
- [x] Round 2: v3 on best v1/v2; 100-200 seeds (ext_dev_validate) on promising configs; real screen check at h in {14, 50}.
- [x] Stage 2 report + decision.

### Stage 2 round 1 outcome and round 2 plan (written before round 2)
Round 1 (32 scenarios x 30 seeds x 84 arms, seeds 5305001000-29, 533 s): no HALP arm meets any advance criterion; all within ~0.3 pp J/J_never of their base except label-saving settings, which pay ~0.9 pp per ~11% fewer labels (v3 base, h = 50). No violations in any arm (max rate 0). Criterion (c) could not be evaluated: reference arms carry no exhaustion counter.
Round 2 per the pre-specified fallback: HALP-v3 (pending-aware, cong_thr in {0.25, 0.5, 0.75}) on the best-J v1 setting (m_high 2, m_low 0.75, tau_s 0.3, tau_hi 0.75; best at h = 14 and tied best at h = 50, both bases), plus instrumented identity arms (factor 1 = base, reproduces v2 exactly) for criterion (c). 100 seeds from ext_dev_validate (5306002000-099). Same advance rule; if nothing advances, retain existing pacing.

### Stage 2 report (2026-12-12)
Completed: HALP implemented (v1 slack-adjusted factor, v2 protected-reserve fraction, v3 pending-exposure cap) as a subclass that changes only the proposed paced rate; instrumentation (forced rollbacks with labels exhausted, rate up/down counts); validity tests; two development rounds; real-stream check.
Files: src/shiftlab/paper3/riskbudget/adaptive_pacing.py; tests/test_adaptive_pacing.py (11), tests/test_exhaustive_short_horizon.py (3); configs/tmlr_extension/development_grid.json; scripts/paper3/riskbudget/{run_adaptive_pacing,analyze_halp,run_halp_real}.py; outputs/.../development/{halp_r1,halp_r2,halp_real_r2}/ (+ _summary.json, arm files, log); ledger rows halp_round1, halp_round2, halp_real_r2.
Tests: full suite 177 passed (158 existing + 19 new). Factor 1 reproduces v2 actions and queries exactly (40 tape x R cases). Adversarial cells (2,000 seeds, delta = 0.1, three aggressive settings): violation rates within delta + 3 se, no deterministic-path violation. Exact enumeration of all coin outcomes, T = 6 (2,187 tapes) and T = 7 (6,561 tapes): max exact P(violation) 0.000 (T = 6) / 0.011 (T = 7, delta = 0.5) for v2; 0.000 for both HALP variants.
Results:
- Round 1 (32 scenarios x 30 seeds, 84 arms): no HALP arm met any advance criterion. Settings within ~0.3 pp J/J_never of their base; label-saving settings cost ~0.9 pp per ~11% labels (v3 base, h = 50). Protected reserve 0.10-0.30 vs frozen 0.25: within 0.33 pp, labels 0.95-1.15x.
- Round 2 (100 seeds, ext_dev_validate; pending-aware v3 + instrumented identity bases): nothing advances. Best setting (m_high 2, m_low 0.75, tau_s 0.3, tau_hi 0.75) vs its identity base, scenario bootstrap: paced h = 50 -0.19 pp [-0.39, -0.04]; paced h = 14 +0.03 [-0.21, +0.33]; v3 h = 14 +0.32 [+0.01, +0.70]; v3 h = 50 -0.19 [-0.49, +0.13]; labels 0.99x. Congestion cap changes nothing material.
- Real check (screen100 clean, 100 streams, 5 seeds, best setting on paced base vs identity): h = 14 +0.12 pp [+0.01, +0.23] (median +0.01); h = 50 -0.06 pp [-0.13, 0.00] (median -0.01); labels 0.99x; 0 violations either arm; beats never 16 vs 16 (h = 14), 56 vs 55 (h = 50).
- Mechanism: label exhaustion is rare (forced rollbacks with labels exhausted: 0.00-0.18 per synthetic run, 0.003-0.024 per real episode) while vetoed promotions are frequent at small headroom (43-45 per run at h = 14 vs 3.6-8 at h = 50). What binds is the worst-case booking of unresolved exposure and the fees, not the label allocation, so moving labels in time has little to act on. This is consistent with Stage 1: the full/paced choice matters through headroom, not through label supply.
- Safety: no budget violation in any arm, round or real check.
Limitations: synthetic grid = scarce family + budget and dropout variants (32 scenarios), not the full roadmap product; T fixed at 2000 (the T = 500 cell of the roadmap grid was not run); HALP thresholds are a small grid. Two rounds as the roadmap's cap.
Decision: retain the existing paced shield (and the Stage 1 selector over full/paced). HALP is reported as a negative result with its mechanism (labels are not the binding constraint in these regimes). No Stage 6 option A corollary is needed for a method that is not adopted; the validity argument for predictable rate changes is recorded in adaptive_pacing.py and the tests.
Next: Stage 3 fair comparators.

## Stage 3 — fair comparators
- [x] Inventory which comparators already ran where (screen100: never, wald_cut, cusum, gate_wald, cusum_rb_h8, stoploss_h14, f3_pi1, f3v2d; 14 streams: + cusum_rb_h4, stoploss at all h, blind8; calib_eval: StopLossMargin / CusumRollbackBudget in sim + 14 streams). Read the paper's comparator tables.
- [x] Deterministic worst-case reserve: shield_v2 deterministic=True. Check whether it equals the full shield (pi = 1) or differs (paced query rate, unqueried exposure booked at 1); report equivalence or run it.
- [x] Shielded alternative inner rule: wrap cusum / gate_wald with the full and paced shields (identical R, B, delays).
- [x] (reopened 2026-12-12, then done: the h = 14 setting was transferred from k = 3, R = 20 to k = 5, R = 24 and the stop-loss margin is absolute, so it is not equal headroom; no h = 50 setting existed. Recalibrating with calibrate_comparators_ext.py at T = 2000, k = 5, h in {14, 50}.) Calibrated comparators on screen100 at h = 14 and 50 (same calibration protocol as calib_eval; no re-tuning on screen outcomes beyond what the protocol allows).
- [x] (done on screen100 and the 32-scenario development grid, NOT the paper's label-scarce family; the scarce family is run under Stage 5 E2) Run on screen100 (3 conditions) and the scarce family; group results as formally safe / calibrated / unconstrained; frontier of mean J/J_never vs exceedance rate.
- [x] Optional (<= 4 h): Du et al. 2021 / Prudent-Banker adaptation — decide after reading what information they need.
- [x] Stage 3 report + decision.

### Stage 3 interim (synthetic grid done; screen100 run in progress)
Inventory: the paper already reports calibrated stop-loss / CUSUM (sim, 14 streams at h = 6, 14, 24), the naive stop-loss, cusum_rb, two pending-estimate rules (Table pending), label-blind and no-ride-out ablations. Not yet reported: the deterministic-reserve paced shield (only in proto scripts), a shield around another inner rule, any calibrated comparator on screen100.
Deterministic reserve (shield_v2 deterministic=True, paced query rate, every unqueried exposure booked at 1 forever): not identical to the full shield (fewer labels; unqueried rounds never credited), so it is run as its own arm.
Suite: scripts/paper3/riskbudget/run_fair_comparators.py (23 arms; same tape, R = 10 + h, B = 200, delay window, seeds), analysis analyze_fair.py. Calibrated settings transferred at equal headroom from f3_calibrated_comparators_v1.json; only h = 14 has one (R20: stop-loss c = 15 qualified; CUSUM theta = 0.5 is the fallback, standard not reached).
Synthetic (32 scenarios x 50 seeds, 5305008000-49, 153 s), mean J/J_never | runs over R:
- h = 14: safe — full_wald 0.986, full_cusum 0.991, full_gate 0.993, paced_wald 0.998, paced_cusum 1.001, paced_gate 1.001, detpaced 1.009; all 0.00% over. Calibrated — stoploss_cal 1.018, 0% over, beats never in 0/32; cusumrb_cal 1.019, 11.8% over (worst scenario 0.96). Told R — stoploss 0.870, 15.6% over (worst 1.00). Unconstrained at R = 24: wald_cut 0.818 3.9% (worst 0.28), cusum 0.840 5.2%, gate_wald 0.855 3.2%, cusum_rb_h8 15.8% (worst 1.00).
- h = 50: safe — paced_wald 0.870, paced_cusum 0.883, full_wald 0.883, paced_gate 0.897, full_cusum 0.903, full_gate 0.912, detpaced 0.934; all 0.00% over; median retention of wald's gain 0.88 (paced_wald). Told — stoploss 0.869, 6.8% over (worst 0.76). Unconstrained at R = 60: wald_cut 0.38% (worst 0.04), cusum_rb_h8 6.6% (worst 0.76).

### Stage 3 addendum: recalibration (2026-12-12)
calibrate_comparators_ext.py (32 scenarios x 100 seeds 5306003000-099, T = 2000, k = 5, standard: violation rate <= 0.05 in every scenario):
- Stop-loss margin: chosen c = 15 (h = 14) and c = 51 (h = 50), i.e. R - k - c = 4 < k, which blocks every first promotion. One unit less (c = 14 / 50) violates in 68% / 52% of runs in the r40_d100 reversal scenario. A stop-loss on realised harm cannot see harm from exposure whose labels are still pending.
- CUSUM rollback + budget stop: no threshold in {0.5..12} meets the standard at either h (worst scenario 0.96-0.99 at h = 14, 0.72-0.98 at h = 50); fallback 0.5.
- The h = 14 arms equal the first run exactly (same settings; reproduced bit for bit). New h = 50 arms, synthetic: stoploss_cal 1.018 J/J_never, 0% over, beats never 0/32; cusumrb_cal 1.046, 11.3% over (worst 0.92). Screen100 rerun (fair_real_cal/, 483 s; h = 14 identical to the first run): h = 50 stoploss_cal 1.012-1.013 J/J_never, 0% over, beats never 0/100 in all conditions (same as h = 14: blocks promotion); cusumrb_cal 1.050 | 1.074 | 1.001 (clean | dropout_adverse | delay_adverse), 5.2% | 49.2% | 4.2% of runs over R (worst stream 0.22 | 1.00 | 0.41). The paced shield at h = 50: 0.963 | 0.955 | 0.963, 0 over. Stage 3 conclusions unchanged; the h = 50 comparison now exists.

### Stage 3 report (2026-12-12)
Completed: 23-arm matched suite on the synthetic grid (above) and screen100 (100 streams, 3 conditions, 5 seeds 5305007000-04, 4,893 tasks, 2,049 s); Stage 1 selector scored as a deployable arm from the same runs.
Files: scripts/paper3/riskbudget/{run_fair_comparators,analyze_fair}.py; outputs/.../development/fair_{sim,real}/ (+ _arms.json, _summary.json, fair_real.log); ledger rows fair_comparators_{sim,real}.
Screen100, mean J/J_never over 100 streams (clean | dropout_adverse | delay_adverse); runs over R:
- h = 14. Safe: full_wald 0.999 | 0.996 | 0.999 (0 over); selector 1.001 | 0.999 | 1.001 (0); full_gate 1.002 | 0.999 | 1.009; paced_wald 1.009 | 1.007 | 1.009; detpaced 1.009 | 1.008 | 1.009; full_cusum 1.015 | 1.003 | 1.015; paced_cusum 1.021 | 1.013 | 1.021 (all 0 over). Calibrated: stoploss_cal 1.012-1.013, 0 over, beats never on 0/100 in every condition; cusumrb_cal 1.021 | 1.026 | 1.001 with 12.3% | 47.6% | 30.2% of runs over R (worst stream 0.37 | 0.89 | 0.84). Told R: stoploss 0.954 | 0.939 | 0.962 with 10.4% | 26.2% | 18.7% over (worst 0.28 | 0.89 | 0.84). Unconstrained at R = 24: wald_cut 0.941 | 0.933 | 0.950 with 22.3% | 26.8% | 25.0% over (worst 0.67 | 0.85 | 0.87); gate_wald 14.5-39.6%; cusum 27.6-33.4%; cusum_rb_h8 19.5-27.1%.
- h = 50. Safe: paced_wald 0.963 | 0.955 | 0.963; selector 0.964 | 0.956 | 0.964; full_wald 0.969 | 0.959 | 0.971; detpaced 0.977 | 0.970 | 0.977; gate / cusum inner 0.958-0.997; all 0 over except paced_gate delay_adverse 0.01% (1 run, sup/R 1.02, within delta = 0.05). Median retention of wald_cut's gain (gainful streams): paced_wald 0.87 | 0.91 | 0.98, full_wald 0.77 | 0.88 | 0.86. Told: stoploss 0.951 | 0.938 | 0.962, 1.0% | 5.7% | 3.1% over. Unconstrained at R = 60: wald_cut 2.3% | 6.5% | 4.1% over (worst 0.18 | 0.62 | 0.42).
Findings:
1. No safe-or-calibrated comparator beats the shield. The calibrated stop-loss keeps the budget only by never promoting (beats never 0/100); the calibrated CUSUM costs more than the shield and exceeds the budget (12-48% of runs). Same picture in simulation.
2. Deterministic worst-case reserve (paced queries, no IPW credit): never cheaper than the paced shield (h = 50: +1.4 pp J/J_never on real clean, +6.3 pp in simulation), so the sampled accounting pays for itself; it is not equivalent to the full shield (fewer labels, unqueried exposure never credited). Reported as a distinct, dominated safe reference.
3. The guarantee is not specific to the Wald inner rule: shields around gate_wald and cusum keep the budget everywhere; their cost follows the inner rule's quality (wald < gate < cusum), as the unconstrained rules order.
4. Methods that are cheaper than the shield are exactly those that break the budget (naive stop-loss, unconstrained rules), most at small h and under adverse feedback.
5. Stage 1 selector, development re-check (fresh coins on the same development tapes; not out-of-sample evidence): within 0.2 pp of the better fixed arm at both h and all conditions (h = 14 tracks full, h = 50 tracks paced).
Literature comparator (Du et al. 2021 conservative accounting / Prudent-Banker): not adapted. Both assume feedback on every played round (no purchased or missing labels), have no switching fee or rollback, and control expected (pseudo-)regret relative to a baseline rather than a pathwise high-probability budget; a faithful adaptation would itself be a new method (the paper's related work already says this for Prudent-Banker). Within the 4 h box, the deterministic-reserve arm is the closest "conservative accounting" analogue with the same information, and it is reported.
Limitations: calibrated comparators exist only at h = 14 (no calibration at R = 60); 5 seeds per episode on screen100; all dev data.
Decision: comparator suite settled; the cost-safety frontier (figure F2) is drawn from fair_{sim,real}/_summary.json in Stage 7.
Next: Stage 4 preparation (protocol, freeze, candidate streams; downloads on hold for approval), then Stage 5 synthetic regime experiments (no downloads needed).

## Stage 4 — independent confirmation
- [x] Freeze: configs/tmlr_extension/frozen_method.json (primary = Stage 1 selector over the frozen full / paced shields with wald_cut inner; baselines) + confirmation_protocol.json (conditions, h, B/T, k = 3, delta, 50 seeds from ext_confirmation, metrics, gainful definition, bootstrap, LOFO); record sha256 here.
- [x] (revision 2: programmatic overlap check excluded 6, eligibility 1; 7 verified sources sent to the user for approval) Candidate stream list (15-25, >= 3 families) with licence, chronology, source URL, expected size; disjoint from the 119 development caches and other ShiftLab projects. Model-pair recipe (2 pairs per stream; split 30/20/50).
- [ ] Builder script for confirmation streams + model pairs: written per source after approval (file formats differ); generic model-pair + episode code can follow screen100_build.py / fresh_real.py.
- [x] User approval for all 7 verified sources (2026-12-12, in chat: 'All 7, download approval given'). Amendment A1 written before any download (delay rule, thinning, files, labels, features per source; no hypothesis, threshold, arm or seed changed): configs/tmlr_extension/confirmation_amendment_A1.json sha256 a593a882777efbb637dd1b22838c5846b6d0f1061c4a9ec208127bf1f7cbe0ce.
- [ ] Build streams, run confirmation, analyse (only after approval).
- [ ] Stage 4 report. (HOLD: download approval)

Freeze v1 SUPERSEDED (see v2 below; protocol v1 used k = 3 while all development evidence is at k = 5, and pointed at an h = 14-only calibration). v1 hashes: frozen_method.json 8dc6e4c11c42e31e291732e207721092c43e785ea807abead6aa6473b61c6954; confirmation_protocol.json 3723560e01d21d995758b66cfe7827aed55838fe546be640a3e6ae2705ef8fa9. 
Freeze v2 (2026-12-12; ACTIVE): frozen_method.json be774cc3c9326f15ecdd7c3ea5ffd3af0dcdcbf01b2868ebe7363b00b4fb9edf; confirmation_protocol.json 78b5c52b24cad954c90b96e20aedba0117f6a4db3a534204dec8dce0d106bd94; calibrated_comparators_ext.json f02525403b40cef875287deef8a219655f1eb693aae730cb229a84ede62e759c. Changes from v1: k = 5 (as in all development), B/T = 0.10 only, recalibrated comparators at h = 14 and 50, P4 made directional/secondary after the development check (screen100 k = 5, selector: P1 1.00 at h = 50; P2 0.89-0.99 at h = 50; Spearman(x, retention) only -0.10 to -0.23). ext_confirmation seeds may now be used, but only by the confirmation run on the new streams.
Candidates: configs/tmlr_extension/confirmation_candidates.md (20 candidates, 6 families). Waiting for the user's per-file download approval; Stage 5 synthetic work proceeds meanwhile.
## Stage 5 — regime confirmation
- [x] Write configs/tmlr_extension/regime_experiments.json before running. Written 2026-12-12 after freeze v2; sha256 24707dcc05cd595fba0b9430968930b5dfadfb79190923526b610fe7982513ea. 216 scenarios (E1 56, E2 72, E3 48, E4 40) x 100 seeds from ext_confirmation offset 500000 (the seed registry names run_regime_confirmation.py for this block once the freeze is logged). H5 restated as paced vs full (HALP not adopted). Runner: scripts/paper3/riskbudget/run_regime_confirmation.py.
- [x] E1 delay x headroom at fixed r, B, k: x in {0.1, 0.25, 0.5, 0.75, 1, 1.5, 2}; full, paced, selector, wald; retention, deployment time, forced rollbacks, exceedance.
- [x] E2 label scarcity B/T in {0.05, 0.10, 0.20, 0.50} at low / mid / high x.
- [x] E3 switching fee k in {1, 3, 5, 10} with h fixed (R = 2k + h).
- [x] E4 outcome-independent dropout vs adverse dropout / delay at matched rates.
- [x] Heatmaps data (retention, labels, exceedance, rollbacks) + H1-H5 verdicts; real-data H1/H2 test is P4 of the confirmation protocol.
- [x] Stage 5 report.
### Stage 5 report (2026-12-12)
Completed: registered regime experiments (regime_experiments.json sha256 24707dcc…), 216 scenarios x 100 seeds (ext_confirmation 5309500000-099), 4 arms on identical tapes, 513 s; analysis against the registered thresholds.
Files: scripts/paper3/riskbudget/{run_regime_confirmation,analyze_regime}.py; outputs/.../tmlr_extension/regime/{runs.npz,scenarios.json,scenario_table.csv,summary.json}; ledger row regime_confirmation.
Safety (all 216 scenarios, 21,600 runs per arm): full shield 0 runs above R; paced shield 0 runs above R; unconstrained wald_cut 1,128 runs above R in 55 scenarios (worst scenario 100%).
Verdicts (registered thresholds):
- H1 SUPPORTED. E1 paced: Spearman(x, retention) = -0.77 over 54 gainful scenarios (threshold <= -0.4). Full: -0.72. Median paced retention by x: 0.78 (0.1), 0.66 (0.25), 0.36 (0.5), 0.07 (0.75), -0.20 (1.0), -0.18 (1.5), -0.20 (2.0).
- H2 SUPPORTED. Paced median retention 0.74 (x < 0.5) vs -0.09 (x >= 0.5), difference 0.82 (threshold 0.15). Full: 0.47 vs 0.04.
- H3 SUPPORTED. Scarcity penalty retention(B = 1000) - retention(B = 100), paced: median 0.46 at x = 0.25 (n = 6) vs -0.18 at x = 2 (n = 4); |diff| 0.64 (threshold 0.10). Labels matter where exposure is low; at high exposure the shield's reserves bind before labels do (consistent with Stage 2's mechanism). Small n.
- H4 SUPPORTED (registered statistic: median over 12 cells of Spearman(k, full-shield deployed fraction) = -1.0). Interpretation check: unconstrained wald_cut's deployed fraction is flat in k (0.88-0.98 at gainful paths, every cell), so the effect is the shield's, not the inner rule's fee cutoff. It is large at x = 1 (e.g. h = 14 benstrong 0.59 -> 0.19 from k = 1 to 10; shield/wald deployment ratio Spearman -1.0 in all 6 cells) and negligible at x = 0.25 (changes <= 0.05; the per-cell ranks there are noise). Mechanism: at fixed h a larger k makes every forced rollback and re-promotion consume more budget, which binds when exposure is high.
- H5 NOT SUPPORTED. Full minus paced scarcity penalty, median -0.047 over 15 cells (threshold >= 0.05): the paced shield's label economy does not shrink its scarcity penalty relative to full sampling; if anything the paced penalty is larger.
- E4 (descriptive), mean J/J_never paced | full | wald (wald runs over R of 800): fixed 0.905 | 0.900 | 0.818 (20); independent dropout 30% 1.002 | 0.944 | 0.830 (21); adverse dropout 60% 0.934 | 0.931 | 0.957 (275); favourable delay +400 1.043 | 1.055 | 0.959 (208); adverse delay +400 0.928 | 0.933 | 0.895 (141). Shields 0 over everywhere. Under independent dropout the paced shield loses most of its gain (lost labels stay booked; full sampling recovers through volume); under adverse feedback the unconstrained rule exceeds the budget in 18-34% of runs while the shields keep their gains.
Additional finding (not a registered hypothesis): the full/paced crossover is at true x ~ 0.5 (oracle-of-two median retention 0.51 at x = 0.5, 0.40 at 0.75; paced 0.36, 0.07). The frozen selector in simulation uses rho_prior = 0.118 (no history in a single episode) where the true r = 0.25, so it switches to full only at true x ~ 1.06 and loses 0.15-0.33 of retention at x = 0.5-0.75. On real streams rho_hat comes from earlier episodes, so this applies only to first episodes; it supports the x = 0.5 threshold and argues for estimating r from history or a short label-free warm-up. No change to the frozen method (it is frozen); noted for Stage 7 and future work.
Limitations: r fixed at 0.25 in E1 (x varied through d only); one inner rule; H3 n = 4-6 gainful cells per x level.
Decision: the operating-regime claim (retention falls with exposure; x < 0.5 vs >= 0.5) is now a pre-registered simulation result, not only an association. H5 is reported as a negative result.
Next: Stage 6 decision; Stage 7 (claims ledger, manuscript) can start on Stages 1-3 and 5; Stage 4 waits for download approval.

## Stage 6 — theory (optional)
- [x] Decision + episode-level selection corollary: 07_STAGE6_THEORY_NOTE.md (Option A not pursued since HALP was not adopted; B, C out of scope).
- [x] Safety verification edge tests: tests/test_accounting_invariants.py (16 tests: frozen full shield sup H <= R on 7 edge tapes x 4 budgets incl. R < 2k and h = 0 x B in {0, 1, 200} x 3 inner rules incl. flip-flop and late promotion; frozen paced shield violation frequency 0.0 over 150 seeds per cell; selector and frozen parameters match the frozen file). Full suite: 193 passed.

### Stage 6 report (2026-12-12)
Completed: theory decision, corollary with proof and scope limits, edge-case tests. Files: 07_STAGE6_THEORY_NOTE.md, tests/test_accounting_invariants.py. Tests: 193 passed. Quantitative: no violations in any edge cell. Limitations: the corollary is per episode; within-episode switching of the accounting process is not covered. Decision: no theory beyond the corollary. Next: Stage 7.
## Stage 7 — manuscript
- [x] Backups of user-edited manuscript files before any change: paper/f3_tmlr/_pre_stage7/ (main.tex, make_tables.py, make_screen_tables.py, numbers.tex, screen_numbers.tex, refs.bib). KILL_ARGUMENT.md read first. The extension addresses its P_3 (budget-aware baseline with weaker accounting: worst-case reserve arm + recalibrated comparators on cost). P_6 (registration) is addressed only once configs/tmlr_extension/, the ledger and this log are committed; until then the manuscript says only that the design file was written before the runs and its sha256 is in the ledger.
- [x] CLAIMS_EVIDENCE.md (paper/f3_tmlr/): 21 extension claims -> output, script, config sha256, seed block; status E / D / N / H.
- [x] Generated numbers and tables: paper/f3_tmlr/make_ext_tables.py -> tables/{ext_numbers,tab_ext_fair,tab_ext_regime}.tex (added to build.sh). Figure: figures/fig_ext_regime.py -> fig_ext_regime.{pdf,png}.
- [x] Text for Stages 3, 5, 6: main.tex Section 6.5 "A registered regime study and matched comparators", Appendix "Choosing an arm before each episode" (selector corollary), one Limitations paragraph (single inner rule, r fixed, the independent-dropout failure of the paced arm, selector evidence is development), compute sentence (9 workers). The two simulations are labelled (k = 5, T = 2000 vs the registered k = 3, T = 300). H5 is reported as a registered negative result.
- [x] Build: build.sh -> main.pdf 52 pages, no undefined references. Every pre-existing table is byte-identical after the full rebuild except numbers.tex: WallTotalMin 305 -> 399 and NLedgerStages 16 -> 26, because make_tables.py sums every timed ledger stage and the ledger now includes the extension's runs (correct now that the paper reports them).
- [x] Review fixes: generator split so build.sh needs no venv for the new step (scripts/paper3/riskbudget/export_ext_summary.py -> committed results/riskbudget/ext_summary.json + ext_regime_scenarios.csv; make_ext_tables.py is stdlib only; outputs byte-identical before/after; note make_tables.py itself already needs scipy). Section 6.5: registration wording limited to what is checkable; crossover and E4 sentences stated as observations with generated diagnostics (E4 independent dropout, beneficial paths: deployed 13% paced vs 29% full, vetoed promotions 37 vs 13 per run); one sentence on why the old Table 12 bin does not test the crossover. Rebuilt: 52 pages, no undefined references.
- [ ] HOLD (Stage 4 data approval): independent-evaluation figure, P1-P4 text, abstract / introduction / conclusion update to include the extension and confirmation, FINAL_AUDIT.md.
