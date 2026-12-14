# Presentation audit (2026-12-14)

Branch `develop/tmlr-8of10`, starting from reviewed commit `4d5f819`. This audit covers the manuscript and the figure review of the finalisation pass. No result, threshold, seed, dataset or registered configuration was changed; every number in the text and figures is read from committed result files or from macros those files generate.

## Manuscript

| Part | Change | Commit |
|---|---|---|
| Theory | Exact-coin mixture lemma (Lemma `lem:coin`) stated in the main theory section beside Lemma `lem:bennett`; proof and settlement accounting stay in Appendix `app:v2`. New paragraph "What the probability covers": the probability is over the shield's query coins, any inner-policy randomisation and any independent delay randomisation; the proof uses only O2 (predictable rate, coin independent of the current loss given the past) and O3 (non-anticipating releases); losses and flags are a fixed sequence. Same paragraph separates the realised-harm guarantee from model-quality certification (Proposition `prop:nocert`). | 0dc704f |
| R − 2k lower bound | Stated with its conditions everywhere it appears: abstract ("lower bounds show these reserves are needed"), introduction and contributions ("when enough of the horizon remains for the rollback branch to bind"), with the rollback and ride-out branches discussed after Proposition `prop:reserves` (unchanged). | 2841012 |
| Related work | Feng, Gossmann, Sahiner and Pirracchio (2022), JAMIA 29(5):841–852, doi:10.1093/jamia/ocab280, verified on the publisher's page: online revision with Type I/II regret guarantees, positioned as complementary (revision supplies the challenger; the shield governs its deployment cost). Conservative bandits, Prudent-Banker, delayed-feedback bandits and confidence-sequence monitoring reworded as complementary positioning. Conformal Policy Control and DISCERN unchanged (already complementary). | 0dc704f |
| Abstract | Rewritten around four elements: problem, pathwise guarantee with necessary reserves, exposure ratio with feedback availability (factorial study), four sequential validation studies and natural delays. About 205 rendered words. | 2841012 |
| Introduction | Six paragraphs in the requested order: deployment problem, why a cumulative realised-harm budget, the accounting mechanism, theory, empirical evidence, practical significance. Comparator shortcomings reduced to one sentence. Four contributions: guarantee; necessary reserves and lower bounds; exposure and feedback operating map; empirical validation. | 2841012 |
| Results | Shield's own result first in Section 6.2. Constructive wording for: calibrated stop-loss (conservative promotion), H5 (refines where pacing adds value; value −0.05 and threshold 0.05 kept), independent dropout (full sampling is the better arm), P4 (presented descriptively; controlled evidence from the regime and factorial studies; Spearman and interval kept), wave 2 (safety and operating-condition evidence in three further families), factorial R² 0.42 → 0.62 (refinement of the operating model). | 2841012, e1aab32 |
| Validation | Eight families for safety; the six gainful pairs in two families (industrial sensing, network intrusion detection) from four source groups; four low-exposure pairs from three groups, median 98 %. Distinction kept in contributions, Scope section and Figure 9 caption. | 2841012, e1aab32 |
| Scope | `\section{Limitations}` renamed "Scope and practical considerations" with six short paragraphs (harm objective, exogenous outcomes, cached paired losses vs end-to-end, natural release times, development vs new-data evidence, label budget and risk level). Provenance and protocol mechanics moved to "Further protocol notes" in Appendix `app:protocols`; no scope qualification removed. | 2841012 |
| Conclusion | Three paragraphs ending on the central practical contribution. | 2841012 |
| Broader impact | Rewritten as complementary to quality, fairness and subgroup, causal, monitoring and governance practice; loss and budget determine the harm controlled; subgroup safeguards by subgroup-defined losses and budgets. | 2841012 |

## Figures (regenerated from their scripts; data unchanged)

| Figure | Script | Change |
|---|---|---|
| 1 Overview | `fig_overview_scene.py` | "still unseen" → "the shield books pending feedback at its worst case"; panel b now shows the share of runs within R = 20 in each arm's worst regime, exactly 1 − exceedance (shield 1 and .999); takeaway "Controlled model promotion: the shield keeps the realised harm inside a pathwise budget". Caption updated (registered 64–99 % range kept). |
| 2 Pipeline | `fig_pipeline_scene.py` | "blocked" → "reserve"; "5 of 14 worse than never" → "savings on 9 of 14" with "all 14 in budget"; stop-loss "conservative calibration; budget kept"; panel 4 titled development screen, legend "S2 met / S1 only / within δ", counts "S1 on 99/100, S2 on 57/100". Assertion added that 9 of 14 matches the data. |
| 3 Budget compliance | `fig_violations.py` | Panel a on a symmetric-log axis linear below .01, so the near-zero regimes are legible; caption states that 1 − rate is the share within budget. Data and appendix figure unchanged. |
| 4 Cost-tail | `fig_cost_tail.py` | "(no budget)" → "(no pathwise guarantee)"; green region kept. |
| 5 Exposure ratio | `fig_regime_map.py` | Endpoint labels "100 % of gain retained" (L = 0) and "0 % of gain retained" (L = 1); caption distinguishes retained from given up. |
| 6 Factorial | `fig_factorial.py` | Panel b titled "operating map (x, η)" with axis labels "exposure ratio x" and "feedback availability η"; all cell values, including negative ones, and the colour scale unchanged. |
| 7 Cross-family | `fig_cross_family.py` | Panel b "budget compliance, all 32 pairs"; legend "no pathwise guarantee"; caption leads with compliance on 32 pairs in 8 families and savings on the 6 gainful pairs in 2 families. |
| 8 Natural delays | `fig_natural_delay.py` | "never return" → "pending at episode end"; caption leads with the shield keeping its budget under real, variable, outcome-dependent release times. |
| 9 Risk frontier | `fig_risk_frontier.py` | Legend "no pathwise guarantee"; clipped points remain drawn at the edge with their values. |

Printed-size check: all main-text figures inspected in the rendered PDF (45 dpi contact sheets of pages 1–32 and full-resolution PNGs of each figure). Smallest annotation text is 6.2 pt (pipeline legend), at the figure's native width. No text collisions after the fixes above (pipeline reserve label and legend spacing, factorial title, regime-map endpoint label).
