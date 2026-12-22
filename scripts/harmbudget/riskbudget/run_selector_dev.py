"""TMLR extension Stage 1: evaluate prospective shield selectors on saved development outputs.

Rule (written before results): the stage 1 selection rule of the development protocol (configs/tmlr_extension/selector_v2.json).
Reads screen100 and 14-stream outputs plus their loss caches (only the label-free disagreement of
earlier episodes reaches a selector). Writes
outputs/harmbudget/riskbudget/tmlr_extension/development/selector/{grid,choice,check}.json and a ledger row.

    .venv/bin/python scripts/harmbudget/riskbudget/run_selector_dev.py
"""

import datetime
import hashlib
import json
import subprocess
import time
from dataclasses import asdict, replace

import numpy as np

from shiftlab.harmbudget.riskbudget.harness import ROOT
from shiftlab.harmbudget.riskbudget.real_streams import STREAMS, load_stream
from shiftlab.harmbudget.riskbudget.shield_selector import (
    candidate_selectors,
    episode_features,
)

RB = ROOT / "outputs" / "harmbudget" / "riskbudget"
OUT = RB / "tmlr_extension" / "development" / "selector"
LEDGER = ROOT / "study/ledger/riskbudget.jsonl"
CONDS = ("clean", "dropout_adverse", "delay_adverse")
K, B, T = 5.0, 200, 2000
ELIG = 0.05


def screen_streams():
    stats = json.loads((ROOT / "data/screen100_losses/stats.json").read_text())
    for s in stats:
        if s["status"] != "built":
            continue
        d = np.load(ROOT / "data/screen100_losses" / f"{s['name']}.npz")
        yield s["name"], s["group"], s["delay"], d["l0"], d["l1"], "screen100"


def orig_streams():
    for name, (_, delay) in STREAMS.items():
        l0, l1 = load_stream(name)
        yield name, "original14", delay, l0, l1, "real"


def load_arms(study, cond, name, h):
    r = json.loads((RB / study / cond / f"{name}.json").read_text())
    arms, F = r["arms"], r["fields"]
    full, paced = f"f3_pi1_h{h}", f"f3v2d_h{h}"
    if full not in arms or paced not in arms:
        return None
    J = np.array(F["J"], float)  # (arms, episodes, seeds)
    Jn = np.array(F["J_never"], float)
    sv = np.array(F["sup_harm"], float)
    return {"full": J[arms.index(full)], "paced": J[arms.index(paced)], "never": Jn[arms.index(full)],
            "viol": {"full": int((sv[arms.index(full)] > 2 * K + h + 1e-9).sum()),
                     "paced": int((sv[arms.index(paced)] > 2 * K + h + 1e-9).sum())}}  # fmt: skip


def table(streams, study, cond, h):
    rows = []
    for name, group, delay, l0, l1, _ in streams:
        a = load_arms(study, cond, name, h)
        if a is None:
            continue
        n_ep = a["full"].shape[0]
        assert n_ep == l0.shape[0], (name, n_ep, l0.shape)
        feats = [episode_features(l0, l1, e, delay, h, B, T) for e in range(n_ep)]
        rows.append({"name": name, "group": group, "delay": delay, "feats": feats, **a})
    return rows


def evaluate(sel, rows):
    per = []
    for r in rows:
        modes = [sel.choose(f) for f in r["feats"]]
        Jsel = np.mean([r[m][e].mean() for e, m in enumerate(modes)])
        Jf, Jp, Jn = r["full"].mean(), r["paced"].mean(), r["never"].mean()
        Jo = min(Jf, Jp)
        Jo_ep = np.mean([min(r["full"][e].mean(), r["paced"][e].mean()) for e in range(len(modes))])
        Go = Jn - Jo
        per.append({"name": r["name"], "group": r["group"], "J_sel": Jsel, "J_full": Jf, "J_paced": Jp,
                    "J_never": Jn, "J_oracle": Jo, "J_oracle_ep": Jo_ep, "eligible": bool(Go > ELIG * Jn),
                    "eta": float((Jn - Jsel) / Go) if Go > ELIG * Jn else None,
                    "Delta": float((Jsel - Jo) / max(Jn, 1e-9)),
                    "frac_paced": float(np.mean([m == "paced" for m in modes]))})  # fmt: skip
    el = [p for p in per if p["eligible"]]
    return {
        "n_streams": len(per), "n_eligible": len(el),
        "median_eta": float(np.median([p["eta"] for p in el])) if el else None,
        "mean_eta": float(np.mean([p["eta"] for p in el])) if el else None,
        "median_Delta": float(np.median([p["Delta"] for p in per])),
        "mean_Delta": float(np.mean([p["Delta"] for p in per])),
        "beats_never": int(sum(p["J_sel"] < p["J_never"] for p in per)),
        "eligible_beats_never": int(sum(p["J_sel"] < p["J_never"] for p in el)),
        "mean_norm_J": float(np.mean([p["J_sel"] / p["J_never"] for p in per])),
        "frac_paced": float(np.mean([p["frac_paced"] for p in per])),
        "per_stream": per,
    }  # fmt: skip


def all_selectors():
    out = []
    for default in ("full", "paced"):
        for s in candidate_selectors(default=default):
            if s.kind == "fixed" and default == "paced":
                continue
            out.append(replace(s, name=f"{s.name}|d0{default}" if s.kind != "fixed" else s.name))
    return out


