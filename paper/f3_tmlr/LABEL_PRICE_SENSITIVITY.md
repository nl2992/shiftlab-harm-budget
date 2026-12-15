# Label price x label budget sensitivity (ledger E1, protocol LP1)


## Findings (computed)

- Safety: 0 runs over R in 24,300 shield runs; the budget holds at every label price and label budget because neither enters the guarantee.
- At the registered price c_q = .05 and B = 120, the pooled cost ratio to never switching is 0.789 (paced) and 0.827 (full sampling) at h = 50, and 0.908 and 0.891 at h = 14.
- Label price: at h = 50 the paced arm stays cheaper than full sampling at every price in the grid. At h = 14 full sampling is cheaper at low prices and paced overtakes it near c_q = 0.38 (B = 60), 0.63 (B = 120) and 0.30 (B = 200).
- Label share of the paced arm's cost rises from 0.3% at c_q = .01 to 14.5% at c_q = .50 (h = 50, B = 120): at the registered price labels are a small part of J, and the choice between arms is driven by deployment cost.
- Label budget: a larger B lowers every shield arm's cost ratio at h = 50 (paced 0.859 at B = 60, 0.789 at B = 120, 0.734 at B = 200).
- Very expensive labels (c_q = .50, ten times the registered price) at h = 14 take all three shield arms to about the cost of never switching (ratio 1.00 to 1.05), the region where the saving over never switching is used up by label spending and fees; at h = 50 all shield arms remain below never switching.

Protocol `configs/tmlr_extension/label_price_LP1.json`, frozen before the run (commit `9edfbfb`). 54 held-out cells (three families, clean feedback) x 50 seeds, five arms, B in {60, 120, 200}; prices other than c_q = .05 are exact re-pricings, J(c) = J(.05) + (c - .05) n_queries, verified in the simulator at c = .01 and .50 before the run. The harm budget R = 2k + h is separate from the economic objective: c_q and B change cost accounting and the paced query allowance, not the budget.

Cost ratio = pooled sum of J over cells and seeds divided by that of never switching (below 1 is cheaper than never switching). Descriptive of this simulator.

## h = 14 (R = 24), all three families pooled

| B | c_q | full sampling | paced | worst-case reserve | unconstrained Wald | paced - full | label share of paced J |
|---|---|---|---|---|---|---|---|
| 60 | 0.01 | 0.941 | 0.949 | 0.974 | 0.695 | +0.007 | 0.1% |
| 60 | 0.05 | 0.947 | 0.954 | 0.979 | 0.699 | +0.007 | 0.7% |
| 60 | 0.10 | 0.954 | 0.960 | 0.984 | 0.705 | +0.006 | 1.3% |
| 60 | 0.25 | 0.976 | 0.979 | 1.001 | 0.721 | +0.003 | 3.2% |
| 60 | 0.50 | 1.013 | 1.011 | 1.030 | 0.748 | -0.002 | 6.3% |
| 120 | 0.01 | 0.881 | 0.900 | 0.942 | 0.688 | +0.019 | 0.2% |
| 120 | 0.05 | 0.891 | 0.908 | 0.950 | 0.696 | +0.018 | 1.2% |
| 120 | 0.10 | 0.903 | 0.919 | 0.960 | 0.705 | +0.016 | 2.4% |
| 120 | 0.25 | 0.940 | 0.952 | 0.989 | 0.734 | +0.012 | 5.7% |
| 120 | 0.50 | 1.002 | 1.006 | 1.039 | 0.782 | +0.004 | 10.8% |
| 200 | 0.01 | 0.837 | 0.847 | 0.900 | 0.685 | +0.010 | 0.4% |
| 200 | 0.05 | 0.852 | 0.860 | 0.912 | 0.696 | +0.008 | 1.9% |
| 200 | 0.10 | 0.870 | 0.876 | 0.927 | 0.710 | +0.007 | 3.8% |
| 200 | 0.25 | 0.924 | 0.926 | 0.973 | 0.752 | +0.002 | 8.9% |
| 200 | 0.50 | 1.015 | 1.009 | 1.050 | 0.822 | -0.006 | 16.4% |

## h = 50 (R = 60), all three families pooled

