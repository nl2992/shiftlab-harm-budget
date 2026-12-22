"""Command line: list presets, run a configuration, reproduce a stored trace."""
from __future__ import annotations

import argparse
import json
import sys

from .config import ALL_METHODS, RunConfig
from .engine import run
from .presets import PRESETS
from .trace import Trace


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m shiftlab.sandbox")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list presets")
    r = sub.add_parser("run", help="run one configuration")
    r.add_argument("--preset", required=True)
    r.add_argument("--method", choices=ALL_METHODS, default="paced")
    r.add_argument("--seed", type=int, default=1)
    r.add_argument("--headroom", type=float, default=14.0)
    r.add_argument("--delta", type=float, default=0.05)
    r.add_argument("--label-budget", type=int, default=None)
    r.add_argument("--out", help="trace JSON path")
    r.add_argument("--csv", help="trace CSV path")
    sv = sub.add_parser("serve", help="serve the interface on 127.0.0.1")
    sv.add_argument("--port", type=int, default=8765)
    ex = sub.add_parser("export", help="write one self-contained HTML file with traces embedded")
    ex.add_argument("--out", required=True)
    ex.add_argument("--preset", action="append", help="repeatable; default all presets")
    ex.add_argument("--seed", type=int, action="append", help="repeatable; default 1, 2, 3 (at most 1 to 5)")
    p = sub.add_parser("reproduce", help="re-run the configuration stored in a trace and compare digests")
    p.add_argument("trace")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        for n, q in PRESETS.items():
            print(f"{n:40s} {q.kind:9s} T={q.T:<4d} d={q.d:<3d} {q.title}")
        return 0
    if a.cmd == "run":
        t = run(RunConfig(a.preset, a.method, a.seed, a.headroom, a.delta, a.label_budget))
        if a.out:
            t.to_json(a.out)
        if a.csv:
            t.to_csv(a.csv)
        print(json.dumps({**t.summary, "digest": t.digest()}, indent=1))
        return 0
    if a.cmd == "serve":
        from .server import serve

        serve(a.port)
        return 0
    if a.cmd == "export":
        from .server import export_static

        print(f"wrote {a.out} ({export_static(a.out, a.preset, tuple(a.seed) if a.seed else (1, 2, 3))} bytes)")
        return 0
    old = Trace.read(a.trace)
    new = run(old.config)
    ok = old.digest() == new.digest()
    print("reproduced" if ok else "MISMATCH", new.digest())
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
