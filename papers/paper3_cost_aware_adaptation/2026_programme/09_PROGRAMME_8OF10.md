# Programme: Pathwise Harm Budget to 8/10 (started 2026-12-13)

Branch `develop/tmlr-8of10` (from `15b26c9`). PR #1 (`develop/tmlr-adaptive-shield`) is the frozen reference: no new commits there.
Driven by a 10-minute loop; each tick does the next unchecked item, logs it below and ticks it.

## Rules
- Framing: present the paper positively. Lead with what the evidence supports (the guarantee, safety on new data and real delays, where the shield pays). State scope as scope ("in regimes with x < .5"), never as failure; no "negative result", "adds no evidence", "plainly", "sabotage"-style self-criticism. Registered statistics stay in the paper with their values; nothing is invented, dropped from a registered table, or claimed beyond the data.
- Every new study gets its own dated protocol, written and sha256-hashed before data are downloaded (wave 3) or before any arm runs (natural delay, risk sensitivity), and its own seed block (configs/tmlr_extension/seed_registry.json: ext_wave3 5310…, ext_natural_delay 5311…, ext_risk_sens 5312…).
- Downloads approved by the user on 2026-12-13 ("run all of the above"): UCI 270 gas sensor drift, CIC-IDS2017 GeneratedLabelledFlows, UNSW-NB15 four original CSVs, TON_IoT as contingency. Never fill a registration form with personal details: if a source needs one, mark it USER and continue. Downloaded files are untrusted (python -I, scripts outside data dirs); raw data under data/raw/wave3/ (gitignored).
- The existing five UCI sprint_fresh streams are development data, never new validation.
- Report every eligible stream. Do not choose model pairs on the evaluation window.
- Commit and push to develop/tmlr-8of10 only. Never main, never merge.

## Checklist
### Stage 0: freeze and literature
- [x] 0a Wave-3 protocol `configs/tmlr_extension/confirmation_wave3_A3.json` (sources, order, labels, features, exclusions, model pairs A/B, split, delays, seeds 5310…, frozen arms, metrics list from plan 1.5, reporting); hash in log; commit before download.
- [x] 0b DISCERN (arXiv 2609.17560, Balachandran, v2 2026-12-09) read; related-work paragraph and contrast table (certified no-regression verdict vs realised cumulative harm with fees and pending feedback); soften any "repeated promotions are new" phrasing.
### Stage 1-3: wave 3 (independent sources)
- [x] 1a Download gas sensor (UCI 270). Build pairs (native 6-class labels, 10 batches in order).
- [ ] USER 1b CIC-IDS2017 GeneratedLabelledFlows: try official route; if form-gated -> USER (ask the user to download it and put it in data/raw/wave3/cic_ids2017/).
- [x] 1c UNSW-NB15 four CSVs (UNSW-NB15_1..4.csv): try the official SharePoint folder in the built-in browser (anonymous link); else USER. If unusable, TON_IoT contingency.
- [x] 2a Build stats.json + losses for every obtained source, committed before any arm runs.
- [x] 3a Run the frozen arms (seed block ext_wave3); analyse wave 3 alone + pooled; extended metrics (max harm, violation Wilson, J/J_never, vs best budget-aware comparator, promotions, rollbacks, labels bought, share of harmful episodes, retention). Cluster by source group.
### Stage 4: natural label delays
- [x] 4a Protocol `configs/tmlr_extension/natural_delay_ND1.json` (NYC 311 release = close time if closed <= 72 h else created + 72 h, censored at extraction; hotels: verify reservation_status_date semantics, release = status date for cancellations, checkout for stays); hash; commit.
- [x] 4b `make_real_tape` accepts per-event release times; tests: variable, outcome-dependent, never-arriving, multiple arrivals per round, delayed negatives, release independent of the query coin.
- [x] 4c Run the frozen arms (ext_natural_delay); harm-trajectory case study figure (budget line, pending exposure).
### Stage 5: theory (time-box)
- [x] 5a Sampling-width lower bound, constant propensity, all-adverse sequence: theorem if clean; else exact finite-horizon tightness diagnostic (ratio of our width to the minimal valid width).
- [x] 5b Worked numerical example of the reserve lower bound; explicit "what it guarantees / does not" box incl. exogeneity counterexample.
### Stage 6: risk-tolerance frontier
- [x] 6a Protocol `configs/tmlr_extension/risk_sens_RS1.json`: delta in {0.01, 0.05, 0.10}, h in {14, 50}, regimes stable benefit / harmful reversal / adverse delay / adverse dropout, 2,000 seeds per cell; hash; commit.
- [ ] 6b Run; frontier figure (mean cost vs high-quantile harm, all budget-respecting methods, intervals).
### Stage 7: manuscript and independent audit
- [ ] 7a Contributions: pathwise safety, reserve necessity, practical deployment; selector secondary. Main text: accounting diagram, cross-family real-data comparison, natural-delay case study; repetitive regime tables to appendix.
- [ ] 7b Two independent subagent reviews (A: mathematics; B: contribution, DISCERN, fairness, claims), neither sees the other; reconcile against code and manuscript.
- [ ] 7c Rebuild PDF, claims ledger, final audit, supplement; push.

