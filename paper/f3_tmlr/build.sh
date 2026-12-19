#!/bin/sh
# Regenerate tables from the committed result files, then build main.pdf. Stops at the first failure.
set -eu
cd "$(dirname "$0")"
rm -f main.pdf
python3 make_tables.py
python3 make_screen_tables.py >/dev/null
python3 make_ext_tables.py
python3 make_programme_tables.py >/dev/null
python3 texfmt.py
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex >/dev/null 2>&1 || { grep -iE "^!|Error" main.log | head; echo "build failed" >&2; exit 1; }
[ -s main.pdf ] || { echo "main.pdf was not produced" >&2; exit 1; }
grep -iE "undefined|multiply" main.log | sort | uniq -c || true
echo "built main.pdf"
