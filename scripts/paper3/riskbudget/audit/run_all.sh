#!/bin/sh
# Recompute table cells from the raw run files and compare with the generated tables (needs numpy, scipy).
# Raw run files that are too large for the anonymous package are skipped with a message.
cd "$(dirname "$0")" || exit 1
O=../../../../outputs/paper3/riskbudget
run() { # script, required directory
  if [ -d "$O/$2" ]; then echo "== $1"; ${PYTHON:-python3} "$1.py" || exit 1; else echo "== $1: skipped ($2 not in this package)"; fi
}
run verify_real real
run verify_screen screen100
run verify_conf tmlr_extension/confirmation
run verify_fact tmlr_extension/factorial
run verify_regime tmlr_extension/regime
