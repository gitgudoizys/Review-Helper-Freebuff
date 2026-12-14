#!/usr/bin/env python3
"""Local web UI for the anime review toolkit.

    python3 server.py            # http://127.0.0.1:3000
    PORT=4000 python3 server.py

No third-party packages: only the Python standard library.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from anime_review.api import Api
from anime_review.store import open_library

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
}

library = open_library()
api = Api(library)

ROUTES = {
    "/api/library": ("GET", api.library_list),
    "/api/show": ("GET", api.show_detail),
    "/api/show/save": ("POST", api.save_show),
    "/api/import": ("POST", api.import_legacy),
    "/api/export": ("GET", api.export_legacy),
    "/api/build": ("POST", api.build),
    "/api/search": ("POST", api.search),
    "/api/compare": ("GET", api.compare),
    "/api/compare-review": ("POST", api.compare_review),
    "/api/templates": ("POST", api.templates),
    "/api/renamer/music": ("POST", api.music_plan),
    "/api/renamer/media": ("POST", api.media_plan),
    "/api/scores": ("POST", api.parse_scores),
    "/api/legend": ("GET", api.legend),
}


class Handler(BaseHTTPRequestHandler):
    server_version = "AnimeReview/2.0"

    def log_message(self, fmt: str, *args) -> None:  # keep the console quiet
        if os.environ.get("ANIME_DEBUG"):
            super().log_message(fmt, *args)

    # -- helpers -----------------------------------------------------------
    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: dict, status: int = 200) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), MIME[".json"])

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        try:
            return json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            return {}

    def _static(self, path: str) -> None:
        target = (WEB / path.lstrip("/")).resolve()
        if WEB not in target.parents and target != WEB:
            self._send(403, b"Forbidden", "text/plain")
            return
        if target.is_dir():
            target = target / "index.html"
        if not target.exists():
            target = WEB / "index.html"
        try:
            data = target.read_bytes()
        except OSError:
            self._send(404, b"Not found", "text/plain")
            return
        self._send(200, data, MIME.get(target.suffix.lower(), "application/octet-stream"))

    # -- verbs -------------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            route = ROUTES.get(parsed.path)
            if not route:
                self._json({"ok": False, "error": "Unknown endpoint"}, 404)
                return
            _, handler = route
            params = {k: v[0] for k, v in parse_qs(parsed.query).items()}
            try:
                self._json(handler(params))
            except Exception as exc:  # keep the server alive, report the error
                self._json({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, 500)
            return
        self._static(unquote(parsed.path))

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        route = ROUTES.get(parsed.path)
        if not route:
            self._json({"ok": False, "error": "Unknown endpoint"}, 404)
            return
        _, handler = route
        try:
            self._json(handler(self._read_body()))
        except Exception as exc:
            self._json({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, 500)


def main() -> None:
    port = int(os.environ.get("PORT", "3000"))
    # Local by default: this is a personal notebook. Set HOST=0.0.0.0 to share it.
    host = os.environ.get("HOST", "127.0.0.1")
    server = ThreadingHTTPServer((host, port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(f"Anime review UI: {url}  ({len(library.shows)} shows loaded)")
    if os.environ.get("OPEN_BROWSER", "1") == "1" and sys.stdout.isatty():
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
