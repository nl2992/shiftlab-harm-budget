"""Per-row natural label delays for the wave-2 hotel and NYC 311 stream-pairs (natural_delay_ND1.json).

Re-runs the wave-2 loaders (same order, same rows; row counts checked against the cache) and writes
data/natural_delay/<pair>.npz with dnat (K, 2000): rounds until each label is released.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_confirmation as bc  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
W2, OUT = ROOT / "data/confirmation_losses_w2", ROOT / "data/natural_delay"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    stats = {s["name"]: s for s in json.loads((W2 / "stats.json").read_text())}
    summ = []
    for stream, loader in (("hotel_bookings", bc.hotels), ("nyc_311_2024_03", bc.nyc311)):
        x, y, *_ = loader()
        drow = bc.NATURAL_DELAY[stream]
        for p in ("A", "B"):
            name = f"{stream}__{p}"
            z = np.load(W2 / f"{name}.npz")
            assert stats[name]["n_rows"] == len(x), name
            starts = z["starts"]
            dnat = np.stack([drow[s0:s0 + bc.T_EP] for s0 in starts])
            np.savez(OUT / f"{name}.npz", dnat=dnat, starts=starts)
            k = len(starts)
            pos = np.arange(bc.T_EP)
            never = (dnat >= bc.T_EP - pos).mean()  # released after the episode ends
            l0, l1 = z["l0"], z["l1"]
            unfav = l0 < l1
            summ.append({"name": name, "K": int(k), "delay_q": [float(q) for q in np.quantile(np.minimum(dnat, 10**6), [.1, .5, .9])],
                         "share_never_in_episode": float(never),
                         "share_never_unfavourable": float((dnat >= bc.T_EP - pos)[unfav].mean()) if unfav.any() else None,
                         "sha256": hashlib.sha256(dnat.tobytes()).hexdigest()})  # fmt: skip
            print(summ[-1], flush=True)
    (OUT / "stats.json").write_text(json.dumps(summ, indent=1) + "\n")


if __name__ == "__main__":
    main()
