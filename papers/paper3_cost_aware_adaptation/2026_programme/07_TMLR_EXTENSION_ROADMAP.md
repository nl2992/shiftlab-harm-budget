# TMLR extension roadmap (condensed from the user's brief, 2026-12-12)

Branch: `develop/tmlr-adaptive-shield`. Progress and decisions: `07_TMLR_EXTENSION_PROGRESS.md`.
Numbers below are the brief's proposed settings and targets, not results.

## Principles
1. Meaningful contributions over marginal tuning. 2. Staged: smoke (5–10 seeds) → dev screen (30 seeds, 24–36 regimes) → dev validation (100–200 seeds) → frozen confirmation (50 paired seeds) → stress audit (1,000 seeds).
3. Keep every result, including failed variants. 4. Never tune on confirmation data. 5. No fabricated numbers, citations or proofs.
6. Correctness is mandatory; utility targets are guidance. 7. If a hypothesis fails: diagnose, test one justified alternative, or narrow the claim.
8. Stop expanding once the paper has coherent theory, fair evidence and a defensible interpretation.
End of every stage: completed work, files changed, tests run, quantitative results, failures, decision (proceed / revise / retain), next experiment.

## Stage 0 — freeze baseline
Branch; record commit + manuscript checksum; run tests; rebuild tables/figures/PDF; inventory 14 streams, 100-stream screen, synthetic regimes, provenance; overlap with RB-DP / Harm Monitoring / Label Cost repos (`../shiftlab-*`); experiment manifest (dataset + model-pair ids, episode bounds, loss-cache hashes, budgets, prices, k, delays, seed blocks, dev vs confirmation); archive current methods as immutable references. Reuse `run_confirm.py`, `run_real.py`, `run_v3.py`, `run_real_v3.py`, `exposure_ratio_test.py`, `run_label_budget.py`.

## Stage 1 (WP1) — prospective shield selection
Current 57/100 uses J_oracle = min(J_full, J_paced) chosen on the same data: oracle diagnostic only.
Selectors (fixed per episode first; within-episode switching only if a proof audit allows it):
- S0 fixed full; S1 fixed paced.
- S2 exposure: x̂ = ρ̂·d̂ / h, h = R − 2k (h ≤ 0 → existing feasibility rules). ρ̂, d̂ from history available before the episode. τ_x ∈ {0.25, 0.5, 0.75, 1.0}. Don't presume which side favours full.
- S3 resource: b̂_t = B_t / max(ρ̂_t (T − t + 1), 1); grid exposure {0.25, 0.5, 1.0} × label-availability {0.1, 0.25, 0.5} × modes {full, paced, existing blind/full hybrid}; 12–24 configs.
- S4 (only if S2/S3 fail): shallow decision tree on dev data only.
Metrics: G_m = J_never − J_m; η = G_sel / G_oracle on eligible streams (oracle gain positive, non-negligible); Δ = (J_sel − J_oracle)/max(J_never, ε).
Targets: median η ≥ 70% (strong 85%); median Δ ≤ 3% (strong 1%); within 1% of best fixed arm (strong 2% better); safety preserved; one interpretable rule.
If all fail: report best fixed arm with a when-to-use recommendation. Never report oracle as deployable.

## Stage 2 (WP2) — headroom-aware label pacing (HALP, working name)
Slack S_t = R − W_t (W_t = shield accounting check); h_ref = max(R − 2k, 1).
- v1 slack-adjusted: π = clip(b̂_t·m_t, π_min, 1); m_t = m_high if S_t/h_ref < τ_s, m_low if large slack, else 1. m_high ∈ {1.5, 2.0}, m_low ∈ {0.5, 0.75}, τ_s ∈ {0.15, 0.30}, high-slack boundary ∈ {0.5, 0.75}; 8–16 combos.
- v2 protected reserve r_B ∈ {0.10, 0.20, 0.30} (reuse existing label_reserve in paced controller).
- v3 pending-aware: P = pending reserve / h_ref, thresholds {0.25, 0.5, 0.75}, on best v1/v2.
Rules: rates predictable; existing hard budget + feasibility check is final authority; fallback rates then keep incumbent/rollback. No confidence-process resets, no retrospective propensity changes, no early release of pending reserves, no switching between confidence sequences assuming separate error budgets.
Synthetic grid (24–36 representative scenarios, not full product): T {500, 2000}; h {6, 14, 50}; B/T {5, 10, 25%}; delay {1, 5, 20, 50}; disagreement {10, 30, 60%}; dropout {0, 10, 30%}; challenger {persistent advantage, persistent harm, reversal, gradual deterioration}. 30 seeds screen, 100–200 for promising.
Targets (any one suffices): −10% labels at comparable cost (strong 20–30%); −1–2% net cost (strong 5%); +5pp gain retention (strong 10–15); −15% exhaustion rollbacks (strong 30%); violations consistent with guarantee. Max two optimisation rounds. Frame as preserving headroom / feasible deployment, NOT as post-settlement label saving (that is the Label Cost paper).

