#!/bin/sh
# Build the anonymised code supplement for the TMLR submission from the committed tree (HEAD).
# Output: dist/anon_supplement.zip (dist/ is gitignored). Fails if any identifying string remains.
#   sh scripts/make_anon_supplement.sh
set -eu
cd "$(dirname "$0")/.."
OUT=dist/anon_supplement
rm -rf "$OUT" dist/anon_supplement.zip
mkdir -p "$OUT"
P=papers/paper3_cost_aware_adaptation/2026_programme
git archive HEAD src tests scripts configs data outputs pyproject.toml "$P" paper/f3_tmlr | tar -x -C "$OUT"

# Internal notes and files not needed to reproduce the paper
rm -rf "$OUT/paper/f3_tmlr/main.pdf" "$OUT/paper/f3_tmlr/REPRO_MANIFEST.json" "$OUT/paper/f3_tmlr/LICENSE" "$OUT/scripts/make_anon_supplement.sh"
find "$OUT/paper/f3_tmlr" -maxdepth 1 \( -name '*.aux' -o -name '*.log' -o -name '*.blg' -o -name '*.fls' -o -name '*.fdb_latexmk' -o -name '*.out' \) -delete

# Programme folder: keep only protocols, registrations, theory notes, ledger and results (not planning notes)
KEEP="ledger results 02_DATASET_INVENTORY.csv 03F_RISK_BUDGET_DESIGN.md 03F_V3_SELECTION.md 04F_F3_CONFIRMATION_REGISTRATION.md 04_BASELINE_FIDELITY_REGISTRY.md 04_EXPERIMENT_PROTOCOL.md 05F_F3_REAL_STREAM_PROTOCOL.md 05G_F3_REAL_SCREEN100_PROTOCOL.md 05H_F3_PENDING_ESTIMATE_PROTOCOL.md 06_PROOF_AUDIT_B.md 06_THEOREM_LEDGER.md 07_STAGE6_THEORY_NOTE.md 07_TMLR_EXTENSION_PROGRESS.md"
for f in "$OUT/$P"/*; do b=$(basename "$f"); case " $KEEP " in *" $b "*) ;; *) rm -rf "$f";; esac; done
rm -f "$OUT"/papers/paper3_cost_aware_adaptation/*.md 2>/dev/null || true
# Mentions of the authors' other codebases
sed -i.bak 's#(paper1-eqsdp-foundation@[0-9a-f]*)#(an earlier codebase of the authors, withheld for review)#' "$OUT/$P/04_BASELINE_FIDELITY_REGISTRY.md"
sed -i.bak 's#in the `shiftlab-b3-plus-icml` session working directory#in an earlier working directory#' "$OUT/data/atlas_v2_losses/README.md"
sed -i.bak 's#research/paper1-eqsdp-foundation-[0-9-]*@[0-9a-f]*#an earlier codebase of the authors (withheld for review)#' "$OUT/src/shiftlab/paper3/baselines.py"
find "$OUT" -name '*.bak' -delete

# Absolute paths in the traceback fields of the build log of unbuildable streams
for f in "$OUT"/data/confirmation_losses*/stats.json; do
  sed -i.bak "s#$(pwd)#<repo>#g; s#/Users/[^/\"]*#<home>#g; s#[A-Za-z]*/Desktop/Research/ICML/repos/shiftlab-harm-budget#<repo>#g; s#Desktop/Research/ICML/repos#<repos>#g" "$f" && rm "$f.bak"
done
# repository-name prefixes in the candidate-overlap record
sed -i.bak 's#shiftlab-harm-budget:#repo:#g' "$OUT/configs/tmlr_extension/candidate_overlap.json" && rm "$OUT/configs/tmlr_extension/candidate_overlap.json.bak"

cat > "$OUT/LICENSE" <<'EOF'
MIT License (anonymised for review; the copyright holder is withheld).

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and
to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of
the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
IN THE SOFTWARE.
EOF

cat > "$OUT/README.md" <<'EOF'
# Supplement: A Pathwise Harm Budget for Reversible Model Promotion

Anonymised code and data for the TMLR submission. CPU only; Python >= 3.11.

## Setup
    python -m venv .venv && . .venv/bin/activate
    pip install -e ".[test]"

## Verification
    python -m pytest -q                                              # property, exact-enumeration, sandbox and reproducibility tests
    python scripts/paper3/riskbudget/exact_verification_report.py    # 6,300 configurations, 7,650 coin paths; runs the tests it reports
    python scripts/paper3/riskbudget/reproduce_reserve_intervals.py  # paired reserve comparison (23 points; grouped interval 7 to 38)
`sandbox.html` is a standalone page of the interactive sandbox (no server needed). `MANIFEST.json` lists the sha256 of the protocols, macro files and result summaries and a tree hash of this folder that excludes `MANIFEST.json` itself.

