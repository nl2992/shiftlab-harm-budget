#!/bin/sh
# Recompute table cells from the raw run files and compare with the generated tables (needs numpy, scipy).
# Exits nonzero on any script error or any reported mismatch. Steps whose raw run files are not packaged are skipped.
cd "$(dirname "$0")" || exit 1
O=../../../../outputs/harmbudget/riskbudget
LOG=$(mktemp)
run() { # script, required directory
  if [ -d "$O/$2" ]; then
    echo "== $1"
    ${PYTHON:-python3} "$1.py" > "$LOG" 2>&1; st=$?
    cat "$LOG"
    if [ $st -ne 0 ]; then echo "AUDIT FAILED: $1 exited with $st"; exit 1; fi
    if grep -E "MISMATCH| bad [1-9]" "$LOG" > /dev/null; then echo "AUDIT FAILED: mismatch in $1"; exit 1; fi
  else
    echo "== $1: skipped ($2 not in this package)"
  fi
}
echo "== sandbox_sweep"; ${PYTHON:-python3} sandbox_sweep.py || { echo "AUDIT FAILED: sandbox_sweep"; exit 1; }
run verify_real real
run verify_screen screen100
run verify_conf tmlr_extension/confirmation
run verify_fact tmlr_extension/factorial
run verify_regime tmlr_extension/regime
echo "audit passed"
