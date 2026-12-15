# Literature refresh for Paper 3 (harm budget), 2026-12-14

Extends `LITERATURE_REVIEW_2026-11-19.md`. Searches on 2026-12-14 covered conservative bandits with delays, anytime-valid certification of model updates, and harm budgets with rollback, switching fees and selective labels. Details below come from arXiv abstract pages read on that date; full texts were not re-read, so entries marked "abstract" rest on the abstract alone.

## Papers found since the 2026-11-19 review
| Work (arXiv, v1 date) | What it does (abstract) | Boundary with this paper |
|---|---|---|
| Alzahrani, Conservative Meta-Agent Search, 2610.31436 (22 Oct 2026) | Sequential incumbent replacement with switching costs, a simulated canary and pre-specified rollback; per-update false-promotion rate calibrated empirically | Same deployment setting. Its calibration is empirical; this paper gives a pathwise bound on realised cumulative harm with fees, delayed and missing labels. Candidate related-work citation. |
| Usama, Qadir, Certifying Declared Change Envelopes, 2611.04192 (3 Nov 2026) | Anytime-valid label-free certificates that an update leaves decisions unchanged outside a declared scope | Certifies scope of change, not harm; no promotion, rollback or fees. Complements the label-free side. |
| Wang et al., Pay Once, Certify Every Round, 2611.41181 (30 Nov 2026) | Anytime-valid accept / none-better verdicts for self-improvement rounds from part of a score table | Accept-or-reject error control; no cumulative harm, delayed labels or rollback fee in the abstract. |
| Kuang, Xia, Anytime-Valid Model Evaluation with Selective Queries, 2611.37108 (27 Nov 2026) | e-process elimination for Top-K and target qualification with selective querying | Model selection with query cost; no deployed reversible decision. Related to the sampling width. |
| Sengupta, Self-Evolving Agents with Anytime-Valid Certificates, 2607.00871 (1 Jul 2026) | Anytime-valid gate admits each agent modification against a fixed error budget | Gate on admission error; harm accumulated after admission is not bounded in the abstract. |
| Lai et al., When Lower Harm Misleads, 2611.22084 (17 Nov 2026) | Audit of concept corrections separating harm from useful gain | Empirical audit in another setting; supports reading harm together with gain, as the cost-ratio metric does. |

## Re-checked since the previous review
Prudent-Banker (2605.23351), Drift2Act (2603.08578), design-based confidence sequences with delayed outcomes (2603.25971), and DISCERN (2609.17560, already in `refs.bib`) remain the nearest neighbours. No new work found in this search that bounds pathwise cumulative harm of a reversible promotion with switching fees under delayed, sampled and missing labels, or proves the in-transit and rollback reserves necessary.

## Novelty-boundary table
| Property | This paper | Nearest alternatives |
|---|---|---|
| Quantity bounded | realised excess loss plus fees against never switching, at every round | expected regret (Prudent-Banker); admission error (DISCERN, BranchCert, SEA); per-update false-promotion rate (CMAS) |
| Form | pathwise, probability at least 1-delta, delta = 0 under full sampling | in expectation or per decision |
| Rollback and switching fees | in the accounting, with a reserve shown necessary | switching costs formulated (CMAS) without a bound |
| Delayed, missing, outcome-dependent labels | covered (O3) | delays handled in expected regret or risk certificates |
| Purchased (sampled) labels | covered with a finite-grid mixture width | selective querying for evaluation (PACE) |
| Lower bounds | reserves necessary; sampling width within a small factor | not given |

## Actions
- Add CMAS (2610.31436) to related work as the closest deployment-setting neighbour, with the empirical-calibration distinction; bib entry to be written from the arXiv record at integration (ledger F7).
- The other five entries stay in this note unless a reviewer asks for broader monitoring work.
- Repeat the search at submission time (ledger I).
