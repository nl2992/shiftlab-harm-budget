# Final programme report (ledger I, 2026-12-14)

Branch `develop/tmlr-8of10`. All ledger items outside "Needs author" are done.

## Final checks
| Check | Result |
|---|---|
| Clean-checkout build | `git clone` of the branch then `sh paper/f3_tmlr/build.sh`: 68 pages, 0 undefined references, extracted text identical to the committed PDF |
| Tests | `pytest -q`: 391 passed in 756.79 s (full suite, branch polish/presentation-fixes) |
| Supplement | `dist/anon_supplement.zip` built by `scripts/make_anon_supplement.sh`, 19 MB (limit 100 MB), identity scan clean; internal reviews, cross-paper overlap note and the new literature note are excluded |
| PDF anonymity | empty Title, Author, Subject and Keywords; no name, email, username or home path in the text or strings of `main.pdf` |
| Main-body length | main text to page 31 (including funding, ethics and broader-impact statements), references pages 32-35, appendices pages 36-68 |
| Manifest | `REPRO_MANIFEST.json` (commit, PDF and source hashes, 20 protocol hashes, seed blocks, 171 loss-cache hashes) |

## What the programme added
Theorem audit with a settlement-bound lemma (A1), lambda-grid study with no change adopted (A3), anytime lower-bound notes without a new theorem (A2), held-out exposure-map validation rated "partial" (B1), natural-delay controls (C1/C2), exact enumeration, exact dynamic programme and property tests (D1/D2), label-price and label-budget sensitivity (E1), manuscript updates (F1-F7), three independent reviews with fixes (G), figure, table and reproducibility checks (H1-H3).

## For the authors to decide
- LLM disclosure footnote (left as the placeholder), OpenReview metadata, conflicts, publication history, action-editor suggestions, funding and ethics statements, concurrent-submission check, and confirmation that no figure, table or passage is shared with the label-cost manuscript (the two papers share 20 cached loss streams, see `CROSS_PAPER_OVERLAP.md`).
- Main-body length (31 pages after moving wave and screen details to the appendix): check TMLR's current length guidance and decide what moves to the appendix.
- Figure text: by an approximate scan, eight figures have annotation text between 4.9 and 6.0 pt (`FIGURE_CHECKS.md`).
- Review items not acted on: a cost-side theory for the exposure ratio and a new adversarial-tape experiment (`reviews/REVIEW_RESPONSE.md`).
- Merge to `main` and any pull request.

## January 2027 addendum
The January programme (ledger K1 to K22, branch `develop/january-2027`) is summarised in `FINAL_SUBMISSION_REPORT.md`: 71 PDF pages with the main text ending on page 29, 532 tests, and the manifest to be regenerated in K22. The figures in the table above describe the December state.
