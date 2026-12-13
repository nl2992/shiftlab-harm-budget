"""Stage 4: check confirmation candidates against development data and other ShiftLab projects.

Matches each candidate's patterns (case-insensitive regex) against (a) the 119 development stream
names and source groups in configs/tmlr_extension/dataset_manifest.json and (b) dataset registries,
catalogues and ledgers of the sibling repositories. Writes configs/tmlr_extension/candidate_overlap.json.

    .venv/bin/python scripts/paper3/riskbudget/check_candidate_overlap.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPOS = ROOT.parent
CANDIDATES = {
    "steel_energy": r"steel",
    "gas_sensor_drift": r"gas.?sensor|gas_drift|sensor.array.drift",
    "room_occupancy_estimation": r"room.occupancy|occupancy.estimation|occupancy",
    "metropt3": r"metropt|air.compressor",
    "unsw_nb15": r"unsw|nb15",
    "cic_ids2017": r"cic.?ids|cicids",
    "ctu13": r"ctu.?13|stratosphere",
    "amazon_reviews_2023": r"amazon.review|amazon_review|mcauley",
    "news_category": r"huffpost|news.category",
    "arxiv_metadata": r"arxiv.metadata|arxiv_meta|arxiv.abstract",
    "nyc_tlc_taxi": r"yellow.?taxi|nyc.?taxi|\btlc\b",
    "chicago_taxi": r"chicago.?taxi",
    "pems": r"\bpems\b|caltrans",
    "weather_aus": r"weatheraus|rain.in.australia|raintomorrow",
    "insects": r"insects",
    "intel_berkeley": r"intel.?(berkeley|lab|sensor)",
    "lending_club": r"lending.?club",
    "ieee_cis_fraud": r"ieee.?cis|ieee_fraud",
    "binance": r"binance",
    "nyc_311": r"nyc.?311|311.service",
}
SCAN = {  # repo -> globs of registry-like files (not raw data, not .venv)
    "shiftlab-harm-budget": ["research/b3_plus/dataset_discovery/*.json", "research/b3_plus/dataset_discovery/*.md", "research/b3_plus/dataset_discovery/*.py", "scripts/paper3/**/*build*.py", "src/shiftlab/**/*.py"],
    "shiftlab-harm-monitoring": ["src/shiftlab/data/**/*.py", "docs/*.md", "papers/**/*.md"],
    "shiftlab-label-cost": ["configs/**/*.json", "src/**/*.py"],
    "shiftlab-failure-atlas": ["configs/**/*.json", "src/**/*.py", "*.md"],
    "shiftlab-rbdp": ["docs/**/*.md", "scripts/**/*.py", "configs/**/*.json"],
    "shiftlab-rbdp-v2": ["docs/**/*.md", "scripts/**/*.py", "configs/**/*.json"],
}  # fmt: skip


def main():
    man = json.loads((ROOT / "configs/tmlr_extension/dataset_manifest.json").read_text())["streams"]
    dev = " ".join(f"{s['name']} {s['source_group']}" for s in man)
    texts = {}
    for repo, globs in SCAN.items():
        for g in globs:
            for p in (REPOS / repo).glob(g):
                if p.is_file() and ".venv" not in p.parts and p.name != "check_candidate_overlap.py" and p.stat().st_size < 5e6:
                    texts[str(p.relative_to(REPOS))] = p.read_text(errors="ignore")
    out = {}
    for c, pat in CANDIDATES.items():
        rx = re.compile(pat, re.IGNORECASE)
        hits = sorted({k.split("/")[0] + ":" + "/".join(k.split("/")[1:]) for k, t in texts.items() if rx.search(t)})
        out[c] = {"pattern": pat, "development_manifest": [s["name"] for s in man if rx.search(f"{s['name']} {s['source_group']}")],
                  "other_files": hits[:20], "n_other_files": len(hits), "repos": sorted({h.split(":")[0] for h in hits})}  # fmt: skip
        _ = dev
    (ROOT / "configs/tmlr_extension/candidate_overlap.json").write_text(json.dumps(out, indent=1))
    for c, v in out.items():
        print(f"{c:26s} dev={v['development_manifest']} repos={v['repos']} ({v['n_other_files']} files)")


if __name__ == "__main__":
    main()
