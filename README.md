# A Pathwise Harm Budget for Reversible Model Promotion

<p align="center">
  <a href="https://nl2992.github.io/shiftlab-harm-budget/"><img src="docs/sandbox_preview.jpg" alt="The Harm Budget Sandbox: realised harm against the budget R for three existing rules and the shield" width="860"></a>
</p>
<p align="center"><b><a href="https://nl2992.github.io/shiftlab-harm-budget/">▶ Play with the sandbox</a></b> &nbsp;·&nbsp; pick a tape, hover any round, compare six rules against the budget &nbsp;·&nbsp; no install</p>

A team that wants to replace a deployed model with a challenger must decide when to switch while feedback is delayed, purchased or missing. This work bounds the harm the switch actually causes (excess loss against never switching, plus switching fees). For a chosen budget R and level delta, a shield wrapped around any promotion rule keeps the realised harm below R at every round with probability at least 1 - delta, for every fixed loss sequence and every admissible delay rule. A matching lower bound covers the first promotion. The repository holds the TMLR manuscript, the shield and comparator implementations, the registered simulation, and the 14-stream and 100-stream real-data screens.

## Layout

- `src/shiftlab/harmbudget/riskbudget/`: the shield, the selector, the comparators, the simulation harness and the exact coin-path enumeration.
- `scripts/harmbudget/riskbudget/`: one runner and one analysis script per study; the appendix "Reproducibility and compute" names the script for each result.
- `configs/`: frozen arm specifications, seed registry, regime design and the registered protocols (`configs/tmlr_extension/`).
- `study/`: registered protocol documents, run ledger and the result files that the table generators read.
- `src/shiftlab/sandbox/`: the Harm Budget Sandbox, an interactive view of the shield on synthetic tapes (`python -m shiftlab.sandbox serve`; see its README).
- `data/`: cached per-row losses of the model pairs, the inputs of every real-stream run.
- `outputs/`: run outputs read by the figures and screen tables.
- `paper/manuscript/`: manuscript sources. `build.sh` regenerates every table and generated number from the committed results and builds the PDF.

## Try the sandbox

The Harm Budget Sandbox runs the repository's own shield on 11 synthetic tapes (five stress tapes and six simulated scenarios) and compares six rules side by side: three existing ones (the inner rule alone, CUSUM rollback and a naive stop-loss) and the three shield variants (full sampling, paced sampling and the worst-case reserve). Pick a tape, a headroom and a seed, replay the rounds with a plain-language readout, see which rules cross the budget, open the Scoreboard for all 11 tapes with 5 seeds each, and read a step-by-step explanation of the accounting under "How it works".

- **In the browser:** https://nl2992.github.io/shiftlab-harm-budget/ (a standalone page, rebuilt from `main` by `.github/workflows/sandbox-pages.yml`).
- **Locally:** `python -m shiftlab.sandbox serve`, or `python -m shiftlab.sandbox export --out sandbox.html` for a single file that opens without a server. See `src/shiftlab/sandbox/README.md`.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

Python 3.11 or later, CPU only. Raw public datasets are not redistributed; the cached losses in `data/` let every study run without them.

## Reproducing the results

```bash
sh paper/manuscript/build.sh                                  # tables, numbers and PDF from the committed results
python scripts/harmbudget/riskbudget/run_independent_validation.py --workers 8
python scripts/harmbudget/riskbudget/analyze_confirmation.py   # pooled confirmation analysis
```

Other studies follow the same pattern (`run_*.py`, then `analyze_*.py`). `scripts/harmbudget/riskbudget/build_repro_manifest.py` records the hashes of the manuscript, protocols, results and loss caches. `scripts/make_anon_supplement.sh` builds the anonymised code package.

## License

MIT. See `LICENSE`.
