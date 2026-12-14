# Programme: development milestones after the external review (started 2026-12-13)

Branch `develop/tmlr-8of10`. Source: the external review pasted by the user on 2026-12-13 (Priorities 1-9 and its conditional
execution tree). Driven by a 10-minute loop; each tick does the next unchecked item, appends a log line, ticks it, commits and
pushes.

## Rules
- **Sell the paper.** Lead with what the evidence supports: the pathwise guarantee, the necessity results, safety on new data and
  under real label maturation, and the operating map that says when the guarantee is cheap. State scope as scope ("savings depend
  on feedback availability"), never as failure. Never carry critical wording from reviews into the manuscript ("negative result",
  "weakness", "not supported" as a headline, "plainly", "honestly"). Registered statistics stay in the paper with their values;
  nothing is invented or claimed beyond the data.
- **HKUSTDial Supervisor-Skills** (installed in ~/.claude/skills) guide every manuscript decision: `tech-paper-template` (each
  contribution maps to a challenge, a method module and a section), `paper-writer` (every claim traces to a result file or proof),
  `paper-polish` (calibrated verbs, no AI tone, no em-dashes), `figure-designer` and the figures4papers style for figures, and
  `pre-submission-reviewer` as the final audit. `idea-evaluator`'s Higher/Faster/Stronger/Cheaper/Broader lens decides what to add
  or cut: an addition must answer a specific reviewer question.
- Every new study gets its own protocol, sha256-hashed and committed before any download or run, and its own seed block
  (ext_factorial 5313..., ext_credit 5314..., ext_wave4 5315... reserved for CIC-IDS2017).
- Never fill a registration form with invented or unapproved personal details. Downloaded files are untrusted (python -I,
  scripts outside data dirs, raw data under gitignored data/raw/).
- Every number in the paper comes from result files through macros. Check any number quoted in the review against the repo
  before it reaches a macro.
- Push only to develop/tmlr-8of10. Stage named paths only (paper/f3_tmlr/_pre_stage7/ is untracked). Commit trailer:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Checklist
### Theory
- [x] M1 Width comparison: exact expected slack of the floor-adjusted bound max(S_hat + D_n, s_obs - N) (sup over sequences; with
  constant pi the sup is at the all-harm sequence), compared with L*; recompute tab_width and WidthRatio macros; state fixed
  horizon and constant propensity; narrow the claim if the ratio weakens, keeping part (i) as the quantile bound.
- [x] M1b Necessity passage in the main text tying together prop:reserves, the C6 ablations (no pending reserve / no rollback
  reserve / no width), the pending-estimate rules (told R, still exceed it) and prop:width; pending-estimate table to the appendix.
### Existing evidence, re-analysed
- [x] M2 100-stream screen at source-group level: group-weighted means, bootstrap over the 8 source groups, full and paced arms
  separately, gainful-stream composition by group; best-of-two 57/100 kept as exploratory.
- [x] M3 Cached real streams: the 12-stream analysis (two outcome-selected streams excluded) becomes the primary cached-stream
  result, recomputed from the same runs; the registered 14-stream numbers stay as the sensitivity check; described as development
  replays.
- [x] M4 Validation waves presented as "Sequential validation studies": wave 1 is the confirmation; waves 2-3 are separately
  protocolised follow-ups; pooled counts descriptive. CUSUM's k = 30 > R regime reported separately from the headline range.
### New studies
- [x] M5a Selector v2: choose eta_min on E4 by the FX1 rule; write configs/tmlr_extension/selector_v2.json; log; commit before FX1.
- [x] M5b Run FX1 (factorial r x d x h x feedback x path, 100 seeds; ext_factorial) in the background.
- [x] M5c Analyse FX1 (F1-F5, (x, eta) map, selector v1 vs v2); figure; paper section. Branch: x predictive -> keep guidance;
  only under fixed delay -> restrict; eta matters -> two-axis map, selector v2 if it helps, else Route B (guidance, no selector
  contribution).
- [x] M6a Credit maturation CM1: download FM Data.zip (Mendeley, CC BY 4.0), check the feasibility gate (origination date and
  default timing). If infeasible: log it, keep hotel/NYC 311, list the official Freddie Mac files as USER.
