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
git archive HEAD src scripts configs tests data outputs pyproject.toml "$P" paper/f3_tmlr | tar -x -C "$OUT"

# Internal notes and files not needed to reproduce the paper
rm -rf "$OUT/$P/lit_raw" "$OUT/paper/f3_tmlr/_pre_stage7" "$OUT/paper/f3_tmlr/main.pdf" \
       "$OUT/paper/f3_tmlr/KILL_ARGUMENT.md" "$OUT/paper/f3_tmlr/KILL_ARGUMENT.json" \
       "$OUT/paper/f3_tmlr/LITERATURE_REVIEW_2026-11-19.md" "$OUT/paper/f3_tmlr/LITERATURE_REVIEW_2026-12-14.md" "$OUT/paper/f3_tmlr/LITERATURE_REVIEW_2026-12-15.md" "$OUT/paper/f3_tmlr/VIVA_PREPARATION.md" "$OUT/paper/f3_tmlr/OPENREVIEW_KEY_CLAIMS.md" "$OUT/paper/f3_tmlr/LICENSE" \
       "$OUT/paper/f3_tmlr/reviews" "$OUT/paper/f3_tmlr/CROSS_PAPER_OVERLAP.md" "$OUT/scripts/paper3/riskbudget/cross_paper_overlap.py" \
       "$OUT/paper/f3_tmlr/CROSS_PAPER_TEXT_OVERLAP.md" "$OUT/scripts/paper3/riskbudget/cross_paper_text_overlap.py" \
       "$OUT/scripts/make_anon_supplement.sh"
find "$OUT/paper/f3_tmlr" -maxdepth 1 \( -name '*.aux' -o -name '*.log' -o -name '*.blg' -o -name '*.fls' -o -name '*.fdb_latexmk' -o -name '*.out' \) -delete

# Programme folder: keep only protocols, registrations, theory notes, ledger and results (not planning notes)
KEEP="ledger results references.bib 03F_RISK_BUDGET_DESIGN.md 03F_V3_SELECTION.md 04F_F3_CONFIRMATION_REGISTRATION.md 04_BASELINE_FIDELITY_REGISTRY.md 04_EXPERIMENT_PROTOCOL.md 05F_F3_REAL_STREAM_PROTOCOL.md 05G_F3_REAL_SCREEN100_PROTOCOL.md 05H_F3_PENDING_ESTIMATE_PROTOCOL.md 06_PROOF_AUDIT_B.md 06_THEOREM_LEDGER.md 07_STAGE6_THEORY_NOTE.md 07_TMLR_EXTENSION_PROGRESS.md"
for f in "$OUT/$P"/*; do b=$(basename "$f"); case " $KEEP " in *" $b "*) ;; *) rm -rf "$f";; esac; done
rm -f "$OUT"/papers/paper3_cost_aware_adaptation/*.md 2>/dev/null || true
# Mentions of the authors' other codebases
sed -i.bak 's#(paper1-eqsdp-foundation@[0-9a-f]*)#(an earlier codebase of the authors, withheld for review)#' "$OUT/$P/04_BASELINE_FIDELITY_REGISTRY.md"
sed -i.bak 's#in the `shiftlab-b3-plus-icml` session working directory#in an earlier working directory#' "$OUT/data/atlas_v2_losses/README.md"
sed -i.bak 's#research/paper1-eqsdp-foundation-[0-9-]*@[0-9a-f]*#an earlier codebase of the authors (withheld for review)#' "$OUT/src/shiftlab/paper3/baselines.py"
find "$OUT" -name '*.bak' -delete

# Absolute paths in the traceback fields of the build log of unbuildable streams
for f in "$OUT"/data/confirmation_losses*/stats.json; do
  sed -i.bak "s#$(pwd)#<repo>#g; s#/Users/[^/\"]*#<home>#g" "$f" && rm "$f.bak"
done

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

Anonymised code and data for the TMLR submission. CPU only; Python >= 3.10.

## Setup
    python -m venv .venv && . .venv/bin/activate
    pip install -e ".[dev]"
    pytest -q

