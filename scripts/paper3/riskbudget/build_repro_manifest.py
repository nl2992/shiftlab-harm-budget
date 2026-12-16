"""H3: reproducibility manifest. Writes paper/f3_tmlr/REPRO_MANIFEST.json.

Records: git commit, PDF sha256, sha256 of every protocol/config under configs/tmlr_extension, the seed registry, macro and table files,
result summaries, loss-cache directories (sha256 of every cache file), and the test result passed in as --tests "<pytest summary line>".
    .venv/bin/python scripts/paper3/riskbudget/build_repro_manifest.py --tests "391 passed in 288.34s"
"""
import argparse
import datetime
import hashlib
import json
import platform
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ap = argparse.ArgumentParser()
ap.add_argument("--tests", default="not recorded")
ap.add_argument("--supplement-dir", default=None, help="built anonymous supplement folder; its tree hash is recorded")
a = ap.parse_args()
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731
git = lambda *c: subprocess.run(["git", *c], cwd=ROOT, capture_output=True, text=True).stdout.strip()  # noqa: E731
rel = lambda p: str(Path(p).relative_to(ROOT))  # noqa: E731
M = {
    "generated": datetime.datetime.now(datetime.UTC).isoformat(),
    "git": {"commit": git("rev-parse", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"), "dirty_files": git("status", "--short").splitlines()},
    "python": platform.python_version(), "platform": platform.platform(),
    "tests": a.tests,
    "sandbox_code_version": __import__("shiftlab.sandbox.version", fromlist=["code_version"]).code_version(),
    "manuscript": {"pdf": {"path": "paper/f3_tmlr/main.pdf", "sha256": sha(ROOT / "paper/f3_tmlr/main.pdf")}, "tex_sha256": sha(ROOT / "paper/f3_tmlr/main.tex")},
    "protocols": {rel(p): sha(p) for p in sorted((ROOT / "configs/tmlr_extension").glob("*.json"))},
    "seed_registry": json.loads((ROOT / "configs/tmlr_extension/seed_registry.json").read_text())["blocks"],
    "macro_files": {rel(p): sha(p) for p in sorted((ROOT / "paper/f3_tmlr/tables").glob("*numbers.tex"))},
    "result_summaries": {rel(p): sha(p) for p in sorted((ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget").glob("*.json"))},
    "loss_caches": {rel(p): sha(p) for d in sorted((ROOT / "data").glob("*_losses*")) for p in sorted(d.glob("*.npz"))},
    "reports": {rel(p): sha(p) for p in sorted((ROOT / "paper/f3_tmlr").glob("*.md"))},
}
if a.supplement_dir:
    sd = Path(a.supplement_dir)
    tree = hashlib.sha256()
    files = sorted(p for p in sd.rglob("*") if p.is_file())
    for p in files:
        tree.update(str(p.relative_to(sd)).encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    M["code_package"] = {"files": len(files), "tree_sha256": tree.hexdigest(), "note": "sha256 over sorted (relative path, file sha256) of the built anonymous supplement folder"}
out = ROOT / "paper/f3_tmlr/REPRO_MANIFEST.json"
out.write_text(json.dumps(M, indent=1) + "\n")
print({k: (len(v) if isinstance(v, dict) else v) for k, v in M.items() if k not in ("git",)})