- [x] M6b (not applicable: infeasible) If feasible: build streams and release times, run, analyse, add to the natural-delay paragraph and figure.
### Manuscript
- [x] M7 Related work: Conformal Policy Control (ICML 2026; fetch and read the proceedings page first) as complementary; a
  conformal policy controller can be the shield's inner rule.
- [x] M8 Restructure with tech-paper-template: central claim in abstract and conclusion (pathwise, time-uniform guarantee on
  cumulative deployment harm under delayed, missing and sampled feedback, plus a characterisation of what the guarantee costs);
  O1 and the never-switch reference discussed in the setting (what operational risk policy the budget encodes); empirical section
  ordered: simulation and ablations, cached streams (12 primary), factorial exposure study, sequential validation and natural
  delays, risk frontier; 100-stream tables, v3 and pending-estimate tables to the appendix.
- [x] M9 Final audit with pre-submission-reviewer and paper-polish; rebuild PDF, claims ledger, final audit, supplement; push.
### USER
- [x] USER CIC-IDS2017: the official download form asks for first and last name, email, organisation, job title and country.
  Needs the user's values and go-ahead (or the user downloads GeneratedLabelledFlows into data/raw/wave3/cic_ids2017/). If
  obtained: a fourth follow-up with its own amendment and seed block ext_wave4.
- [ ] USER Official Freddie Mac loan-level files (account and terms), only if CM1 is infeasible on the Mendeley source.

## Log
- 2026-12-13 setup: FX1 protocol sha256 518688d855fdda29eecc10b0c274b6f150ac8cdef8ec05c7d21a6db97e5e79c1; CM1 protocol sha256
  c760b778b1676dac53835a3d8a62d273bd51aedf924a10c7edc834136588d9ae (both before any download or run); seed blocks ext_factorial,
  ext_credit, ext_wave4 registered. CIC-IDS2017 root https://cicresearch.ca/CICDataset/CIC-IDS-2017/ is the personal-details form
  (USER).