def rank_key(name, res):
    simp = 0 if name.startswith(("S0", "S1")) else 1 if name.startswith("S2") else 2
    return (-round(res["median_eta"] * 100), simp, res["median_Delta"])  # 1 pp ties -> simpler -> Delta


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    sels = all_selectors()
    scr = list(screen_streams())
    grid = {}
    for cond in CONDS:
        for h in (14, 50):
            rows = table(scr, "screen100", cond, h)
            grid[f"screen100|{cond}|h{h}"] = {s.name: evaluate(s, rows) for s in sels}
    prim = grid["screen100|clean|h50"]
    order_v0 = sorted(prim, key=lambda n: rank_key(n, prim[n]))
    chosen_v0 = next(s for s in sels if s.name == order_v0[0])
    # revision 1 (progress log): pool h in {14, 50} on clean screen
    pooled = {n: {"median_eta": float(np.mean([grid[f"screen100|clean|h{h}"][n]["median_eta"] for h in (14, 50)])),
                  "median_Delta": float(np.mean([grid[f"screen100|clean|h{h}"][n]["mean_Delta"] for h in (14, 50)]))} for n in prim}  # fmt: skip
    order = sorted(pooled, key=lambda n: rank_key(n, pooled[n]))
    chosen = next(s for s in sels if s.name == order[0])
    fixed_best = min(("S0_full", "S1_paced"), key=lambda n: prim[n]["mean_norm_J"])
    choice = {"chosen": asdict(chosen), "chosen_v0_registered": asdict(chosen_v0),
              "rank_top10_rev1": [(n, pooled[n]["median_eta"], pooled[n]["median_Delta"]) for n in order[:10]],
              "rank_top10_v0": [(n, prim[n]["median_eta"], prim[n]["median_Delta"]) for n in order_v0[:10]],
              "best_fixed_on_primary": fixed_best, "rule": "stage 1 selection rule (configs/tmlr_extension/selector_v2.json)"}  # fmt: skip
    (OUT / "choice.json").write_text(json.dumps(choice, indent=1))
    # revision 2 (progress log): no-history episodes use a development prior on rho instead of a fixed arm
    stats = [x for x in json.loads((ROOT / "data/screen100_losses/stats.json").read_text()) if x["status"] == "built"]
    rho0 = float(np.median([x["disagreement"] for x in stats]))
    chosen_r2 = replace(chosen, name=chosen.name.split("|")[0] + "|prior", rho_prior=rho0)
    for key, cell in grid.items():
        cond, h = key.split("|")[1], int(key.split("|h")[1])
        cell[chosen_r2.name] = evaluate(chosen_r2, table(scr, "screen100", cond, h))
    choice["chosen_rev2"] = asdict(chosen_r2)
    (OUT / "choice.json").write_text(json.dumps(choice, indent=1))
    orig = list(orig_streams())
    check = {}
    for cond in CONDS:
        for h in (6, 14, 24, 50, 100):
            rows = table(orig, "real", cond, h)
            check[f"original14|{cond}|h{h}"] = {n: evaluate(s, rows) for n, s in
                                                ((chosen.name, chosen), (chosen_r2.name, chosen_r2), ("S0_full", sels[0]), ("S1_paced", sels[1]))}
    strip = lambda g: {k: {n: {kk: vv for kk, vv in v.items() if kk != "per_stream"} for n, v in d.items()} for k, d in g.items()}
    (OUT / "grid.json").write_text(json.dumps(strip(grid), indent=1))
    (OUT / "grid_per_stream_primary.json").write_text(json.dumps({n: prim[n]["per_stream"] for n in ("S0_full", "S1_paced", chosen.name)}, indent=1, default=float))
    (OUT / "check.json").write_text(json.dumps({"summary": strip(check), "per_stream": {k: d[chosen.name]["per_stream"] for k, d in check.items()},
                                         "per_stream_rev2": {k: d[chosen_r2.name]["per_stream"] for k, d in check.items()}}, indent=1, default=float))
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    rec = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(), "git_sha": sha, "git_dirty": True,
           "workstream": "F3_tmlr_ext", "stage": "selector_dev",
           "config": {"selectors": len(sels), "primary": "screen100|clean|h50", "eligible_rule": f"G_oracle > {ELIG} J_never",
                      "seeds": "saved screen/real outputs (dev block offsets 61000 / 60000)",
                      "selector_module_sha256": hashlib.sha256((ROOT / "src/shiftlab/harmbudget/riskbudget/shield_selector.py").read_bytes()).hexdigest()},
           "results": {"chosen_rev2": chosen_r2.name, "rho_prior": rho0, "chosen": chosen.name, "chosen_v0_registered": chosen_v0.name, "pooled_rev1": pooled[chosen.name], "primary": {k: v for k, v in prim[chosen.name].items() if k != "per_stream"}},
           "wall_clock_s": time.time() - t0, "note": "TMLR extension Stage 1"}  # fmt: skip
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, default=float) + "\n")
    print("chosen", chosen.name, "| best fixed", fixed_best, f"| {time.time() - t0:.0f}s")
    for n in order[:8] + ["S0_full", "S1_paced"]:
        print(f"{n:32s} pooled eta {pooled[n]['median_eta']:.3f}")
    for n in order[:3] + ["S0_full", "S1_paced"]:
        r = prim[n]
        print(f"{n:32s} eta_med {r['median_eta']:.3f} Delta_med {r['median_Delta']:.4f} meanJ/Jn {r['mean_norm_J']:.4f} "
              f"beats_never {r['beats_never']}/{r['n_streams']} elig {r['eligible_beats_never']}/{r['n_eligible']} paced {r['frac_paced']:.2f}")  # fmt: skip


if __name__ == "__main__":
    main()
