#!/bin/sh
# Regenerate every table and macro file from the committed result files, then build main.pdf. Stops at the first failure,
# including unresolved references or citations.
#
# What is regenerated: the files in tables/ written by the make_*.py generators, and the *_macros.tex files whose analysis scripts
# can read their run outputs; a script whose inputs are absent (reported as 'frozen') leaves its committed macro file in place.
# What is frozen: the PDFs in figures/ are committed. Each has a generator figures/fig_*.py; set REGEN_FIGS=1 to rerun them
# (needs the result files; figures/assets_raw holds artwork used only by the overview and mechanism diagrams).
set -eu
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
RB=../../scripts/harmbudget/riskbudget
export PYTHONPATH="../../src${PYTHONPATH:+:$PYTHONPATH}"
rm -f main.pdf
"$PY" make_tables.py
"$PY" make_screen_tables.py >/dev/null
"$PY" make_ext_tables.py
"$PY" make_programme_tables.py >/dev/null
# Macro files written by analysis scripts that read run outputs. A script is skipped (its committed macro file is used as frozen
# input, and this is reported) only when an input file is missing; any other failure stops the build.
for s in adversarial_report analyze_gain_rate analyze_accounting analyze_utility_robustness wave5_report analyze_reserve_comparator analyze_factorial_rep analyze_confirmation_reserve; do
  if ! "$PY" "$RB/$s.py" >/dev/null 2>"${TMPDIR:-/tmp}/rb_$s.err"; then
    if grep -q "FileNotFoundError" "${TMPDIR:-/tmp}/rb_$s.err"; then echo "frozen (input missing, committed macros used): $s" >&2
    else cat "${TMPDIR:-/tmp}/rb_$s.err" >&2; echo "analysis script failed: $s" >&2; exit 1; fi
  fi
done
"$PY" texfmt.py
if [ "${REGEN_FIGS:-0}" = 1 ]; then
  for f in figures/fig_*.py; do (cd figures && "$PY" "$(basename "$f")" >/dev/null) || { echo "figure script failed: $f" >&2; exit 1; }; done
fi
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex >/dev/null 2>&1 || { grep -iE "^!|Error" main.log | head; echo "build failed" >&2; exit 1; }
[ -s main.pdf ] || { echo "main.pdf was not produced" >&2; exit 1; }
if grep -iE "undefined (control|citation|reference)|Reference .* undefined|Citation .* undefined|multiply defined|There were undefined" main.log; then
  echo "unresolved references or citations" >&2; exit 1
fi
echo "built main.pdf"
