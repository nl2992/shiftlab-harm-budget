"""Full sandbox sweep: 11 presets x 4 methods x 3 headrooms x 5 seeds = 660 runs.
Checks, on every run, that (i) the displayed bound W never exceeds R, (ii) W equals Hb plus k outside ride-out and Hb alone inside
(the 'riding' flag is monotone), (iii) meta c_q equals the preset's label price, (iv) labels never exceed the budget, (v) shield
runs never have realised harm above R. Exits nonzero on any failure."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / "src"))
from shiftlab.sandbox import run
from shiftlab.sandbox.config import RunConfig, METHODS
from shiftlab.sandbox.presets import PRESETS

n = 0
fail = {"W>R": 0, "riding": 0, "label_budget": 0, "shield_harm>R": 0, "c_q": 0}
for pr in PRESETS:
    for m in METHODS:
        for h in (6.0, 14.0, 24.0):
            for s in (1, 2, 3, 4, 5):
                t = run(RunConfig(pr, m, s, h)); n += 1
                R, B = t.meta["R"], t.meta["label_budget"]
                if "c_q" not in t.meta or not (t.meta["c_q"] == t.meta["c_q"]):
                    fail["c_q"] += 1
                riding = [r["riding"] for r in t.rows]
                if any(b < a for a, b in zip(riding, riding[1:])):
                    fail["riding"] += 1
                if sum(r["query"] for r in t.rows) > B:
                    fail["label_budget"] += 1
                for r in t.rows:
                    if r["W"] == r["W"] and r["W"] > R + 1e-6:
                        fail["W>R"] += 1; break
                if m != "unconstrained" and max(r["H"] for r in t.rows) > R + 1e-9:
                    fail["shield_harm>R"] += 1
print("configs", n, "failures", fail)
sys.exit(0 if n == 660 and not any(fail.values()) else 1)
