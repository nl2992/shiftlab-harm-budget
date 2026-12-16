# Final wrap-up report (2026-12-14)

> Dated record of the December pass. The test count (212 here, 532 now), page count (65 here, 71 now) and main-text length below are superseded by `FINAL_SUBMISSION_REPORT.md`.

Branch `develop/tmlr-8of10`; starting commit `4d5f819`. Nothing was merged into or pushed to `main`.

## Commits in this pass
| Commit | Content |
|---|---|
| a3feca2 | Deterministic natural-delay test fixture and regression test; pooled P1/P2 `ci_note` derived from the computed counts |
| 0dc704f | Exact-coin lemma in the main theory; scope of the probability; Feng et al. (2022); complementary related-work positioning |
| 2841012 | Abstract, introduction, four contributions, constructive results wording, Scope and practical considerations, conclusion, broader impact; protocol notes to the appendix |
| e1aab32 | Figure review and captions (nine figures regenerated) |
| (this and the preceding audit commit) | PRESENTATION_AUDIT.md, FINAL_SUBMISSION_CHECKLIST.md, this report, final PDF |

## Changed files
- Tests: `tests/paper3/riskbudget/test_real_streams.py` (natural-delay fixture, `test_natural_requires_delays_and_keeps_them`), `tests/paper3/riskbudget/test_confirmation_metadata.py` (new).
- Analysis: `scripts/paper3/riskbudget/analyze_confirmation.py` (`group_ci_note`), `scripts/paper3/riskbudget/export_ext_summary.py` (percentage macro `ConfAllPTwoPct`).
- Results: `results/riskbudget/confirmation_summary_pooled4.json` (only the two `ci_note` strings changed: P2 now "4 qualifying pairs from 3 independent source groups", P1 "6 qualifying pairs from 4"; every statistic, threshold and verdict identical, checked by a full JSON diff), `results/riskbudget/ext_summary.json`, `paper/f3_tmlr/tables/ext_numbers.tex` (one added macro).
- Manuscript: `paper/f3_tmlr/main.tex`, `refs.bib`, `main.pdf`.
- Figures: `fig_overview_scene.py`, `fig_pipeline_scene.py`, `fig_violations.py`, `fig_cost_tail.py`, `fig_regime_map.py`, `fig_factorial.py`, `fig_cross_family.py`, `fig_natural_delay.py`, `fig_risk_frontier.py`, with their regenerated PDF/PNG and the caption files `fig_violations.tex`, `fig_cost_tail.tex`, `fig_regime_map.tex`.
- Reports: `PRESENTATION_AUDIT.md`, `FINAL_SUBMISSION_CHECKLIST.md`, `FINAL_WRAPUP_REPORT.md`.

## Technical closure
- CI failure `test_end_to_end[natural]`: the fixture now passes a deterministic, outcome-dependent delay vector (unfavourable rows wait 30 rounds longer; every seventh row stays pending past the episode end) computed from the fixed losses only, so it is fixed before and independently of any query coin. The regression test checks that `natural` requires delays, that other conditions reject them, and that the tape keeps the supplied vector whatever the coin stream. No assertion was weakened.
- Pooled P2 metadata: fixed in the generator, regenerated with the recorded four-wave invocation (written to its own `confirmation_pooled4` output directory), regression test added.

## Test results
`pytest -q` on the full suite: 212 passed in 293.32s (0:04:53). This includes the new natural-delay regression test and the three metadata tests.

## Build results
- `paper/f3_tmlr/build.sh` (with the project virtual environment): tables regenerated with no change to any number; `main.pdf` 65 pages; 0 undefined references, 0 multiply defined labels, 0 overfull boxes; bibliography resolved. Remaining log items are underfull boxes and one hyperref note on the placeholder footnote.
- Supplement: `scripts/make_anon_supplement.sh` (the script lives in `scripts/`, not `paper/f3_tmlr/`) → `dist/anon_supplement.zip`, 19.8 MB, scanned clean of identifying strings and private paths.

## Acceptance criteria
| Area | Result |
|---|---|
| CI | Pass: 0 failing tests locally (see above); the next CI run on the branch will confirm |
| Mathematical claims | Pass: R − 2k bound stated with the rollback-branch and horizon conditions; probability scope stated; coin lemma in the main text; harm guarantee separated from quality certification |
| Numerical integrity | Pass: every number from committed results or generated macros; figure assertions tie annotated counts to data |
| Abstract | Pass: about 205 words, four elements |
| Introduction | Pass: six-part narrative, four contributions |
| Results | Pass: shield first, constructive wording, all estimates and thresholds kept |
| Related work | Pass: Feng et al. (2022) added and verified; complementary positioning |
| Scope | Pass: renamed and condensed; mechanics in the appendix |
| Figures | Pass: nine figures revised and regenerated; checked at print size |
| Conclusion | Pass |
| Disclosure | **Author action**: LLM disclosure left as a placeholder at the author's instruction |
| PDF | Pass: clean build, page-by-page visual check |
| Supplement | Pass: anonymous, 19.8 MB, from the final commit |

## Unresolved author confirmations
1. LLM disclosure text (placeholder at `main.tex` lines 36–37).
2. OpenReview form: author profiles, keywords, conflicts and TMLR policy declarations.
3. Pushing to `main` or uploading the submission: not done; awaiting the authors.

## Readiness
Ready for anonymous TMLR submission once the authors complete the LLM disclosure and the OpenReview form.
