"""Code-version provenance for traces: which code produced a displayed result.

`source_sha256` hashes the whole harmbudget and sandbox source trees (including the sandbox HTML) plus the frozen arm and regime
configuration, so it identifies the code in any copy of the repository, including an
archive without git history. `commit` is the git commit when the code is run from a checkout, otherwise null.
"""
from __future__ import annotations

import hashlib
import subprocess
from functools import lru_cache
from pathlib import Path

_SRC = Path(__file__).resolve().parents[2]  # .../src
_ROOT = _SRC.parent
# Hash the whole code tree the sandbox can reach (the harmbudget package, the sandbox package and its HTML) plus every
# configuration file it reads, instead of a hand-kept file list, so editing any dependency changes the fingerprint.
_TREES = (("src/shiftlab/harmbudget", ("*.py",)), ("src/shiftlab/sandbox", ("*.py", "*.html", "*.md")), ("src/shiftlab/sandbox/ui", ("*.html",)))
_CONFIGS = ("configs/harmbudget/f3_confirmation_arms_v1.json", "configs/tmlr_extension/regime_experiments.json")


def _paths() -> list[Path]:
    out: set[Path] = set()
    for rel, pats in _TREES:
        for pat in pats:
            out.update(p for p in (_ROOT / rel).rglob(pat) if "__pycache__" not in p.parts)
    out.update(_ROOT / c for c in _CONFIGS)
    out.update((_ROOT / "configs" / "harmbudget").glob("*arms*.json"))
    return sorted(p for p in out if p.is_file())


@lru_cache(maxsize=1)
def code_version() -> dict:
    h = hashlib.sha256()
    for p in _paths():
        h.update(p.relative_to(_ROOT).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    commit = None
    try:
        if not (_ROOT / ".git").exists():  # not a checkout of this repository (e.g. an unpacked archive)
            raise OSError("no git checkout")
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=_SRC.parent, capture_output=True, text=True, timeout=5)
        if r.returncode == 0 and r.stdout.strip():
            commit = r.stdout.strip()
            dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "configs"], cwd=_SRC.parent, capture_output=True, text=True, timeout=5).stdout.strip()
            commit += "+dirty" if dirty else ""
    except (OSError, subprocess.SubprocessError):
        pass
    return {"commit": commit, "source_sha256": h.hexdigest()[:16], "package": "shiftlab.sandbox"}
