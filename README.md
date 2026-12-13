# A Pathwise Harm Budget for Reversible Model Promotion

A team that wants to replace a deployed model with a challenger must decide when to switch while feedback is delayed, purchased or missing. This work bounds the harm the switch actually causes (excess loss against never switching, plus switching fees). For a chosen budget R and level delta, a shield wrapped around any promotion rule keeps the realised harm below R at every round with probability at least 1 - delta, for every fixed loss sequence and every admissible delay rule. A matching lower bound covers the first promotion. The repository holds the TMLR manuscript, the shield and comparator implementations, the registered simulation, and the 14-stream and 100-stream real-data screens.

**Status.** Manuscript prepared for TMLR.

## Layout

- `paper/`: manuscript sources
- `papers/`: paper records and manuscript
- `src/shiftlab/`: implementation
- `scripts/`: experiment, analysis and audit scripts
- `tests/`: unit and regression tests
- `data/`: small tracked data and reports
- `configs/`: experiment configuration

The manuscript sources are in `paper/f3_tmlr`. The main implementation is `src/shiftlab/paper3/riskbudget`; scripts are under `scripts/paper3/riskbudget`. `papers/paper3_cost_aware_adaptation/` holds the Paper 3 programme record, including the design note for the risk budget (`2026_programme/03F_RISK_BUDGET_DESIGN.md`).

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

Large raw data and most run outputs are not tracked. The exceptions are `outputs/paper3/riskbudget/{real,screen100}` (about 35 MB), which the paper's figures and screen tables read. Rebuild the paper with `paper/f3_tmlr/build.sh`. Provenance records for the cached real streams are described in `data/atlas_v2_losses/README.md`.

## Colab (T4 GPU)

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/nl2992/shiftlab-harm-budget/blob/main/colab/t4_setup.ipynb)

`colab/t4_setup.ipynb` clones the repo, installs it on top of Colab's CUDA torch, runs the tests and copies `outputs/` and the ledgers to Drive. Only `scripts/paper3/joint/train_a4.py` uses the GPU. The other scripts are CPU multiprocessing jobs, and on Colab's 2 vCPUs they run slower than on a laptop: pass `--workers 2` (or `NW=2`).

## Related repositories

The Python package `shiftlab` started as one shared codebase and is now split by paper. Each repository carries the part of it that the paper needs.

## License

MIT. See `LICENSE`.
