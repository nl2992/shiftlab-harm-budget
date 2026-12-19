"""Code-version provenance for traces: which code produced a displayed result.

`source_sha256` hashes the sandbox package and the repository modules it calls (the shield, the harness, the tape builders and
the simulator) plus the frozen arm configuration, so it identifies the code in any copy of the repository, including an
archive without git history. `commit` is the git commit when the code is run from a checkout, otherwise null.
"""
from __future__ import annotations

import hashlib
import subprocess
from functools import lru_cache
from pathlib import Path

_SRC = Path(__file__).resolve().parents[2]  # .../src
_FILES = (
    "shiftlab/paper3/riskbudget/shield_v2.py",
    "shiftlab/paper3/riskbudget/adversarial_tapes.py",
    "shiftlab/paper3/riskbudget/harness.py",
    "shiftlab/paper3/simulation.py",
    "shiftlab/paper3/contracts.py",
    "shiftlab/paper3/joint/harness.py",
)


@lru_cache(maxsize=1)
def code_version() -> dict:
    h = hashlib.sha256()
    paths = [_SRC / f for f in _FILES] + sorted((_SRC / "shiftlab" / "sandbox").glob("*.py"))
    paths += sorted((_SRC.parent / "configs" / "paper3").glob("f3_confirmation_arms_v1.json"))
    for p in paths:
        if p.exists():
            h.update(p.relative_to(_SRC.parent).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    commit = None
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=_SRC.parent, capture_output=True, text=True, timeout=5)
        if r.returncode == 0 and r.stdout.strip():
            commit = r.stdout.strip()
            dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "configs"], cwd=_SRC.parent, capture_output=True, text=True, timeout=5).stdout.strip()
            commit += "+dirty" if dirty else ""
    except (OSError, subprocess.SubprocessError):
        pass
    return {"commit": commit, "source_sha256": h.hexdigest()[:16], "package": "shiftlab.sandbox"}
