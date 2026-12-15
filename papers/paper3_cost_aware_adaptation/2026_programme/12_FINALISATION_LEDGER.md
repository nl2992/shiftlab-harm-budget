# Finalisation ledger (pre-submission audit, 2026-12-15)

Branch `polish/presentation-fixes` (off `main` at 4430997). Work one item per iteration, run `pytest -q`, commit, push to `origin/polish/presentation-fixes`. Never merge to `main` or open a PR without the user. Standing rules of `11_FINAL_PROGRAMME.md` apply: registered numbers are never edited, numerical macros come from scripts, the LLM-disclosure footnote stays a placeholder, claims are framed as evidence and scope.

| ID | Item | Gate | Deps | Status |
|---|---|---|---|---|
| J0 | Commit polish: abstract unit and length, spelling, violations and regime-map figures, figure-check scan (subscripts excluded; eight-vs-nine reconciled) | 5 | tests | done (391 passed; PDF rebuilt, 67 pages) |
| J1 | Claim-scope sweep: necessary/optimal/tight/minimal/unavoidable/matching; Prop 2 condition `R >= min(2k+e, k+n)` and rollback-branch scope; Prop 4 grid restrictions (fixed horizon, constant pi in {.5,.75}, n<=400); R+G drawdown wording in intro, scope, conclusion, claims table | 1 | J0 | done (abstract, intro, contributions, theory paragraph, width section, conclusion and claims table now carry the Prop 2 event/branch condition, the Prop 4 fixed-horizon/constant-propensity/grid scope, and the R+G drawdown sentence; no text change needed to the proofs; text-only edit, tests last run at J0) |
| J2 | Theorem/algorithm correspondence note: map each term of W_t in the settlement lemma to `shield_v2.py` and `bounds_v2.py` lines, check O1-O4 and (L) statements agree between text and code docstrings; write `THEOREM_CODE_CORRESPONDENCE.md` | 1 | J1 | done (`paper/f3_tmlr/THEOREM_CODE_CORRESPONDENCE.md`: term-by-term map, ten points checked, no mismatch) |
| J3 | Held-out qualification: frozen-before-run evidence (protocol commit precedes run commit), 1/h baseline shown next to x, 17% held-out vs 91% factorial in intro and conclusion, family-level clustering statement | 2 | J1 | done (protocol freeze c59fded precedes the run 222b482; 1/h baseline, its lower MAE and the x-only under-prediction at x<.5 now stated beside x; 17% held-out vs 91% factorial in intro, abstract, section 6.4; bootstrap unit stated: (r,d,h) triples within family, not across the 3 families) |
| J4 | Exposure-ratio definition clarity: r as deployed-disagreement rate vs stream-wide proxy on real streams, d fixed/declared/observed, thresholds not theoretical boundaries, challenger-quality (mu) limitation sentence | 2,3 | J3 | done (r and h and d defined; stream-wide-rate proxy and declared delay stated; x is exposure, not challenger quality, with Prop 3 pointer; .5 and 1 are landmarks fixed before the test, not theorem boundaries) |
| J5 | Evidence-type paragraph: guarantee vs zero observed violations vs exact finite verification; real streams are cached paired losses (12 vs 14, reason for the two screened streams, per-stream results); natural-delay sources (two) and limits | 2 | J4 | done (audit found the 12-vs-14 reason, cached-paired-loss scope, two natural-delay sources and four evidence sources already stated; added the three-kinds-of-statement sentence to section 6.1) |
| J6 | Worst-case-reserve answer: script-generated table or sentence giving the shield's saving over the worst-case reserve at identical h, feedback, B, c; stated by regime and pooled; prominent in main text | 2,3 | J5 | done (new main-text paragraph in section 6.1: worst-case reserve vs paced shield at identical h, labels, costs, tapes; all numbers are existing script macros; real streams modest at h=50, larger in factorial study, regime-dependent) |
| J7 | Cost definition paragraph: what J includes (loss, labels, fees) and excludes (training, serving); query price changes cost not the guarantee; larger label budgets are not automatically better | 5 | J6 | done (paragraph 'What the cost J includes' in section 7: included terms, excluded terms, c_q affects cost not the guarantee, label budget not automatically better, ratios are not deployment-cost estimates) |
| J8 | Broader-impact strengthening: misspecified losses, shield is not model-quality evidence, aggregate vs subgroup harm, O1 violations, choice of R, mitigations | 6 | J7 | done (broader-impact statement now covers loss specification, model-quality evidence, aggregate vs subgroup harm, O1 violations, choice of R and delta, each with a mitigation) |
| J9 | Cross-paper overlap matrix: script comparing abstracts, intros, definitions, figure files, tables and result files with `../shiftlab-label-cost`; shared inputs with SHA-256; report in `CROSS_PAPER_OVERLAP.md` (author sign-off stays under Needs author) | 4 | J0 | todo |
| J10 | Main-body length: move secondary tables and protocol detail to the appendix without moving the theorem, central findings or limitations; target well under 33 main pages; rebuild | 5 | J8 | todo |
| J11 | Template placeholders (`YYYY`, `XXXX`, anonymous fields): confirm none is visible in the blind PDF, document which are template fields | 6 | J10 | todo |
| J12 | Optional: gain-rate sensitivity (vary mu independently of x), protocol frozen before the run; accounting conservatism report (peak W/R, H/R, vetoes) | 6.6 | J11 | todo |
| J13 | Final build: `pytest -q`, `build.sh`, supplement script and scan, clean-clone reproduction, regenerate `REPRO_MANIFEST.json` from a clean commit with empty `dirty_files`, update `FINAL_PROGRAMME_REPORT.md` | E | J12 | todo |

## Needs author (skipped by the loop)
LLM disclosure; OpenReview profiles; conflicts; publication history; action-editor suggestions; funding, competing-interest and ethics confirmation; authorship and quota; concurrent-submission check; signed-off originality matrix against the label-cost manuscript; approval by every coauthor; final submit decision.

## Iteration log
- 2026-12-15: J0 done: abstract unit/length, spelling, two decluttered figures, figure-check scan; 391 tests pass.
- 2026-12-15: J1 done: scoped necessity/optimality wording, R+G added to the conclusion.
- 2026-12-15: J2 done: theorem-to-code correspondence note; union-vs-mixture min, look-ahead and ride-out checked against the code; no mismatch.
- 2026-12-15: J3 done: held-out qualification text; two new script macros (HoCalLowObs, HoCalLowPred).
- 2026-12-15: J4 done: exposure-ratio definitions and limits in section 5 and 6.4.
- 2026-12-15: J5 done: evidence-type sentence added; remaining J5 items were already in the text.
- 2026-12-15: J6 done: worst-case-reserve answer in the main text, using existing macros only.
- 2026-12-15: J7 done: cost-definition paragraph in the scope section.
- 2026-12-15: J8 done: broader-impact statement strengthened.