- 2026-12-13 M5a: selector v2 eta_min = 0.8 chosen on the 40 E4 scenarios (mean J/J(never) gain over v1: 0.5 -> 0, 0.6 -> -0.0013, 0.7 -> 0.0114, 0.8 -> 0.0137, 0.9 -> 0.0122, 1.0 -> 0.0097); mean eta by feedback: fixed .968, dropout30 .679, dropout_adverse60 .706, delay_adverse400 .867, delay_favourable400 .870. configs/tmlr_extension/selector_v2.json sha256 082916b46e597e8baf0a7664998a05b22f7c6f15dc9701e560f3b9920af3f2f6, committed before any FX1 run.
- 2026-12-13 M5b: FX1 launched in background (scripts/paper3/riskbudget/run_factorial.py, 324 cells x 100 seeds, ext_factorial 5313000000-5313000099; log outputs/paper3/riskbudget/tmlr_extension/factorial_run.log). Arms for h = 100 use the h = 50 specs with R = 110, as registered.
- 2026-12-13 M1: exact floor-adjusted slack (width_floor_adjusted.py; worst sequence chi = -1 proved by coupling and checked by enumeration for n <= 25). Floor term at most 0.012 on all 18 settings; ratios unchanged to two decimals (largest change 4.567 -> 4.568); WidthRatio macros and tab_width now use the adjusted slack, with a floor-term column. Text states the comparison is at fixed horizon and constant propensity; near-optimality claim kept (it applies directly). Tail: FX1 running.
- 2026-12-13 M2: screen100_groups.py. Clean, h = 50, 8 groups weighted equally, bootstrap over groups: full 0.940 (0.864-0.987), paced 0.934 (0.859-0.982), Wald 0.919 (0.842-0.974); each below 1 in 7/8 groups (forex the exception, Wald 1.015 there). 37 gainful streams from 6 groups (23 electricity); group-weighted share of Wald's gain kept: full 74%, paced 82% (h = 14: 41%, 22%). Shield violations: 2 paced runs at h = 14 (within delta, already reported). Paper: 'By source group' paragraph; best-of-two labelled exploratory. Review's 55/56/37 checked against repo (ScreenFullAlone/PacedAlone/Gainful).
- 2026-12-13 USER items, per user 'just do it': CIC-IDS2017 via amendment A4 (configs/tmlr_extension/confirmation_wave4_A4.json, sha256 a5782774a513d4deb357af9c326b38574b20479ecc4b141ee33a266aaced2f5b, before download): public Hugging Face mirror bencorn/CICIDS2017 pinned at 811c007f, no personal details entered. CM1 Mendeley file: Cloudflare bot check on download (403 challenge); not bypassed.
- 2026-12-13 wave 4: GeneratedLabelledFlows.zip downloaded, size and sha256 7bdbef28...a27a match the pin; eight official per-day CSVs. Registered build unbuildable (first 15% all Monday, benign only). Amendment A4b (drop the benign-only Monday baseline day) written before any arm ran; A4 file sha256 now b3ebdc983f2f341867f339a7dadc32ff758394e61b1fe55af39716f7d5673bc3.
- 2026-12-13 M5b/M5c: FX1 done (739 s; ledger stage factorial_FX1). analyze_factorial.py -> factorial_summary.json. F1 met: Spearman(x, L) paced 0.55 (0.38-0.69), full 0.40. F2 met: paced median kept 91% at x < .5 (n = 67) vs -11% at x >= 1 (n = 12). F3 not met: R^2 log x 0.42 -> 0.62 with log r, log d (margin 0.10). F4 below threshold: 0.27 (0.3). F5 met: 0 shield runs over R in 32,400 per arm; Wald 1,788 runs over in 83 cells. Selector v2 (eta_min .8) 0.883 vs v1 0.876 -> Route B: v1 stays, guidance is the (x, eta/mechanism) map (x < .5 & eta >= .8: paced keeps 97%; adverse dropout 74%; independent dropout: full 37% > paced 14%). Paper: 'Factorial exposure study' paragraphs + fig_factorial (house style).
- 2026-12-13 M6a: FM Data.zip (Mendeley, CC BY 4.0, sha256 2839d786...) is served only after a Cloudflare browser check: curl gets a 403 challenge (not bypassed); the in-app browser passes it but its downloads are not saved to disk. Paper and file previews give no column list, so the CM1 feasibility gate (origination date + default timing) is still open. USER: one-click download of 'FM Data.zip' from https://data.mendeley.com/datasets/bzr2rxttvz/3 into data/raw/credit_cm1/; the loop then checks the gate and runs CM1. Natural-delay evidence meanwhile: hotel + NYC 311.
- 2026-12-13 wave 4 done: 120 tasks, 233 s (ext_wave4). CIC-IDS2017 A: Wald gains 61% of J(never); selector 0.395 at the primary cell, keeps 99%; 0 shield runs over R in all cells (Wilson U95 0.4%). Pooled waves 1-4 (confirmation_summary_pooled4.json): P1 6/6 from 4 groups, P2 0.98 on 4 pairs from 3 groups, P4 -0.77 (n = 6, descriptive), totals over R unchanged (shield 0). Paper: 'Fourth validation wave' paragraph; abstract (four sequential validation studies; FX1 sentence), limitations, exclusions, claims row, fig_cross_family on pooled4 (32 pairs). Claims rows 27-30.
- 2026-12-13 M3: 12-stream view leads Section 6.3 ('Primary view' paragraph; macros Sens* from results/riskbudget/sensitivity_12streams, same runs and seeds): never 602.19, Wald 422.60 (gain 180, 456 runs over R = 24); shield 0 runs over its budget; full keeps 46% (h14) / 56% (h50), paced 51% / 82% / 89% (h100). Registered 14-stream table kept as 'Registered analysis'. Intro and limitations updated; review's 82 / 75 / 46% / 39% / 82% checked. FM Data.zip not yet in data/raw/credit_cm1/.
- 2026-12-13 M1b: 'Each part of the accounting is necessary' paragraph at the end of the theory section: pending exposure (prop:nocert, prop:reserves; no-pending ablation 0.940; pending-estimate rules exceed R in simulation), rollback fee (prop:reserves; 0.862), width (prop:width; 0.341). tab:pending moved to 'Further tables' (main text references Appendix Table). PDF 63 pages, 0 overfull, 0 undefined.
- 2026-12-13 M6a: FM Data.zip supplied by the user (Downloads), sha256 2839d786...a64 matches CM1. Feasibility gate FAILED: 80 columns = Loanref (encodes origination quarter), origination-time features, DFlag (binary default within window); no default month or months-to-default. FM12/FM36/FM60 OOT samples are disjoint vintages (2018/2016/2015; 0 shared loans), so timing cannot be reconstructed across windows. Per protocol: recorded infeasible, not run, no dates synthesised. One sentence in the appendix (Delays paragraph) with citation. M6b not applicable. Official Freddie Mac monthly files (account + terms) remain an optional USER item.
- 2026-12-13 M4: (a) expensive_switch (k = 30 > R = 20) reported separately: excluding it, every comparator's worst regime is adverse dropout, range 64-85% (CUSUM 68.4% there; 98.7% in expensive_switch). Abstract, intro, limitations use the adverse-dropout range; results paragraph keeps the registered worst-regime values and explains the k > R regime; overview caption keeps registered 64-99%. Macros CThreeMinWorstExK/MaxWorstExK/CusumExpensive/CusumWorstExK (make_tables.py, asserts dropout_adverse). (b) Section 6.5 retitled '... and sequential validation studies'; new framing paragraph (wave 1 = registered confirmation; waves 2-4 each fixed in its own amendment before download after earlier waves were known; pooled counts descriptive); paragraphs 'Wave 1: the registered confirmation', 'Wave 2', 'Wave 3', 'Wave 4'. PDF 64 pages, 0 overfull, 0 undefined.
- 2026-12-13 M7: proceedings page https://proceedings.mlr.press/v306/prinster26a.html read (ICML 2026, PMLR 306:99772-99824; seven authors). Related work: paragraph after Prudent-Banker positioning Conformal Policy Control as complementary (controls how aggressively an untested policy acts vs cumulative deployment cost with fees, rollback reserve, late/sampled/missing labels) and composable (it can be the shield's inner rule). refs.bib entry from the page's BibTeX. Build clean.
- 2026-12-13 M8: (1, 78d6a4c) abstract rewritten around the central claim (time-uniform guarantee on cumulative deployment harm under late/sampled/missing labels + cost characterised by x), 445 -> 342 words; screen now sold by the group-weighted result (7 of 8 groups), not the exploratory better-of-two; FX1 and 12-stream shares in abstract; contributions (12 primary, four studies, FX1); conclusion opens with the central claim, adds FX1, 'four sequential validation studies'; setting: risk-policy reading of R and delta, O1 scope as scope. (2) Section 6 reordered: setup, budget exceedance+ablations, calibrated comparators, real streams (12 primary), 'The exposure ratio predicts the cost' (regime map + registered regime study + FX1), 'Sequential validation studies and natural label delays' (sec:ext), 'Choosing the risk level'. Matched comparators paragraph + tab:ext_fair moved to Appendix app:matched with a one-sentence pointer; 100-stream and pending tables already in the appendix (no separate v3 table in main text). Labels +1 (app:matched), 0 undefined/multiply defined/overfull; PDF 62 pages. Claims table row renamed; CLAIMS_EVIDENCE.md sync left for M9.
- 2026-12-13 M8 follow-up: sec:ext refs retargeted by content (contribution bullet -> sec:regimemap, sec:ext, new sec:risk; DISCERN/gated-rule sentence and selector appendix -> app:matched; limitations and repro -> sec:regimemap); abstract restores 'given a long enough horizon', uses 'predicted by' x, both retention figures in % (new macro RegHTwoLoPct 74; FX1 91% with 'where labels return'); conclusion opener calibrated ('x ... predicts whether the bound will be cheap'); pointer sentence names k=5, B=200. ext_summary.json (exporter record of wave-4/FX1 macros) committed. 0 undefined/overfull, 62 pages.
- 2026-12-13 M9: scan of main.tex for banned AI-tone words, em-dashes and self-critical wording: clean; stale wave/stream counts: none left. Float order fixed (tab:confirm before tab:sim, tab:price before tab:real; now numbered in order of first reference). CLAIMS_EVIDENCE rows 31-34 (12-stream view, 64-85% with k>R separate, necessity, CM1 infeasible); FINAL_AUDIT.md section for the 8/10 programme. PDF 62 pages, 0 undefined, 0 overfull. Anonymised supplement rebuilt from this commit (dist/, git-ignored).
