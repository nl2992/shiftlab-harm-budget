"""100-stream screen at source-group level (milestone M2).

Clean feedback, h in {14, 50}. Per stream: mean J / J(never) of the full shield (f3_pi1), the paced shield (f3v2d) and Wald
with cutoff. Group-weighted means (each of the source groups weighs equally; streams equally within a group), a bootstrap
over source groups (10,000 resamples, groups drawn with replacement), per-group results, the composition of gainful streams
(Wald gain >= 5% of J_never), and shield budget violations. Full and paced arms reported separately; the best-of-two count
of the locked screen stays exploratory.
Output: results/riskbudget/screen100_groups.json
"""
import json
from collections import defaultdict

import numpy as np

from shiftlab.paper3.riskbudget.harness import ROOT
from shiftlab.paper3.riskbudget.real_streams import R_of

CONDITIONS = ("clean", "dropout_adverse", "delay_adverse")  # the three conditions of the locked screen

DATA = ROOT / "data" / "screen100_losses"
RUN = ROOT / "outputs" / "paper3" / "riskbudget" / "screen100"
OUT = ROOT / "papers/paper3_cost_aware_adaptation/2026_programme/results/riskbudget/screen100_groups.json"
rng = np.random.default_rng(5305000777)


def main():
    stats = [s for s in json.loads((DATA / "stats.json").read_text()) if s["status"] == "built"]
    rows = []
    for s in stats:
        res = {c: json.loads((RUN / c / f"{s['name']}.json").read_text()) for c in CONDITIONS}
        arms = res["clean"]["arms"]
        J = np.array(res["clean"]["fields"]["J"], float).mean(axis=(1, 2))
        jn = float(np.array(res["clean"]["fields"]["J_never"], float).mean())
        if jn <= 0:
            continue
        j = dict(zip(arms, J.tolist()))
        viol = {a: int(sum((np.array(res[c]["fields"]["sup_harm"], float)[arms.index(a)] > R_of(int(a[-2:])) + 1e-9).sum() for c in CONDITIONS))
                for a in ("f3_pi1_h14", "f3v2d_h14", "f3_pi1_h50", "f3v2d_h50")}  # fmt: skip
        r = {"name": s["name"], "group": s["group"], "wald": j["wald_cut"] / jn, "viol": viol}
        for h in (14, 50):
            r[f"full_h{h}"], r[f"paced_h{h}"] = j[f"f3_pi1_h{h}"] / jn, j[f"f3v2d_h{h}"] / jn
        r["gainful"] = r["wald"] <= 0.95
        rows.append(r)
    G = defaultdict(list)
    for r in rows:
        G[r["group"]].append(r)
    groups = sorted(G)
    keys = ["wald", "full_h14", "paced_h14", "full_h50", "paced_h50"]
    gm = {g: {k: float(np.mean([r[k] for r in G[g]])) for k in keys} for g in groups}
    out = {"n_streams": len(rows), "groups": {}, "group_weighted": {}, "stream_weighted": {}, "gainful": {}}
    for g in groups:
        rr = G[g]
        out["groups"][g] = {"n": len(rr), "n_gainful": sum(r["gainful"] for r in rr), **gm[g],
                            **{f"{k}_beats_never": sum(r[k] < 1 for r in rr) for k in keys[1:]}}  # fmt: skip
    M = np.array([[gm[g][k] for k in keys] for g in groups])
    boot = np.array([M[rng.integers(0, len(groups), len(groups))].mean(0) for _ in range(10000)])
    for i, k in enumerate(keys):
        out["group_weighted"][k] = {"mean": float(M[:, i].mean()), "ci95": [float(np.quantile(boot[:, i], .025)), float(np.quantile(boot[:, i], .975))],
                                    "groups_below_1": int((M[:, i] < 1).sum())}  # fmt: skip
        out["stream_weighted"][k] = {"mean": float(np.mean([r[k] for r in rows])), "beats_never": int(sum(r[k] < 1 for r in rows))}
    gr = [r for r in rows if r["gainful"]]
    gg = defaultdict(list)
    for r in gr:
        gg[r["group"]].append(r)
    out["gainful"] = {"n": len(gr), "by_group": {g: len(v) for g, v in gg.items()},
                      "full_h50_beats_never": sum(r["full_h50"] < 1 for r in gr), "paced_h50_beats_never": sum(r["paced_h50"] < 1 for r in gr),
                      "group_weighted_retention": {}}  # fmt: skip
    for k in keys[1:]:  # share of Wald's gain kept, group-weighted over groups with gainful streams
        per = [np.mean([(1 - r[k]) / (1 - r["wald"]) for r in v]) for v in gg.values()]
        out["gainful"]["group_weighted_retention"][k] = float(np.mean(per))
    out["shield_violations"] = int(sum(sum(r["viol"].values()) for r in rows))
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("n_streams", "group_weighted", "gainful", "shield_violations")}, indent=1))
    for g, v in out["groups"].items():
        print(f"{g:18s} n={v['n']:2d} gainful={v['n_gainful']:2d} wald {v['wald']:.3f} full50 {v['full_h50']:.3f} paced50 {v['paced_h50']:.3f} full14 {v['full_h14']:.3f} paced14 {v['paced_h14']:.3f}")


if __name__ == "__main__":
    main()