## Stage 3 (WP3) — fair comparators
Never; tuned Wald; calibrated stop-loss; calibrated CUSUM; deterministic worst-case reserve (if identical to full shield, report the equivalence); shielded alternative inner rule; full shield; paced shield; best new candidate. Optional (≤4 h) adaptation of Du et al. 2021 conservative accounting or Prudent-Banker, documenting information, guarantee, switching cost handling, label budget.
Fairness: same losses, horizon, prices, delays, dropout, k, R, comparable tuning, paired seeds, no future info. Report unshielded / calibrated / formally safe groups separately.

## Stage 4 (WP4) — independent confirmation
15–25 new chronological classification streams (min 12), ≥3 application families (text, finance, network, industrial, transactions, energy/environment); check licence, true temporal order, overlap with existing 114 streams, outcome exogeneity. No artificial ordering of static data. ~2 model pairs per stream (e.g. LR vs GBM; RF vs later-trained; old-window vs updated same model); challenger need not be better; eligibility by provenance/quality, not results. Split ≈ 30% train / 20% update / 50% replay, fixed before evaluation. Group streams sharing a source.
Protocol: h {14, 50}; B/T {10, 25%}; feedback {clean, fixed delay, delay+dropout}; k = 3; δ = 0.05; 50 paired seeds; one frozen primary method; 6–8 baselines. Freeze method + protocol (sha256) before opening outcomes.
Meaningfully gainful = frozen unconstrained reference cuts net cost ≥5% vs never (retrospective subgroup only).
Stats: aggregate within dataset; bootstrap 2,000–5,000 at dataset/family level preserving pairing; leave-one-family-out. Never treat replays as independent observations.
Targets: ≥12 datasets (strong 20), ≥3 families (5), ≥18 pairs (40); shield beats never on ≥70% gainful streams (85%); median gain retention in low-exposure ≥60% (80%).
Downloads need the user's per-file approval (name, source, size) — hold and ask.

## Stage 5 (WP5) — operating-regime confirmation
H1 retention falls with exposure/headroom (Spearman ≤ −0.4); H2 low-exposure retains ≥15pp more (median); H3 label scarcity moderates; H4 higher k reduces feasible deployment; H5 adaptive pacing reduces scarcity penalty. H1, H2 primary.
E1 delay × headroom → x ∈ {0.1, 0.25, 0.5, 0.75, 1, 1.5, 2}. E2 B/T ∈ {0.05, 0.10, 0.20, 0.50} at low/mid/high x, full vs paced vs new. E3 vary k with R = 2k + h fixed h. E4 outcome-independent vs admissible outcome-dependent dropout/delay.
Heatmaps: retained gain, labels, exceedance prob/magnitude, forced rollbacks.

## Stage 6 (WP6) — optional theory
A: predictable rate selection from an admissible menu, in one accounting process, preserves the guarantee (likely a corollary of the existing theorem + exact-coin mixture lemma). Proof checks: predictability, current coin, no retro propensities, width accumulation, settlement, budget exhaustion, no error-budget reset, O3. B: broader lower bound in (h, d, ρ, B) only with explicit stochastic assumptions. C: drawdown control → separate paper.

## Safety verification (all stages)
Deterministic edge tests (all-harm, all-gain, alternating, h = 0, k > budget, immediate exhaustion, infinite delay, no/all disagreements, repeated promote/rollback, late ride-out, rate switching). Exhaustive T = 4–8 enumeration with exact violation probability for sampled variants. Monte Carlo: 10–20 high-risk scenarios × 1,000 seeds, Wilson intervals; do not demand zero violations at δ = 0.05.

## Stage 7 — manuscript
Structure: intro; related work; formulation; shield; resource-aware monitoring; limits; experiments; operating regimes; limitations. 5–6 main figures (overview, safety–utility frontier, independent evaluation, regime map, label scarcity, mechanism ablation). `paper/f3_tmlr/CLAIMS_EVIDENCE.md`, `FINAL_AUDIT.md`. All numbers generated from saved records. Distinguish from RB-DP (when to intervene), Harm Monitoring (detection via selective labels), Label Cost (cheaper certificates).

## Repository layout
New code: `src/shiftlab/paper3/riskbudget/{shield_selector,adaptive_pacing,accounting_audit}.py`; scripts `scripts/paper3/riskbudget/run_{selector_dev,adaptive_pacing,fair_comparators,independent_validation,regime_confirmation}.py`, `analyze_tmlr_extension.py`; configs `configs/tmlr_extension/*.json`; tests `tests/test_{adaptive_pacing,selector_no_leakage,accounting_invariants,exhaustive_short_horizon}.py`; outputs `outputs/paper3/riskbudget/tmlr_extension/{development,confirmation,robustness,summaries}`. Check existing names before adding. Every run saves config, commit, data hashes, seeds, wall clock, results (ledger `riskbudget.jsonl`). Compute: CPU multiprocessing (10 cores locally); GPU only for training model pairs (Colab T4 via `colab/t4_setup.ipynb`).
