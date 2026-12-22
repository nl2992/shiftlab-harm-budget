#!/bin/sh
# Recompute table cells from the raw run files and compare with the generated tables (needs numpy, scipy).
# The raw run files (outputs/paper3/riskbudget/{real,screen100,...}) are large and are not part of the anonymous package.
cd "$(dirname "$0")" || exit 1
if [ ! -d ../../../../outputs/paper3/riskbudget/real ]; then echo "raw run files not present in this package; audit skipped"; exit 0; fi
for f in verify_real verify_screen verify_conf verify_fact verify_regime; do echo "== $f"; ${PYTHON:-python3} $f.py || exit 1; done