## Layout
- `src/shiftlab/paper3/riskbudget/`: the shield, the selector, the comparators and the simulation harness.
- `scripts/paper3/riskbudget/`: runners and analysis scripts (the paper's Appendix "Reproducibility and compute" names the script for each result).
- `configs/`: frozen arm specifications, seed registry, regime design, calibrated comparators, and (`configs/tmlr_extension/`) the frozen method, the confirmation protocol and its amendment A1.
- `papers/paper3_cost_aware_adaptation/2026_programme/`: protocols, run ledger (`ledger/`), result files read by the table generators (`results/`), and the progress log with every registered decision and its sha256.
- `data/*_losses/`: cached per-row 0/1 losses of the model pairs (the inputs of every real-stream run). `data/confirmation_losses*/stats.json` describe each confirmation stream-pair; absolute paths in their traceback fields are replaced by `<repo>` / `<home>` (this changes their sha256 from the ones in the progress log; nothing else differs).
- `tests/`: automated tests (accounting invariants, exact enumeration, mutation tests, sandbox, reproducibility).
- `src/shiftlab/sandbox/`: an interactive sandbox over the same shield (`python -m shiftlab.sandbox serve`); see its README. Synthetic tapes, CPU only.
- `outputs/`: run outputs read by the figures and screen tables.
- `paper/f3_tmlr/`: LaTeX sources; `build.sh` regenerates the tables (`make_*.py`) and the `*_macros.tex` files from the run outputs in `outputs/` and builds the PDF; if an input file of a macro script is absent it reports the file as frozen and uses the committed one. The figure PDFs are frozen (generators in `paper/f3_tmlr/figures/`, rerun with `REGEN_FIGS=1`).

## Reproducing
- Tables and numbers of the paper from the committed results: `sh paper/f3_tmlr/build.sh`.
- Independent confirmation (the registered confirmation): `python scripts/paper3/riskbudget/build_confirmation.py` (needs the raw public files below), then `run_independent_validation.py --workers N` and `analyze_confirmation.py`. The cached losses in `data/confirmation_losses/` let you skip the build step.
- Other studies: see the paper's appendix for the script of each table.

## Public datasets (raw files are not redistributed)
Confirmation streams (place under `data/raw/confirmation/<source>/`):
- Steel industry energy consumption, UCI id 851.
- MetroPT-3 air compressor, UCI id 791.
- CTU-13 botnet captures 42, 50, 51 (`*.binetflow`, detailed bidirectional flow labels), Stratosphere Lab.
- Amazon Reviews 2023 (McAuley lab): All_Beauty, Gift_Cards, Magazine_Subscriptions review files.
- NYC TLC yellow taxi trip records, 2024-01 to 2024-03 (parquet).
First extension (place under `data/raw/confirmation_w2/<source>/`; files and queries in `configs/tmlr_extension/confirmation_wave2_A2.json`):
- Hotel booking demand (Antonio, Almeida and Nunes, Data in Brief 2019, CC BY 4.0), `hotels.csv` from the TidyTuesday 2020-02-11 mirror.
- City of Chicago open data, Crimes 2001 to present (ijzp-q8t2), year 2023.
- NYC Open Data, 311 Service Requests (erm2-nwe9), March 2024.
Second and third extensions (place under `data/raw/wave3/<source>/`; files in `configs/tmlr_extension/confirmation_wave3_A3.json`):
- UCI Gas sensor array drift dataset at different concentrations (UCI id 270), batch1.dat-batch10.dat.
- UNSW-NB15 original files UNSW-NB15_1.csv-UNSW-NB15_4.csv and NUSW-NB15_features.csv (UNSW Canberra).
- CIC-IDS2017 GeneratedLabelledFlows (UNB CIC; registration form): optional, picked up from `data/raw/wave3/cic_ids2017/` if present.
Natural-delay study: `scripts/paper3/riskbudget/build_natural_delay.py` derives release times from the hotel and NYC 311 files (`configs/tmlr_extension/natural_delay_ND1.json`).
Provenance of the development streams: `data/atlas_v2_losses/README.md` and the protocols in `papers/.../2026_programme/`.
EOF

# Standalone sandbox page, exported from the extracted tree (no git history, so no commit is recorded)
(cd "$OUT" && PYTHONPATH=src "${PYTHON:-python3}" -m shiftlab.sandbox export --out sandbox.html >/dev/null)
find "$OUT" -name '__pycache__' -type d -prune -exec rm -rf {} +
# Sanitised manifest (excludes itself from its tree hash)
"${PYTHON:-python3}" scripts/paper3/riskbudget/build_repro_manifest.py --anon --supplement-dir "$OUT" >/dev/null

# Identity scan: any hit fails the build
if grep -r -I -n -i -E "nl2992|nigel|lucasli|lucas li|@gmail|columbia|/Users/|Desktop/Research|ICML/repos|shiftlab-harm-budget:|github\.com/nl|paper1-|-icml" "$OUT" --exclude=tmlr.bst; then
  echo "identifying strings found; supplement not zipped" >&2; exit 1
fi
(cd dist && zip -qr anon_supplement.zip anon_supplement)
echo "wrote dist/anon_supplement.zip ($(du -h dist/anon_supplement.zip | cut -f1)); identity scan clean"
