# A Pathwise Harm Budget for Reversible Model Promotion

<p align="center">
  <a href="https://nl2992.github.io/shiftlab-harm-budget/"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/sandbox_run-dark.jpg">
    <img src="docs/sandbox_run-light.jpg" alt="The Harm Budget Sandbox: realised harm against the budget R for three existing rules and the shield" width="860">
  </picture></a>
</p>
<p align="center"><b><a href="https://nl2992.github.io/shiftlab-harm-budget/">▶ Play with the sandbox</a></b> &nbsp;·&nbsp; pick a tape, hover any round, compare six rules against the budget &nbsp;·&nbsp; no install</p>

<p align="center">
  <a href="https://nl2992.github.io/shiftlab-harm-budget/"><img alt="sandbox" src="https://img.shields.io/badge/sandbox-live-2ea44f"></a>
  <img alt="python" src="https://img.shields.io/badge/python-3.11%2B-blue">
  <img alt="tests" src="https://img.shields.io/badge/tests-226%20passing-2ea44f">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-lightgrey">
</p>

Companion code for the TMLR submission *A Pathwise Harm Budget for Reversible Model Promotion under Delayed, Missing and Scarce Feedback*.

## In plain words

Think of a fund manager who is allowed to swap a proven benchmark holding for a new strategy.

- The strategy might beat the benchmark, but nobody knows yet. **Its true performance is only confirmed late**: some positions have not settled, and only some of them get a full audit.
- Switching has a price: trading costs on the way in and on the way out. Those are the **fees**.
- The mandate sets a **loss limit**: the strategy may trail the benchmark by at most a fixed amount, counting costs, at any point in time. That is the harm budget.

A risk desk makes this limit hold. Before each trading day it adds up what the strategy has cost relative to the benchmark so far, **marks every unsettled position at its worst case**, reserves the cost of unwinding, and approves the position only if the total stays inside the limit. As confirmations arrive, the worst-case marks shrink and the limit frees up, so a strategy that is working earns more room and one that is not is unwound before the limit is reached.

That desk is the **shield**. It does not pick strategies; the manager's own rule still does that. It guarantees that however the confirmations turn out, the swap never costs more than the loss limit.

| In the story | In the paper |
|---|---|
| benchmark holding / new strategy | deployed model / challenger |
| late, partial settlement and audits | delayed and missing labels (some bought, some lost) |
| trading costs in and out | switching fee k and a rollback reserve |
| shortfall versus the benchmark so far | resolved harm |
| unsettled positions, marked at worst case | pending feedback in transit |
| the loss limit | harm budget R = 2k + h |
| the risk desk | the shield (`W_t ≤ R` before every round) |

## The idea

A team that wants to replace a deployed model with a challenger must decide when to switch while feedback is delayed, purchased or missing. The switch is reversible, but every promotion and rollback costs a fee, and while the challenger is live its mistakes pile up before any label can show them.

This work puts a **budget R on that harm** (excess loss against never switching, plus fees). A **shield** wrapped around *any* promotion rule checks one inequality before each deployed round and keeps realised harm below R at every round, with probability at least 1 − δ (deterministically under full sampling).

<p align="center"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/fig_overview-dark.png">
    <img src="docs/fig_overview-light.png" alt="Overview: labels in transit are booked at their worst case; the shield deploys only if the total W_t stays within the budget R" width="900">
  </picture></p>

*Left:* the shield books fees, a rollback reserve, resolved harm, harm still in transit (at its worst case), the current round and a sampling width. It deploys only if the total stays within R. *Right:* at the same budget, the paced shield keeps most of the benefit that a deterministic worst-case reserve gives away.

| Rule | Guarantee on realised harm |
|---|---|
| Full sampling | deterministic: harm never exceeds R |
| Worst-case reserve | deterministic: harm never exceeds R |
| Paced sampling | probability at least 1 − δ (δ = 0.05) |
| Inner rule alone, CUSUM rollback, stop-loss | none |

R = 2k + h for fee k and headroom h. The guarantee holds under exogenous outcomes, bounded losses and non-anticipating feedback.

## Results at a glance

**The shield keeps its budget and pays for itself where switching is worthwhile.** On 32 new stream-pairs across 8 application families no shield variant exceeded its budget, while Wald with cutoff, stop-loss and calibrated CUSUM rollback went over it between 1,670 and 7,927 times across the six registered cells. Savings against never switching sit on the pairs where the challenger is genuinely better.

<p align="center"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/fig_cross_family-dark.png">
    <img src="docs/fig_cross_family-light.png" alt="Cost relative to never switching for each stream-pair, and budget compliance per method" width="900">
  </picture></p>

**How much benefit survives depends on exposure.** In the factorial study (100 seeds per cell) the paced shield keeps a median 91% of Wald's gain on cells where the exposure ratio x = rd/h is below one half, and the share falls as feedback becomes scarcer or delays longer.

<p align="center"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/fig_factorial-dark.png">
    <img src="docs/fig_factorial-light.png" alt="Share of the unconstrained rule's gain kept by the shield, by exposure ratio, feedback availability and mechanism" width="900">
  </picture></p>

## Where it applies

The same pattern shows up wherever a team swaps a live model for a better one and the truth arrives late:

