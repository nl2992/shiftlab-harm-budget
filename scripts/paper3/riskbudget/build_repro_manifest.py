"""H3: reproducibility manifest. Writes paper/f3_tmlr/REPRO_MANIFEST.json.

Two modes. Internal (default): records the git commit, platform and dirty files and is written to dist/REPRO_MANIFEST.internal.json,
outside the anonymous package. --anon: a sanitised manifest (no git, platform or timestamps) written into the supplement as
MANIFEST.json; its tree hash excludes MANIFEST.json itself, so the manifest and the hash it records are not circular.
Records: git commit, PDF sha256, sha256 of every protocol/config under configs/tmlr_extension, the seed registry, macro and table files,
result summaries and loss-cache directories (sha256 of every cache file).
    .venv/bin/python scripts/paper3/riskbudget/build_repro_manifest.py [--supplement-dir dist/anon_supplement]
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
ap.add_argument("--anon", action="store_true", help="write a sanitised MANIFEST.json into the supplement folder")
ap.add_argument("--supplement-dir", default=None, help="built anonymous supplement folder; its tree hash is recorded")
a = ap.parse_args()
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731
git = lambda *c: subprocess.run(["git", *c], cwd=ROOT, capture_output=True, text=True).stdout.strip()  # noqa: E731
rel = lambda p: str(Path(p).relative_to(ROOT))  # noqa: E731
M = {
    "generated": datetime.datetime.now(datetime.UTC).isoformat(),
    "git": {"commit": git("rev-parse", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"), "dirty_files": git("status", "--short").splitlines()},
    "python": platform.python_version(), "platform": platform.platform(),
    "sandbox_code_version": None if a.anon else __import__("shiftlab.sandbox.version", fromlist=["code_version"]).code_version(),
    "manuscript": {"pdf": {"path": "paper/f3_tmlr/main.pdf", "sha256": sha(ROOT / "paper/f3_tmlr/main.pdf")}, "tex_sha256": sha(ROOT / "paper/f3_tmlr/main.tex")},
    "protocols": {rel(p): sha(p) for p in sorted((ROOT / "configs/tmlr_extension").glob("*.json"))},
    "seed_registry": json.loads((ROOT / "configs/tmlr_extension/seed_registry.json").read_text())["blocks"],
    "macro_files": {rel(p): sha(p) for p in sorted((ROOT / "paper/f3_tmlr/tables").glob("*numbers.tex"))},
    "result_summaries": {rel(p): sha(p) for p in sorted((ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget").glob("*.json"))},
    "loss_caches": {rel(p): sha(p) for d in sorted((ROOT / "data").glob("*_losses*")) for p in sorted(d.glob("*.npz"))},
}
if a.anon:
    for k in ("generated", "git", "python", "platform", "sandbox_code_version"):
        M.pop(k)
if a.anon and a.supplement_dir:
    # the sanitised manifest lists the files as shipped (a few are scrubbed of local paths when the supplement is built)
    _sd = Path(a.supplement_dir)
    for _sec in ("protocols", "macro_files", "result_summaries", "loss_caches"):
        for _rel, _h in M[_sec].items():
            if (_sd / _rel).is_file():
                M[_sec][_rel] = sha(_sd / _rel)
    if (_sd / "paper/f3_tmlr/main.pdf").is_file():
        M["manuscript"]["pdf"]["sha256"] = sha(_sd / "paper/f3_tmlr/main.pdf")
        M["manuscript"]["tex_sha256"] = sha(_sd / "paper/f3_tmlr/main.tex")
if a.supplement_dir:
    sd = Path(a.supplement_dir)
    tree = hashlib.sha256()
    files = sorted(p for p in sd.rglob("*") if p.is_file() and p.name != "MANIFEST.json")  # the manifest is excluded from its own hash
    for p in files:
        tree.update(str(p.relative_to(sd)).encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    M["code_package"] = {"files": len(files), "tree_sha256": tree.hexdigest(), "note": "sha256 over sorted (relative path, file sha256) of the built anonymous supplement folder, excluding MANIFEST.json"}
if a.anon:
    if not a.supplement_dir:
        raise SystemExit("--anon needs --supplement-dir")
    out = Path(a.supplement_dir) / "MANIFEST.json"
else:
    out = ROOT / "dist/REPRO_MANIFEST.internal.json"
    out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(M, indent=1) + "\n")
print({k: (len(v) if isinstance(v, dict) else v) for k, v in M.items() if k not in ("git",)})
