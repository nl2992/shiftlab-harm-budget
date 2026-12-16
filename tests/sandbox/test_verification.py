"""K18: what the interface shows is what Python computes; scope, privacy and hardware statements hold."""
import json
import re
import subprocess
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from shiftlab.sandbox import METHODS, PRESETS, RunConfig, Trace, run
from shiftlab.sandbox.server import INDEX, Handler

SRC = Path(__file__).resolve().parents[2] / "src" / "shiftlab" / "sandbox"


@pytest.fixture(scope="module")
def base():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.mark.parametrize("preset", list(PRESETS))
def test_displayed_equals_python_on_every_preset(base, preset):
    """Every number the page can show (rows and summary) arrives from /api/bundle; compare it with a direct engine run."""
    for seed, h in ((1, 14), (3, 6), (5, 24)):
        got = json.loads(urllib.request.urlopen(f"{base}/api/bundle?preset={preset}&seed={seed}&headroom={h}").read())
        for m in METHODS:
            ref = run(RunConfig(preset, m, seed, float(h)))
            assert got[m]["digest"] == ref.digest()
            assert got[m]["summary"] == json.loads(json.dumps(ref.summary))
            assert Trace.from_dict(got[m]).digest() == ref.digest()  # rows survive the wire unchanged


def test_page_does_no_accounting():
    """The page plots and prints server values; it contains no budget arithmetic of its own."""
    js = INDEX.read_text()
    assert "sup_H" in js and not re.search(r"Math\.max\([^)]*\.H\b", js)
    # remaining budget is read from the trace column, not recomputed
    assert "remaining" in js and not re.search(r"R\s*-\s*d\.W|R\s*-\s*W\[", js)


def test_no_safety_claim_outside_scope():
    ui = INDEX.read_text()
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", ui, flags=re.S)
    for w in ("safe", "guarantee", "certif", "protected", "prevents", "always stays"):
        assert w not in text.lower(), w
    assert "in this run" in ui  # status is a statement about one run
    from shiftlab.sandbox.trace import SCOPE

    assert "O1" in SCOPE and "O4" in SCOPE and "ui/index.html" and "tr.scope" in ui


def test_cpu_only_and_anonymous():
    for f in list(SRC.rglob("*.py")) + list(SRC.rglob("*.html")) + [SRC / "README.md"]:
        t = f.read_text()
        assert not re.search(r"\b(torch|cuda|tensorflow|jax)\b", t, re.I), f
        # patterns are assembled so this file carries none of the strings it looks for
        assert not re.search("|".join(["nig" + "el", "colum" + "bia", "nl29" + "92", "/Us" + "ers/"]), t, re.I), f


def test_import_does_not_load_gpu_stacks():
    out = subprocess.run([sys.executable, "-c", "import sys, shiftlab.sandbox; print('torch' in sys.modules)"], capture_output=True, text=True, check=True).stdout.strip()
    assert out == "False"


def test_static_export_embeds_every_option_it_advertises(tmp_path):
    """Every preset, seed and headroom the standalone page offers has an embedded result."""
    from shiftlab.sandbox.server import export_static

    out = tmp_path / "s.html"
    export_static(str(out), ["stress/A_all_harm", "scenario/late_benefit"], seeds=(1, 2))
    html = out.read_text()
    blob = json.loads(re.search(r"window\.__SANDBOX_DATA__=(\{.*?\});\n", html, re.S).group(1).replace("<\\/", "</"))
    cat = blob["catalogue"]
    assert [p["name"] for p in cat["presets"]] == ["stress/A_all_harm", "scenario/late_benefit"] and cat["seeds"] == [1, 2]
    for p in cat["presets"]:
        for s in cat["seeds"]:
            for h in cat["headrooms"]:
                assert f"{p['name']}|{s}|{h:g}" in blob["bundles"]


def test_trace_records_code_version_without_changing_the_digest():
    from shiftlab.sandbox.version import code_version

    t = run(RunConfig("stress/B_delayed_reversal", "paced", 1))
    cv = t.meta["code_version"]
    assert cv == code_version() and len(cv["source_sha256"]) == 16
    assert cv["commit"] is None or re.fullmatch(r"[0-9a-f]{40}(\+dirty)?", cv["commit"])
    assert t.digest() == "48938a81" + t.digest()[8:]  # unchanged since K16: provenance is not part of the digest