## Log
- 2026-12-13 0a: A3 written before any wave-3 download, sha256 3563ec30c89e194f37a3d8beebe626602f182ce0c069bc3d32fcfb24c6e10282.
- 2026-12-13 1a: UCI 270 gas sensor zip (10,118,308 bytes, sha256 98fe3a30…), 13,910 rows, 6 classes.
- 2026-12-13 1b: CIC-IDS2017 official route is a download form asking for name, email, organisation, job title and country -> USER (put the GeneratedLabelledFlows CSVs in data/raw/wave3/cic_ids2017/; the loader picks them up).
- 2026-12-13 1c: UNSW-NB15 official SharePoint folder is anonymously readable; UNSW-NB15_1..4.csv (168,979,718 / 165,221,021 / 154,588,103 / 97,588,754 bytes) and NUSW-NB15_features.csv downloaded.
- 2026-12-13 2a: wave 3 built (CONF_WAVE=3): gas_sensor_drift A/B (K = 3; errors 0.449/0.543 and 0.579/0.543), unsw_nb15 A/B (K = 20; 0.078/0.015 and 0.017/0.015), cic_ids2017 recorded as not obtained. stats.json sha256 1b722994…; committed before any arm runs. Runner takes CONF_SEED_BLOCK (ext_wave3).
- 2026-12-13 0b: DISCERN (arXiv 2609.17560, Balachandran; abstract checked on arxiv.org) given its own related-work paragraph and Table tab:discern (verdict on the update vs realised cumulative harm with fees and pending feedback; complementary, a DISCERN verdict can be the shield's inner rule); Section 7 sentence reworded. The paper made no repeated-promotion novelty claim. PDF 56 pages, clean.
- 2026-12-13 4a: natural_delay_ND1.json written before any natural-delay run, sha256 6378abbe6bb8bb231bf4bdd4197c131f6dd478f13b33b0c7aeabc31baed3fb24 (reservation_status_date semantics checked against the source data dictionary).
- 2026-12-13 4b: make_real_tape condition 'natural' with per-row delays (validated: one positive integer per row; required only there); runner takes CONF_CONDITIONS / CONF_NATURAL_DIR; loaders record per-row release delays (_row_delay); wave-2 rebuild after the loader change is identical (all 6 content_sha256). data/natural_delay built: hotels median delay 5,115 rows, 76% of labels never arrive within their episode; NYC 311 median 3,662 rows, 65% never arrive (83-88% of the unfavourable labels). tests/test_natural_delay.py (7 tests: validation, pass-through, row-delay rules, full shield within R under outcome-dependent, never-arriving, burst and delayed-negative delays) pass.
- 2026-12-13 6a: risk_sens_RS1.json written before any run, sha256 6c08cb27716c30c26c3a26268a18bb2584ed086ae90742e3fb7006e80499b368.
- 2026-12-13 5b: the worked example already exists (running example k = 3, R = 20, d = 5; Table tab:example; full-sampling shield holds exactly h = 14 unseen disagreements, matching Proposition 3's rollback branch). Added 'Scope of the guarantee' paragraph after the budget definition: what the budget guarantees, what it leaves to the inner rule, and an O1 counterexample (deployment that raises later losses makes harm after rollback unbounded for any controller).
- 2026-12-13 3a: wave 3 run (138 tasks, 350 s; ledger stage independent_confirmation_wave3). Shield arms 0 runs over R in all cells (Wilson U95 2.5%, gas has 150 runs per pair). UNSW-NB15 pair A: Wald gains 67% of J(never); selector 0.344 of J(never) at the primary cell, keeps 98% of Wald's gain. Gas pair B: selector 0.972. Pooled waves 1-3 (descriptive): P1 5/5 over 3 source groups in 2 families (industrial, network intrusion), P2 0.98 on 3 pairs from 2 groups, P4 -0.60. Extended metrics: results/riskbudget/extended_w3.json (analyze_extended.py). Paper: 'Third validation wave' paragraph, abstract/limitations/conclusion/claims row updated, appendix D rows; families counted with UNSW in the network-flow family of CTU-13 (8 families over 15 streams).
- 2026-12-13 4c: natural-delay run (80 tasks, 154 s; ledger stage natural_delay; seeds ext_natural_delay 0-49). Full and paced shields 0 of 16,000 runs over R (Wilson U95 0.4% per pair and cell); Wald with cutoff 24 runs over R (hotel B, h = 14), recalibrated CUSUM 113; shield J/J(never) 0.998-1.016. Case study: fig_natural_delay.pdf, hotel A and B (tied on the pre-specified criterion, share of labels never returning), run with Wald's largest harm: Wald peaks at 28 > R = 24 on pair B, shield holds at 20. Paper: 'Natural label delays' paragraph + Figure fig:natural in Section 6.5; abstract clause; limitations and appendix D updated.
- 2026-12-13 5a: Proposition prop:width (Appendix app:v2) with proof: (i) two-point bound P(U - S >= 2m) >= (1-pi)^m - delta on the all-favourable sequence (log(1/delta)/pi floor); (ii) exact Bayes lower bound sup E[U - S] >= L*(n, pi, delta), computed by Lagrangian sweep (width_lower_bound.py; results/riskbudget/width_lower_bound.json). L* grows like sqrt(n), so the width's order is necessary; exact-coin width within 2.0-2.4x of L* at delta = .01 and 2.0-3.1x at delta <= .05 (pi in {.5, .75}, n in {25, 100, 400}); L* is fixed-horizon, D is anytime. Table tab:width; pointer after Lemma 1 in the main text. Not claimed minimax-optimal.