| B | c_q | full sampling | paced | worst-case reserve | unconstrained Wald | paced - full | label share of paced J |
|---|---|---|---|---|---|---|---|
| 60 | 0.01 | 0.885 | 0.853 | 0.896 | 0.695 | -0.032 | 0.2% |
| 60 | 0.05 | 0.891 | 0.859 | 0.902 | 0.699 | -0.032 | 0.9% |
| 60 | 0.10 | 0.899 | 0.867 | 0.910 | 0.705 | -0.032 | 1.8% |
| 60 | 0.25 | 0.922 | 0.890 | 0.933 | 0.721 | -0.032 | 4.3% |
| 60 | 0.50 | 0.961 | 0.928 | 0.970 | 0.749 | -0.033 | 8.3% |
| 120 | 0.01 | 0.816 | 0.778 | 0.854 | 0.687 | -0.038 | 0.3% |
| 120 | 0.05 | 0.827 | 0.789 | 0.864 | 0.695 | -0.038 | 1.7% |
| 120 | 0.10 | 0.840 | 0.802 | 0.876 | 0.705 | -0.038 | 3.3% |
| 120 | 0.25 | 0.881 | 0.841 | 0.912 | 0.734 | -0.039 | 7.8% |
| 120 | 0.50 | 0.948 | 0.907 | 0.972 | 0.782 | -0.041 | 14.5% |
| 200 | 0.01 | 0.760 | 0.719 | 0.821 | 0.685 | -0.041 | 0.5% |
| 200 | 0.05 | 0.776 | 0.734 | 0.835 | 0.696 | -0.042 | 2.6% |
| 200 | 0.10 | 0.796 | 0.753 | 0.852 | 0.710 | -0.042 | 5.1% |
| 200 | 0.25 | 0.856 | 0.811 | 0.904 | 0.752 | -0.045 | 11.8% |
| 200 | 0.50 | 0.955 | 0.907 | 0.990 | 0.823 | -0.048 | 21.2% |

## Crossover price between paced and full sampling

Pooled over all cells, J_paced - J_full is linear in c_q; the price at which it changes sign is shown (blank: no sign change in [0, 10]).

| h | B | J_paced - J_full at c=.05 (per run) | queries saved by pacing (per run) | crossover c_q |
|---|---|---|---|---|
| 14 | 60 | +2.43 | 7.4 | 0.379 |
| 14 | 120 | +6.45 | 11.1 | 0.631 |
| 14 | 200 | +3.00 | 11.8 | 0.305 |
| 50 | 60 | -11.57 | 0.9 |  |
| 50 | 120 | -13.81 | 2.7 |  |
| 50 | 200 | -15.15 | 5.3 |  |

## Where the cost goes (h = 50, B = 120, c_q = .05; share of J, pooled)

| arm | deployment | switching | labels |
|---|---|---|---|
| full sampling | 95.9% | 2.5% | 1.6% |
| paced | 95.1% | 3.2% | 1.7% |
| worst-case reserve | 95.5% | 3.1% | 1.4% |
| unconstrained Wald | 96.6% | 2.0% | 1.4% |

## Share of cells where the arm costs less than never switching (cell means), and safety

| h | B | c_q | full | paced | reserve | runs over R (full / paced / reserve) |
|---|---|---|---|---|---|---|
| 14 | 60 | 0.01 | 85% | 78% | 74% | 0 / 0 / 0 |
| 14 | 60 | 0.25 | 85% | 70% | 59% | 0 / 0 / 0 |
| 14 | 60 | 0.50 | 41% | 33% | 4% | 0 / 0 / 0 |
| 14 | 120 | 0.01 | 89% | 81% | 81% | 0 / 0 / 0 |
| 14 | 120 | 0.25 | 85% | 74% | 59% | 0 / 0 / 0 |
| 14 | 120 | 0.50 | 44% | 37% | 19% | 0 / 0 / 0 |
| 14 | 200 | 0.01 | 89% | 81% | 81% | 0 / 0 / 0 |
| 14 | 200 | 0.25 | 85% | 81% | 74% | 0 / 0 / 0 |
| 14 | 200 | 0.50 | 41% | 33% | 26% | 0 / 0 / 0 |
| 50 | 60 | 0.01 | 100% | 96% | 96% | 0 / 0 / 0 |
| 50 | 60 | 0.25 | 100% | 96% | 96% | 0 / 0 / 0 |
| 50 | 60 | 0.50 | 67% | 63% | 59% | 0 / 0 / 0 |
| 50 | 120 | 0.01 | 100% | 96% | 96% | 0 / 0 / 0 |
| 50 | 120 | 0.25 | 100% | 96% | 96% | 0 / 0 / 0 |
| 50 | 120 | 0.50 | 67% | 63% | 59% | 0 / 0 / 0 |
| 50 | 200 | 0.01 | 100% | 100% | 96% | 0 / 0 / 0 |
| 50 | 200 | 0.25 | 100% | 96% | 96% | 0 / 0 / 0 |
| 50 | 200 | 0.50 | 52% | 59% | 52% | 0 / 0 / 0 |

Runs with sup H above R for the three shield arms, all cells, B and h: 0 of 24300. Safety does not depend on c_q (same runs, same queries).
