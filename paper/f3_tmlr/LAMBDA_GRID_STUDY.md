# Finite-lambda grid study (ledger A3)

Script: `scripts/paper3/riskbudget/lambda_grid_study.py`. Width D of the sampling mixture (with the pathwise cap) at constant propensity, pi in (0.05, 0.1, 0.2, 0.35, 0.5, 0.75), n in (5, 10, 20, 50, 100, 200, 500, 1000, 2000) sampled rounds, delta in (0.05, 0.1); ratio = candidate width / production width, over 108 scenarios.

Every candidate is a valid width by the same argument as the production grid (a union over m exponential supermartingales, or the exact average for the mixture rows), so the comparison is about size only.

| Candidate | median ratio | best ratio | worst ratio | worst-case improvement (1 - max ratio) |
|---|---|---|---|---|
| union m=3 V{8,64,512} | 0.992 | 0.872 | 1.584 | -58.4% |
| union m=5 production | 1.000 | 1.000 | 1.000 | +0.0% |
| union m=8 V geom 2..4096 | 1.039 | 0.421 | 1.108 | -10.8% |
| union m=3 V{4,64,1024} | 0.939 | 0.899 | 1.188 | -18.8% |
| mixture m=16 (exact avg) | 0.951 | 0.457 | 1.019 | -1.9% |
| mixture m=48 (exact avg) | 0.952 | 0.513 | 1.024 | -2.4% |

Adoption rule: worst-case improvement >= 10%. Candidates meeting it: none.

Decision: keep the production grid. Alternatives change width by a few percent in typical scenarios and some are wider in others; the registered arms and all reported numbers are unchanged.

Note: the exact-mixture option (`mix_m`) already exists in code as a diagnostic and is not used by any registered arm.