## Layout
- `src/shiftlab/paper3/riskbudget/`: the shield, the selector, the comparators and the simulation harness.
- `scripts/paper3/riskbudget/`: runners and analysis scripts (the paper's Appendix "Reproducibility and compute" names the script for each result).
- `configs/`: frozen arm specifications, seed registry, regime design, calibrated comparators, and (`configs/tmlr_extension/`) the frozen method, the confirmation protocol and its amendment A1.
- `papers/paper3_cost_aware_adaptation/2026_programme/`: protocols, run ledger (`ledger/`), result files read by the table generators (`results/`), and the progress log with every registered decision and its sha256.
- `data/*_losses/`: cached per-row 0/1 losses of the model pairs (the inputs of every real-stream run). `data/confirmation_losses*/stats.json` describe each confirmation stream-pair; absolute paths in their traceback fields are replaced by `<repo>` / `<home>` (this changes their sha256 from the ones in the progress log; nothing else differs).
- `src/shiftlab/sandbox/`: an interactive sandbox over the same shield (`python -m shiftlab.sandbox serve`); see its README. Synthetic tapes, CPU only.
- `outputs/`: run outputs read by the figures and screen tables.
- `paper/f3_tmlr/`: LaTeX sources; `build.sh` regenerates every table and generated number from the committed result files and builds the PDF.

## Reproducing
- Tables and numbers of the paper from the committed results: `sh paper/f3_tmlr/build.sh`.
- Independent confirmation (Section 6.5): `python scripts/paper3/riskbudget/build_confirmation.py` (needs the raw public files below), then `run_independent_validation.py --workers N` and `analyze_confirmation.py`. The cached losses in `data/confirmation_losses/` let you skip the build step.
- Other studies: see the paper's appendix for the script of each table.

## Public datasets (raw files are not redistributed)
Confirmation streams (place under `data/raw/confirmation/<source>/`):
- Steel industry energy consumption, UCI id 851.
- MetroPT-3 air compressor, UCI id 791.
- CTU-13 botnet captures 42, 50, 51 (`*.binetflow`, detailed bidirectional flow labels), Stratosphere Lab.
- Amazon Reviews 2023 (McAuley lab): All_Beauty, Gift_Cards, Magazine_Subscriptions review files.
- NYC TLC yellow taxi trip records, 2024-01 to 2024-03 (parquet).
Second wave (place under `data/raw/confirmation_w2/<source>/`; files and queries in `configs/tmlr_extension/confirmation_wave2_A2.json`):
- Hotel booking demand (Antonio, Almeida and Nunes, Data in Brief 2019, CC BY 4.0), `hotels.csv` from the TidyTuesday 2020-02-11 mirror.
- City of Chicago open data, Crimes 2001 to present (ijzp-q8t2), year 2023.
- NYC Open Data, 311 Service Requests (erm2-nwe9), March 2024.
Third wave (place under `data/raw/wave3/<source>/`; files in `configs/tmlr_extension/confirmation_wave3_A3.json`):
- UCI Gas sensor array drift dataset at different concentrations (UCI id 270), batch1.dat-batch10.dat.
- UNSW-NB15 original files UNSW-NB15_1.csv-UNSW-NB15_4.csv and NUSW-NB15_features.csv (UNSW Canberra).
- CIC-IDS2017 GeneratedLabelledFlows (UNB CIC; registration form): optional, picked up from `data/raw/wave3/cic_ids2017/` if present.
Natural-delay study: `scripts/paper3/riskbudget/build_natural_delay.py` derives release times from the wave-2 hotel and NYC 311 files (`configs/tmlr_extension/natural_delay_ND1.json`).
Provenance of the development streams: `data/atlas_v2_losses/README.md` and the protocols in `papers/.../2026_programme/`.
EOF

# Identity scan: any hit fails the build
if grep -r -I -n -i -E "nl2992|nigel|lucasli|lucas li|@gmail|columbia|/Users/|github\.com/nl|paper1-|-icml" "$OUT" --exclude=tmlr.bst; then
  echo "identifying strings found; supplement not zipped" >&2; exit 1
fi
(cd dist && zip -qr anon_supplement.zip anon_supplement)
echo "wrote dist/anon_supplement.zip ($(du -h dist/anon_supplement.zip | cut -f1)); identity scan clean"