- **Fraud and intrusion detection:** labels come from investigations that take days. The paper's real-data screens include three network-security benchmarks (CTU-13, UNSW-NB15, CIC-IDS2017); on UNSW-NB15 and CIC-IDS2017 the shield cut cost against never switching on the pair with a better challenger.
- **Industrial sensing and predictive maintenance:** a failure shows up long after the model's call. Steel and metro-compressor streams are among the paper's gainful pairs.
- **Text, transport and civic services:** retrained classifiers and forecasters in these families kept their budgets throughout.
- **Natural fits beyond the studied streams:** credit decisions, content moderation, clinical decision support and recommender rollouts, anywhere a rollback is possible and outcomes mature slowly.

What the budget means in practice: a rollout owner can state the most the switch is allowed to cost *before* it starts, get a check that holds along the whole path rather than only at the end, and still keep most of the benefit when the challenger is good. It complements the tools teams already use. Tests and change detectors judge whether the challenger is better; the budget bounds what trying it costs while that question is open.

## Why existing work leaves a gap

Neighbouring literature answers nearby questions, and each leaves one piece of this problem open. The paper's related-work section and positioning table place the harm budget next to them:

| Line of work | What it controls | What the harm budget adds |
|---|---|---|
| Staged rollouts, canaries, always-valid A/B tests | false alarms and type I error while an effect is tested | a bound on the *cost* of the rollout itself, fees and rollback included |
| Safe policy improvement, high-confidence off-policy evaluation | a one-shot lower bound on a new policy *before* deployment | protection *during* deployment, with rollback and feedback still pending |
| Conservative and safe bandits | reward against a baseline, with immediate feedback | delayed, sampled and missing labels, and a switching fee |
| Risk monitoring and drift controllers (for example Drift2Act) | current risk per window, with an alarm | cumulative harm along the whole path, as a budget that can be spent and refunded |
| Challenger-switching and model-selection analyses | regret against an oracle, or label-efficient selection | a budget on realised harm, not regret |

The harm budget is, among the works the paper compares against, the one that bounds the **realised cumulative excess loss of a reversible promotion at every round**, with fees, a rollback reserve and delayed or missing purchased labels, together with a lower bound on the reserve it needs.

Part of the reason is that delayed feedback makes the more natural target out of reach. The paper proves that no rule can certify that a switch will *pay back* without restricting the future: two worlds can agree on every label seen so far while the challenger keeps winning in one and turns bad in the other. Bounding the harm actually incurred needs no such assumption, so the budget is the guarantee that delayed feedback leaves available. See the related-work section and the "Why not certify payback?" appendix in `paper/manuscript/main.tex`.

## Try the sandbox

The Harm Budget Sandbox runs this repository's own shield on 11 synthetic tapes (five stress tapes and six simulated scenarios) and sets it beside three rules people use today: the inner rule alone, CUSUM rollback and stop-loss. Over 165 runs per rule (11 tapes × 5 seeds × 3 headrooms) the three shield variants stayed within R every time; the other three rules crossed it in 112 to 116 runs. Those counts are measurements on synthetic tapes; the guarantees are in the table above.

<p align="center"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/sandbox_scoreboard-dark.jpg">
    <img src="docs/sandbox_scoreboard-light.jpg" alt="Sandbox scoreboard: runs within budget per rule, and peak harm by tape" width="860">
  </picture></p>

- **In the browser:** https://nl2992.github.io/shiftlab-harm-budget/ (a standalone page, rebuilt from `main` by `.github/workflows/sandbox-pages.yml`).
- **Locally:** `python -m shiftlab.sandbox serve`, or `python -m shiftlab.sandbox export --out sandbox.html` for a single file that opens without a server. See [`src/shiftlab/sandbox/README.md`](src/shiftlab/sandbox/README.md).

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
pytest -q        # 226 tests, about 10 seconds
```

Python 3.11 or later, CPU only. Raw public datasets are not redistributed; the cached losses in `data/` let every study run without them.

## Reproducing the results

```bash
sh paper/manuscript/build.sh                                   # tables, numbers and PDF from the committed results
python scripts/harmbudget/riskbudget/run_independent_validation.py --workers 8
python scripts/harmbudget/riskbudget/analyze_confirmation.py   # pooled confirmation analysis
python scripts/harmbudget/riskbudget/exact_verification_report.py   # exact coin-path check of the guarantee
```

Other studies follow the same pattern (`run_*.py`, then `analyze_*.py`). The appendix "Reproducibility and compute" names the script behind each result. `scripts/harmbudget/riskbudget/build_repro_manifest.py` records the hashes of the manuscript, protocols, results and loss caches, and `scripts/make_anon_supplement.sh` packs a self-contained supplement.

## Repository map

| Path | What is in it |
|---|---|
| [`src/shiftlab/harmbudget/riskbudget/`](src/shiftlab/harmbudget/riskbudget) | the shield, selector, comparators, simulation harness and the exact coin-path enumeration |
| [`src/shiftlab/sandbox/`](src/shiftlab/sandbox) | the interactive sandbox (engine, server, single-file UI) |
| [`scripts/harmbudget/riskbudget/`](scripts/harmbudget/riskbudget) | one runner and one analysis script per study, plus the table audits |
| [`configs/`](configs) | frozen arm specifications, seed registry, regime design and registered protocols |
| [`study/`](study) | protocol documents, run ledger and the result files the table generators read |
| [`data/`](data) | cached per-row losses of the model pairs, the inputs of every real-stream run |
| [`outputs/`](outputs) | run outputs read by the figures and screen tables |
| [`paper/manuscript/`](paper/manuscript) | manuscript sources; `build.sh` regenerates every table and number, then builds the PDF |
| [`tests/`](tests) | unit, property and reproducibility tests, including the mutation checks of the exact verifier |
| [`docs/`](docs) | images used in this README |

## License

MIT. See [`LICENSE`](LICENSE).
