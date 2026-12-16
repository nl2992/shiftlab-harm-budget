"""Interface layer: the server returns what the engine computes, and the page loads nothing from outside."""
import json
import re
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from shiftlab.sandbox import RunConfig, run
from shiftlab.sandbox.bundle import HEADROOMS, bundle, catalogue
from shiftlab.sandbox.server import INDEX, Handler, export_static, render_page


@pytest.fixture(scope="module")
def base():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def get(url):
    with urllib.request.urlopen(url) as r:
        return r.status, r.read()


def test_api_returns_engine_output_unchanged(base):
    _, body = get(f"{base}/api/bundle?preset=scenario/benefit_then_reversal&seed=2&headroom=14")
    got = json.loads(body)
    for m, tr in got.items():
        assert tr["digest"] == run(RunConfig("scenario/benefit_then_reversal", m, 2, 14.0)).digest()


def test_api_rejects_unlisted_parameters(base):
    for q in ("preset=nope&seed=1&headroom=14", "preset=stress/A_all_harm&seed=9&headroom=14", "preset=stress/A_all_harm&seed=1&headroom=7", "seed=1"):
        with pytest.raises(urllib.error.HTTPError) as e:
            get(f"{base}/api/bundle?{q}")
        assert e.value.code == 400


def test_page_and_catalogue(base):
    s, html = get(base + "/")
    assert s == 200 and b"Harm budget sandbox" in html
    assert len(json.loads(get(base + "/api/catalogue")[1])["presets"]) == 11


def test_page_loads_nothing_from_outside():
    html = INDEX.read_text()
    urls = set(re.findall(r"https?://[^\s\"')]+", html))
    assert urls <= {"http://www.w3.org/2000/svg"}
    assert not re.search(r"<(script|link|img|iframe)[^>]+(src|href)=[\"']https?:", html)


def test_export_is_self_contained_and_matches_engine(tmp_path):
    out = tmp_path / "s.html"
    export_static(str(out), ["stress/B_delayed_reversal"], seeds=(1,))
    html = out.read_text()
    blob = json.loads(re.search(r"window\.__SANDBOX_DATA__=(\{.*?\});\n", html, re.S).group(1).replace("<\\/", "</"))
    assert set(blob["bundles"]) == {f"stress/B_delayed_reversal|1|{h:g}" for h in HEADROOMS}
    assert blob["bundles"]["stress/B_delayed_reversal|1|14"]["paced"]["digest"] == run(RunConfig("stress/B_delayed_reversal", "paced", 1, 14.0)).digest()
    assert "__INLINE_DATA__" not in render_page({"a": 1})
