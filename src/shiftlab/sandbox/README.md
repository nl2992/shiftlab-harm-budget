# Harm-budget sandbox: backbone

A thin layer over the repository's own implementation. The shield (`shiftlab.harmbudget.riskbudget.shield_v2.RiskBudgetShieldV2`),
the frozen inner rule (Wald with cutoff, `configs/harmbudget/f3_confirmation_arms_v1.json`), the adversarial tapes
(`riskbudget.adversarial_tapes.build_tape`), the regime simulator (`harmbudget.simulation.generate_tape`) and the simulation loop
(`harmbudget.simulation.run_policy`) are imported, not copied. The sandbox adds presets, a run configuration, a probe that records the
shield's state after each round without changing a decision, and a trace format.

## Run

```bash
python -m shiftlab.sandbox list
python -m shiftlab.sandbox run --preset stress/B_delayed_reversal --method paced --seed 1 --out trace.json --csv trace.csv
python -m shiftlab.sandbox reproduce trace.json     # re-runs the stored configuration and compares digests
```

CPU only; a run takes well under a second. The interface is preset-driven: it runs the 11 presets at headroom 6, 14 or 24 and seeds 1 to 5, and does not accept uploaded tapes or free editing of every parameter. In Python: `from shiftlab.sandbox import RunConfig, run; trace = run(RunConfig("scenario/late_benefit", "reserve"))`.

## Methods

| name | what it is |
|---|---|
| `unconstrained` | the inner promotion rule alone, no budget |
| `full` | the shield with every exposed round queried (no sampling width; the guarantee is deterministic) |
| `paced` | the paced shield with sampled labels and the settlement check (guarantee with probability at least 1 - delta) |
| `reserve` | the worst-case reserve: every unqueried exposed round booked at one unit and never credited (deterministic guarantee) |
| `cusum` | the paper's CUSUM-rollback comparator (h = 4) around the same inner rule: it rolls back when returned labels turn bad; no pathwise guarantee |
| `stoploss` | the paper's naive stop-loss comparator at the same R: resolved harm and fees only, no reserve for labels in transit; no pathwise guarantee |

`full` uses the v2 class with `pi_min = 1`; a test checks that its decisions equal those of the frozen v1 full-sampling arm on every stress tape.

## Presets (11)

Five stress tapes from protocol AT1 (`stress/A_all_harm`, `B_delayed_reversal`, `C_alternating`, `D_late_deterioration`, `E_sparse_bursts`;
T = 120, d = 10, label budget T/5) and six simulated scenarios (`scenario/persistent_benefit`, `harmful_challenger`,
`benefit_then_reversal`, `late_benefit`, `adverse_dropout`, `independent_dropout`; T = 800, d = 25, r = .25, label budget 0.4 r T = 80,
k = 5, c_q = .05). Headroom h defaults to 14 (R = 2k + h = 24).

## Trace schema `sandbox_trace_v1`

JSON with `config`, `meta`, `summary`, `scope`, `digest`, `reproduce`, `columns`, `rows`; CSV with the same columns. Column definitions are in
`trace.py`. `W` is the shield's booked bound on harm: `Hb + k` in ordinary deployment (the rollback fee is reserved) and `Hb` alone once the controller is in ride-out, where the rollback reserve is released; the persistent `riding` column marks ride-out rounds; the trace has `R - W` as `remaining`.

## Scope

The guarantee holds under the observation model O1 to O4 of the paper. The tapes are synthetic; no preset is evidence about a real
deployment. A stress tape is chosen to exercise a mechanism (delayed reversal, lost harmful labels), not to be representative.

## Standalone page and provenance

`python -m shiftlab.sandbox export --out sandbox.html [--preset NAME ...] [--seed N ...]` writes one self-contained page with the traces embedded (default: all presets, seeds 1 to 3; the page offers only what it embeds). Every trace carries `meta.code_version`: a hash of the sandbox package and the repository modules it calls (`source_sha256`, valid in any copy of the code) and, when run from a git checkout, the commit (`+dirty` if the sources differ from it). The page prints both under the plots. The version is not part of the trace digest.
