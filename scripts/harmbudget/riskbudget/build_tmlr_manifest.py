"""Stage 0 of the TMLR extension: write configs/tmlr_extension/dataset_manifest.json.

Records every existing loss cache (sha256, group, delay, episodes, shape) with its role
(all existing streams are development data), the synthetic regime files, and sha256 of the
reference implementations that new methods must not edit.

    .venv/bin/python scripts/harmbudget/riskbudget/build_tmlr_manifest.py
"""

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "configs" / "tmlr_extension" / "dataset_manifest.json"
NEW_MODULES = {"shield_selector.py", "adaptive_pacing.py", "accounting_audit.py"}  # TMLR extension, not reference
REF_MODULES = sorted(p for p in (ROOT / "src/shiftlab/harmbudget/riskbudget").glob("*.py") if p.name not in NEW_MODULES) + [
    ROOT / "src/shiftlab/harmbudget/simulation.py",
    ROOT / "src/shiftlab/harmbudget/contracts.py",
    ROOT / "src/shiftlab/harmbudget/baselines.py",
]
REGIME_FILES = ["regimes_f3_v1.json", "regimes_f3_scarce_v1.json", "regimes_v1.json"]
FROZEN_CONFIGS = ["f3_v3_frozen.json", "f3_confirmation_arms_v1.json", "f3_calibrated_comparators_v1.json", "seed_registry_v1.json"]
# delays of the original 14 (real_streams._ALL14); screen100 delays come from its stats.json
DELAYS14 = {"airlines": 100, "bank": 100, "criteo": 100, "elec2": 48, "openml_ldpa": 100, "rialto": 100, "spam": 50,
            "uci_occupancy": 100, "weather": 1, "appliances": 144, "beijing_pm25": 24, "bike_hour": 24,
            "household_power": 144, "metro": 24}  # fmt: skip
# other ShiftLab projects that reuse these caches (from their own dataset registries)
LABEL_COST = ROOT.parent / "shiftlab-label-cost/configs/promising_directions/real_datasets.json"
FAILURE_ATLAS = ROOT.parent / "shiftlab-failure-atlas/data/atlas_v2_losses"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def shape(p: Path) -> list[int]:
    d = np.load(p)
    return list(d["l0"].shape)


def main():
    label_cost = set(json.loads(LABEL_COST.read_text())["datasets"]) if LABEL_COST.exists() else set()
    atlas = {p.stem for p in FAILURE_ATLAS.glob("*.npz")} if FAILURE_ATLAS.exists() else set()
    streams = []
    for d, group_of in (("atlas_v2_losses", lambda n: "atlas_v2"), ("sprint_fresh_losses", lambda n: "sprint_fresh"),
                        ("sprint_twin_losses", lambda n: "sprint_twin")):  # fmt: skip
        for p in sorted((ROOT / "data" / d).glob("*.npz")):
            base = p.stem.removeprefix("twin_")
            streams.append({"name": p.stem, "dir": f"data/{d}", "group": group_of(p.stem), "source_group": base,
                            "delay": DELAYS14.get(base), "shape_episodes_x_T": shape(p), "sha256": sha(p),
                            "study": "original14" if d != "sprint_twin_losses" else "twin_check",
                            "provenance_recorded": base not in ("openml_ldpa", "uci_occupancy") or "recovered (see data/atlas_v2_losses/README.md)"})  # fmt: skip
    stats = json.loads((ROOT / "data/screen100_losses/stats.json").read_text())
    for s in stats:
        p = ROOT / "data/screen100_losses" / f"{s['name']}.npz"
        streams.append({"name": s["name"], "dir": "data/screen100_losses", "group": s["group"],
                        "source_group": s["group"] if s["group"] in ("forex", "air_multisite", "electricity", "tetouan") else s["name"],
                        "delay": s.get("delay"), "status": s["status"],
                        "shape_episodes_x_T": shape(p) if p.exists() else None,
                        "sha256": sha(p) if p.exists() else None, "study": "screen100",
                        "provenance_recorded": True})  # fmt: skip
    for s in streams:
        s["role"] = "development"
        s["also_used_by"] = [n for n, used in (("label_cost", s["name"] in label_cost), ("failure_atlas", s["name"] in atlas)) if used]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    body = {
        "version": "tmlr_ext_manifest_v1",
        "base_commit": head,
        "note": "All existing streams are development data for the TMLR extension (may be tuned on). "
                "Confirmation streams (Stage 4) are added later with role 'confirmation' and must not overlap any source_group here.",
        "episode_rules": {"original14_and_screen100": "T = 2000 per episode; incumbent on first 15%, challenger + preprocessing on first 30% (fresh_real.py); at most 20 episodes",
                          "budgets": "R = 2k + h, k = 5, B = 200, c_q = 0.05 (real_streams.py)",
                          "conditions": ["clean", "dropout_adverse (p = 0.6)", "delay_adverse (+400)"]},
        "streams": streams,
        "synthetic_regimes": {f: sha(ROOT / "configs/harmbudget" / f) for f in REGIME_FILES},
        "frozen_configs": {f: sha(ROOT / "configs/harmbudget" / f) for f in FROZEN_CONFIGS},
        "reference_implementations": {str(p.relative_to(ROOT)): sha(p) for p in REF_MODULES},
        "seed_registry": "configs/tmlr_extension/seed_registry.json",
    }
    OUT.write_text(json.dumps(body, indent=1))
    groups = {}
    for s in streams:
        groups[s["group"]] = groups.get(s["group"], 0) + 1
    print(f"{len(streams)} streams; groups {groups}; shared with other projects {sum(bool(s['also_used_by']) for s in streams)}")


if __name__ == "__main__":
    main()
