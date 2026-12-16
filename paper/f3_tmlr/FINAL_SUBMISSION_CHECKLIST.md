# Final submission checklist (TMLR, anonymous initial submission)

| Item | Status | Evidence |
|---|---|---|
| Anonymity: author block | Pass | "Anonymous authors / Paper under double-blind review" (TMLR template, review mode) |
| Anonymity: PDF metadata | Pass | `pdfinfo`: empty Author and Title; no name, email or username in `strings main.pdf` |
| Anonymity: supplement | Pass | `dist/anon_supplement.zip` built by `scripts/make_anon_supplement.sh` from the committed tree; scanned for names, email, username, repository owner and home paths: none |
| Supplement size | Pass | 20 MB (limit 100 MB), rebuilt in the freeze pass with the sandbox package; identity scan clean; tree hash in `REPRO_MANIFEST.json` |
| PDF and supplement from the same commit | Pass | built and rebuilt in a fresh clone and virtual environment from the frozen commit `f3ba035` on `final/submission-freeze` (manifest at `211af91`); rebuilt text identical to the committed PDF (see FINAL_SUBMISSION_REPORT.md) |
| Clean compilation | Pass | 0 undefined references, 0 multiply defined labels, all bibliography entries resolved; 71 pages after the January programme (main text ends on page 29; 0 undefined references) |
| Figures present | Pass | all 8 main-text figures and the appendix figures render; checked page by page |
| Tables and macros regenerated | Pass | `build.sh` regenerates `tables/*.tex` from committed results; regeneration changed no number |
| Funding disclosure | Pass | "This work received no specific funding." |
| Competing interests | Pass | "The authors declare no competing interests." |
| Ethics statement | Pass | public datasets only, no human participants |
| Broader impact statement | Pass | rewritten (Section "Broader impact statement") |
| LLM disclosure | **Author action** | placeholder kept at `main.tex` lines 36–37 at the author's request; the authors complete it before upload |
| OpenReview metadata | **Author action** | title, abstract (paste from the PDF), keywords, author OpenReview profiles, and TMLR's conflict and policy declarations are entered by the authors in the submission form |
| Accepted-paper fields (`MM`, `YYYY`, OpenReview URL) | Not applicable | template fields for accepted papers; not required for the anonymous initial submission |
| Tests | Pass | full suite, 534 passed, 0 failures (see FINAL_SUBMISSION_REPORT.md) |

Updated 2026-12-16 for the January programme.

Sandbox: standalone export advertises only embedded options; traces carry the code version (freeze pass).
