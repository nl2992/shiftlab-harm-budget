# Final submission report (January 2027 programme, ledger K1 to K22)

The January programme (branch `develop/january-2027`) was merged into `main` as PR #4 (merge commit `50238e2`; GitHub Actions on it: success). The submission freeze continues on branch `final/submission-freeze`, cut from that commit. Updated 2026-12-16 after the freeze pass. This report supersedes the page and test counts in `FINAL_WRAPUP_REPORT.md` and `FINAL_PROGRAMME_REPORT.md`, which describe the December branch and are kept as dated records.

## Manuscript state
| Item | Value |
|---|---|
| PDF | 71 pages, 0 undefined references; main text (introduction to conclusion, funding and broader-impact statements) ends on page 29; references page 30; appendices after |
| Main-text figures | 8 (6 moved to Appendix `app:further`: registered regime study, gain rate, natural delay, risk frontier, evaluation pipeline, cost against tail risk) |
| Tests | `pytest -q`: 534 passed (415 programme and K1 to K11, 119 sandbox) |
| LLM disclosure | placeholder kept; author action |

## What the January programme added, by plan item
| Plan | Ledger | Result | Where |
|---|---|---|---|
| T1 adversarial tapes | K1, K2 | exact and DP breach probabilities on five tape families; gate passed: 9,558 exact cells, largest exact breach probability 0.0019 of its declared delta, no accounting discrepancy, full sampling never above R; a reduced-width control exceeds delta, which shows the sampling width is needed | `ADVERSARIAL_TAPE_REPORT.md`, `EXACT_VERIFICATION_REPORT.md`, appendix table |
| T6 proof-to-code audit | K3 | checklist for two independent author reviewers prepared; sign-off is an author action | `PROOF_AUDIT_CHECKLIST.md` |
| T7 lower-bound scope | K4 | each lower bound stated with its conditions in the abstract, introduction, Section 5 and conclusion | `main.tex` |
| T2 gain rate | K5 to K7 | gain rate and exposure ratio together organise the cost; G1 to G5 hold, G6 not informative on the grid | `GAIN_RATE_REPORT.md`, main-text paragraph, Appendix `app:further` figure |
| T3 accounting | K8 | median gap between the booked bound and realised harm about half the budget for the paced shield; shield arms never above R in 6,480 factorial and 3,200 natural-delay runs per arm | `ACCOUNTING_REPORT.md` |
| T4 utility robustness | K9, K10 | selector beats never switching on every gainful pair at the 1%, 5%, 10% and any-positive thresholds; wave 5 (UNSW-NB15 without time-to-live fields) reported separately and not pooled | `UTILITY_ROBUSTNESS_REPORT.md`, `WAVE5_REPORT.md` |
| T5 reserve comparator | K11 | paced shield ahead of the worst-case reserve by 23 points of retained gain on the gainful cells with x below .5, with a bootstrap interval | `RESERVE_COMPARATOR_REPORT.md` |
| T8 to T10 narrative | K12, K13 | hypothesis renamed as pre-specified; correlation and R^2 stated against thresholds and as in-sample; assumptions paragraph in the introduction | `main.tex` |
| T11 related work | K14 | positioning table; two new records; search repeated, nothing bounds the pathwise cumulative harm of a reversible promotion; full-text reading of the new records left to the authors | `LITERATURE_REVIEW_2026-12-15.md` |
| T12 presentation | K15 | wording consistency fixes | `main.tex` |
| T13 sandbox | K16 to K18 | package, interface and verification; 117 tests; displayed values equal Python on all 11 presets | `src/shiftlab/sandbox/README.md`, `tests/sandbox/` |
| T16 length | K19 | main text from page 34 to page 29 | `main.tex` |

## Registered numbers
No registered number was edited. New results carry new wave or study labels, each with a protocol file committed before its run: `adversarial_tapes_AT1.json`, `gain_rate_GR1.json`, `accounting_AC1.json`, `confirmation_wave5_A5.json`. Numerical macros come from scripts only.

## Scope statements the paper carries
The guarantee is pathwise under O1 to O4. The lower bounds are stated with their conditions. The exposure map and the gain rate are empirical guidance and carry no calibrated-predictor claim. Wave 5 is a sensitivity check on one source. The sandbox is a demonstration of the repository shield on synthetic tapes and says so in its interface.

## Open items, all with the authors
1. Two-author sign-off of the proof-to-code checklist (T6).
2. Originality sign-off and any editor contact (T17).
3. Research-vision statements (T19) and mock interviews (T20).
4. Administrative fields (T21): OpenReview profiles, conflicts, action editors, funding, ethics and competing-interest statements, LLM disclosure, coauthor approvals, concurrent-submission check, fee.
5. The decision to submit, and any merge to `main`.

## Final checks (submission freeze, fresh clone, new virtual environment)
The code and manuscript are frozen at commit `f3ba035` on `final/submission-freeze`. Commit `211af91` adds only the manifest script change (a sandbox version field and a tree hash of the supplement); the commit that carries this report and the checklist changes only those two documents and the manifest.

| Check | Result |
|---|---|
| Install | fresh `git clone`, `python -m venv`, `pip install -e ".[dev]"`: succeeded (Python 3.15.2, macOS arm64) |
| Tests | `pytest -q`: 534 passed in 294.05 s (sandbox tests included) |
| Build | `sh paper/f3_tmlr/build.sh`: 71 pages, 0 undefined references, 0 multiply defined labels; the text of the rebuilt PDF is identical to the committed PDF; table regeneration changed no number |
| Manifest | `REPRO_MANIFEST.json` generated in the clone from a clean tree (`dirty_files` empty) at commit `211af91`, branch `final/submission-freeze`; PDF SHA-256 `06cd19873f14b335...`; 26 protocol files and 16 seed blocks hashed; sandbox code version (source hash and commit) recorded |
| Code package | `scripts/make_anon_supplement.sh` from the committed tree: 20 MB (limit 100 MB), 1053 files, tree SHA-256 `2df5ac7b7e443c3b...`, identity scan clean; viva, OpenReview and 2026-12-15 literature documents excluded; sandbox package and tests included |
| Sandbox | standalone export offers only the presets, seeds and headrooms it embeds (tested); traces record the code version; displayed values equal Python output on all 11 presets (tested) |
| Cross-paper scans | text overlap 0.1% of 6-word shingles, no paragraph pair above 15%; no byte-identical figure, table or result file; shared inputs: the 20 cached loss files recorded in `CROSS_PAPER_OVERLAP.md` |

The previous snapshot (`3781642`, 532 tests) is superseded and is not the submission snapshot.

## Originality refresh for the authors
New records checked on 2026-12-15 (`LITERATURE_REVIEW_2026-12-15.md`): two added to the bibliography and the positioning table; none bounds the realised cumulative harm of a reversible promotion pathwise. The positioning table in the related-work section states the difference on six axes. The originality sign-off and any editor contact stay with the authors.
