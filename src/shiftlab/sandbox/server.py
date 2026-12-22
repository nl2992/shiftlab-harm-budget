"""Local server: the page plus a small JSON API that calls the Python engine. Binds to 127.0.0.1 only; CPU only."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from urllib.parse import parse_qs, urlparse

from .bundle import HEADROOMS, SEEDS, bundle, catalogue, scoreboard
from .presets import PRESETS

INDEX = files("shiftlab.sandbox").joinpath("ui/index.html")


def render_page(inline_data: dict | None = None) -> str:
    html = INDEX.read_text(encoding="utf-8")
    if inline_data is None:
        return html
    blob = json.dumps(inline_data, separators=(",", ":")).replace("</", "<\\/")
    return html.replace("/*__INLINE_DATA__*/", f"window.__SANDBOX_DATA__={blob};")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj) -> None:
        self._send(code, json.dumps(obj, separators=(",", ":")).encode(), "application/json")

    def do_GET(self):  # noqa: N802
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/":
            return self._send(200, render_page().encode(), "text/html; charset=utf-8")
        if u.path == "/api/catalogue":
            return self._json(200, catalogue())
        if u.path == "/api/scoreboard":
            return self._json(200, scoreboard())
        if u.path == "/api/bundle":
            try:
                preset = q["preset"]
                seed, h = int(q.get("seed", 1)), float(q.get("headroom", 14))
                if preset not in PRESETS or seed not in SEEDS or h not in HEADROOMS:
                    raise ValueError
            except (KeyError, ValueError):
                return self._json(400, {"error": "preset, seed in 1..5 and headroom in 6, 14, 24 are required and must be listed in /api/catalogue"})
            return self._json(200, bundle(preset, seed, h))
        self._send(404, b"not found", "text/plain")

    def log_message(self, *a):  # keep the terminal quiet
        pass


def serve(port: int = 8765) -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Harm-budget sandbox at http://127.0.0.1:{port}/  (Ctrl-C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def export_static(path: str, presets: list[str] | None = None, seeds=(1, 2, 3)) -> int:
    """Write one self-contained HTML file with the traces for the chosen presets embedded (no server needed)."""
    names = presets or list(PRESETS)
    cat = catalogue()
    cat["presets"] = [q for q in cat["presets"] if q["name"] in names]  # only what is embedded
    cat["seeds"] = list(seeds)
    data = {"catalogue": cat, "scoreboard": scoreboard(), "bundles": {f"{p}|{s}|{h:g}": bundle(p, s, h) for p in names for s in seeds for h in HEADROOMS}}
    html = render_page(data)
    open(path, "w", encoding="utf-8").write(html)
    return len(html)
