# Claims and evidence: TMLR extension (2026-12-12)

This ledger covers only the claims the extension adds (Section 6.5 "A registered regime study and matched comparators", Appendix "Choosing an arm before each episode", and one Limitations paragraph). The claims of the original manuscript are covered by `KILL_ARGUMENT.md` and the appendix claims table.
Each manuscript number is a macro in `tables/ext_numbers.tex`. `scripts/paper3/riskbudget/export_ext_summary.py` (venv) computes the numbers from the outputs listed here into the committed file `results/riskbudget/ext_summary.json`; `make_ext_tables.py` (standard library only) writes the .tex files from it. Ledger: `papers/paper3_cost_aware_adaptation/2026_programme/ledger/riskbudget.jsonl`.

Status: **E** = established by a run listed here. **D** = development evidence: data used to build the method. **N** = registered negative result. **H** = on hold.

| # | claim (manuscript wording, short) | status | evidence (outputs) | script | config / sha256 | seeds |
|---|---|---|---|---|---|---|
| 1 | Regime study: 216 scenarios; the design file (hypotheses, thresholds) was written before the runs and its sha256 is recorded with the runs in the ledger | E (design file and ledger committed in b05f381) | `configs/tmlr_extension/regime_experiments.json`; ledger row `regime_confirmation` | `run_regime_confirmation.py` | 24707dcc05cd595fba0b9430968930b5dfadfb79190923526b610fe7982513ea | ext_confirmation 5309500000-099 |
| 2 | Full sampling 0 and paced 0 runs above R in 21,600 runs each; Wald with cutoff 1,128 runs above R in 55 scenarios | E | `outputs/.../tmlr_extension/regime/summary.json` (safety) | `analyze_regime.py` | same | same |
| 3 | H1: Spearman(x, share kept), paced = -0.77 (full -0.72) | E | `regime/summary.json` (H1, E1_*) | `analyze_regime.py` | same | same |
| 4 | H2: median share kept 0.74 (x < .5) vs -0.09 (x >= .5); full 0.47 vs 0.04 | E | `regime/summary.json` | same | same | same |
| 5 | The full and paced arms cross near x = .5; the paced arm loses deployment time faster than it saves labels | E (descriptive) | `regime/scenario_table.csv`; `tables/tab_ext_regime.tex` | `make_ext_tables.py` | same | same |
| 6 | H3: scarcity penalty 0.46 (x = .25) vs -0.18 (x = 2) | E (n = 6 and 4 gainful cells) | `regime/summary.json` (H3) | `analyze_regime.py` | same | same |
| 7 | H4: higher k at fixed h lowers full-shield deployment; Wald's own deployment flat in k; large at x = 1, negligible at x = .25 | E (registered statistic plus a post hoc interpretation check) | `regime/scenario_table.csv` (E3 rows); check recorded in the progress log, Stage 5 | `analyze_regime.py` | same | same |
| 8 | H5 not supported: median full-minus-paced penalty -0.05 over 15 cells | N | `regime/summary.json` (H5) | same | same | same |
| 9 | E4: under independent 30% dropout the paced arm loses its gain (1.002 vs 0.944 full; deployed 13% vs 29%, 37 vs 13 vetoed promotions per run on beneficial paths; observation, no mechanism claimed); under adverse feedback Wald exceeds R in 18-34% of runs | E | `regime/summary.json` (E4) | same | same | same |
| 10 | Recalibrated stop-loss meets the standard only at margins 15 / 51, which block every first promotion; one unit less exceeds R in 68% / 52% of runs in the worst scenario | E | `configs/tmlr_extension/calibrated_comparators_ext.json` (frontier) | `calibrate_comparators_ext.py` | f02525403b40cef875287deef8a219655f1eb693aae730cb229a84ede62e759c | ext_dev_validate 5306003000-099 |
| 11 | No CUSUM threshold met the standard (best: 96% / 72% of runs above R in the worst scenario) | E | same | same | same | same |
| 12 | Matched comparators on 100 streams: calibrated stop-loss beat never switching on 0 streams; calibrated CUSUM exceeded R in 4-49% of runs | D (streams are development data) | `development/fair_real{,_cal}/` | `run_fair_comparators.py`, `analyze_fair.py` | arms in `fair_real/_arms.json` | ext_dev_screen 5305007000-004 |
| 13 | Worst-case reserve with paced queries: 0.977 vs 0.963 J/J_never at h = 50 (+1.4 points; +6.3 in simulation) | D (real) / E (sim) | `fair_real`, `fair_sim` | same | same | real as above; sim 5305008000-049 |
| 14 | Shield around gated Wald or CUSUM keeps the budget; its cost follows the inner rule | D | `fair_real`, `fair_sim` | same | same | same |
| 15 | 342,510 shielded runs: full 0, paced 1 above R (within delta) | D | `fair_real` | `make_ext_tables.py` | same | same |
| 16 | Every arm cheaper than the shield exceeded the budget; Wald above R = 24 in 22% of clean runs (up to 27%) | D | `fair_real` | same | same | same |
| 17 | The selector was within 0.3 points of J/J_never of the better fixed arm | D (fresh coins on development tapes; not out-of-sample) | `fair_real` | `analyze_fair.py` | `configs/tmlr_extension/frozen_method.json` be774cc3c9326f15ecdd7c3ea5ffd3af0dcdcbf01b2868ebe7363b00b4fb9edf | ext_dev_screen |
| 18 | In simulation the selector uses a prior rate and gives up a median 0.10-0.20 of the gain at x = .5-.75 | E | `regime/scenario_table.csv` | `make_ext_tables.py` | regime config | ext_confirmation |
| 19 | Episode-level selection keeps each arm's guarantee (corollary) | E (proof) | `main.tex` Appendix "Choosing an arm before each episode"; `07_STAGE6_THEORY_NOTE.md`; `tests/test_selector_no_leakage.py` | n/a | n/a | n/a |
| 20 | Edge-case safety of the frozen arms (R < 2k, h = 0, B = 0 or 1, labels that never arrive, flip-flop proposer) | E | `tests/test_accounting_invariants.py` (16 tests; suite 193 passed) | pytest | n/a | n/a |
| 21a | P3 safety: full, paced and selector arms 0 runs above R in all 6 cells (17,100 runs per arm and cell); Wald with cutoff 61-339 per cell | E | `outputs/.../tmlr_extension/confirmation/_summary.json`; committed `results/riskbudget/confirmation_summary.json` | `run_independent_validation.py`, `analyze_confirmation.py` | confirmation_protocol.json 78b5c52b…; frozen_method.json be774cc3…; amendment A1 a593a882… (commit 073bdd9, before any download); data stats.json 03f58e64… (commit 8e66f7a, before any arm ran) | ext_confirmation 5309000000-049 |
| 21b | P1: selector cheaper than never on 4/4 gainful pairs (clean, h = 50) | E, but n = 4 pairs from 2 sources in one family; bootstrap interval degenerate; leaving out the industrial family leaves no gainful pair | same | same | same | same |
| 21c | P2: median share kept 0.98 on gainful pairs with x < 0.5 | E, n = 2 (both steel) | same | same | same | same |
| 21d | P4: Spearman(x, share kept) = -0.60, interval [-0.60, 1.00]: not supported | N | same | same | same | same |
| 21e | Not obtained: CIC-IDS2017 (registration form), UNSW-NB15 (SharePoint folder); unbuildable: CTU-13 scenario 1 (one class in the first 15%) | reported | `data/confirmation_losses/stats.json` | `build_confirmation.py` | same | n/a |

Not claimed anywhere in the manuscript: HALP (Stage 2 negative result, kept in the progress log only); within-episode switching of the accounting process; real-data evidence for the selector beyond development streams.
