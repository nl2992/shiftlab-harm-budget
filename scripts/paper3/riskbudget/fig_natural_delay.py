"""Case study (natural_delay_ND1.json): harm path H_t under natural label delays on the hotel stream.

The protocol's case-study pair is the one with the largest share of labels that never arrive in-episode;
hotel_bookings A and B tie (same rows), so both are shown, at h = 14, in the run (episode, seed) where
Wald with cutoff reached its largest harm. Output: paper/f3_tmlr/figures/fig_natural_delay.pdf
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_fair_comparators import arms, build  # noqa: E402

from shiftlab.paper3.riskbudget.metrics import harm_path  # noqa: E402
from shiftlab.paper3.riskbudget.real_streams import make_real_spec, make_real_tape, corruption_rng  # noqa: E402
from shiftlab.paper3.simulation import run_policy  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "outputs/paper3/riskbudget/tmlr_extension/natural_delay"
H, R = 14, 24.0
SHOW = {"wald_cut": ("Wald with cutoff (no budget)", "#c0392b", "-"), f"full_wald_h{H}": ("shield, full sampling", "#1f4e79", "-"),
        f"paced_wald_h{H}": ("shield, paced", "#5b9bd5", "--")}  # fmt: skip


def main() -> None:
    src = {a["name"]: a for a in arms()}
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.0), sharey=True)
    info = {}
    for ax, name in zip(axes, ("hotel_bookings__A", "hotel_bookings__B")):
        b = json.loads((RUN / f"natural__{name}.json").read_text())
        sup = np.array(b["fields"]["sup_harm"], float)[b["arms"].index("wald_cut")]  # (episode, seed)
        e, j = np.unravel_index(np.argmax(sup), sup.shape)
        seed = 5311000000 + int(j)
        z, dn = np.load(ROOT / f"data/confirmation_losses_w2/{name}.npz"), np.load(ROOT / f"data/natural_delay/{name}.npz")["dnat"]
        ep = b["index"][e]
        tape = make_real_tape(z["l0"][ep], z["l1"][ep], 100, "natural", corruption_rng(name, ep, "natural"), delays=dn[ep])
        spec = make_real_spec(100, "natural")
        for a, (lab, col, ls) in SHOW.items():
            rec = run_policy(build(src[a], 2000, 100), tape, spec, seed)
            ax.plot(harm_path(tape, rec, 5.0), color=col, ls=ls, lw=1.4, label=lab)
        ax.axhline(R, color="k", lw=0.8, ls=":")
        ax.text(1990, R + 0.6, "budget $R=24$", ha="right", va="bottom", fontsize=8)
        never = (dn[ep] >= 2000 - np.arange(2000)).mean()
        ax.set_title(f"hotel bookings, pair {name[-1]} (episode {ep}); {100 * never:.0f}% of labels never return", fontsize=8.5)
        ax.set_xlabel("round")
        info[name] = {"episode": int(ep), "seed": seed, "wald_sup": float(sup.max()), "share_never": float(never)}
    axes[0].set_ylabel("harm $H_t$")
    axes[0].legend(fontsize=7.5, frameon=False, loc="upper left")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = ROOT / "paper/f3_tmlr/figures/fig_natural_delay.pdf"
    fig.savefig(out)
    print(out, info)


if __name__ == "__main__":
    main()
