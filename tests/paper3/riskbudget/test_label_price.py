"""E1: the price re-pricing identity used by run_label_price.py holds in the simulator."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts/paper3/riskbudget"))
import run_label_price as lp  # noqa: E402


def test_repricing_identity_one_cell():
    p = lp.json.loads(lp.PROTO.read_text())
    c = lp.cells(p)[7]
    lp.verify(c, 5317000000)
