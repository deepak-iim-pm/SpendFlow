"""Loopback-only HTTP server and workspace persistence API."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit

from .database import InvalidWorkspace, WorkspaceConflict, WorkspaceRepository

MAX_BODY = 8 * 1024 * 1024
ASSETS = {"index.html", "app.js", "enterprise.js", "local.js", "enterprise.css", "violet.css"}

class LocalServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, static_dir: Path, db_path: Path, port: int):
        self.static_dir = static_dir.resolve()
        self.repository = WorkspaceRepository(db_path)
        super().__init__(("127.0.0.1", port), Handler)

class Handler(BaseHTTPRequestHandler):
    server_version = "SpendFlowLocal/1.0"

    def _bytes(self, status: int, body: bytes, content_type: str, head: bool = False):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def _json(self, status: int, obj: dict, head: bool = False):
        self._bytes(status, json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8"),
                    "application/json; charset=utf-8", head)

    def _host_ok(self):
        return self.headers.get("Host", "").lower() in {
            f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"
        }

    def _origin_ok(self):
        # Curl/tests may omit Origin; browsers must be same-origin.
        origin = self.headers.get("Origin")
        return not origin or origin in {
            f"http://127.0.0.1:{self.server.server_port}",
            f"http://localhost:{self.server.server_port}"
        }

    def _get(self, head=False):
        if not self._host_ok():
            return self._json(403, {"error": "Use the loopback address printed by app.py."}, head)
        path = urlsplit(self.path).path
        if path == "/api/health":
            return self._json(200, {"status": "ok", "storage": "sqlite", "mode": "local-demo"}, head)
        if path == "/api/workspace":
            try:
                return self._json(200, self.server.repository.load(), head)
            except (sqlite3.Error, ValueError):
                return self._json(500, {"error": "Unable to read the local database."}, head)
        name = "index.html" if path == "/" else path.lstrip("/")
        if name not in ASSETS:
            return self._json(404, {"error": "Not found."}, head)
        try:
            body = (self.server.static_dir / name).read_bytes()
        except OSError:
            return self._json(404, {"error": "Source asset not found."}, head)
        mime = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}[Path(name).suffix]
        return self._bytes(200, body, mime + "; charset=utf-8", head)

    def do_GET(self):
        self._get()

    def do_HEAD(self):
        self._get(head=True)

    def do_PUT(self):
        if not self._host_ok() or not self._origin_ok():
            return self._json(403, {"error": "Only same-origin loopback requests are accepted."})
        if urlsplit(self.path).path != "/api/workspace":
            return self._json(404, {"error": "Not found."})
        if self.headers.get_content_type() != "application/json":
            return self._json(415, {"error": "Expected JSON request body."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._json(400, {"error": "Invalid request length."})
        if length < 1 or length > MAX_BODY:
            return self._json(413, {"error": "Workspace snapshot is empty or too large."})
        try:
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict) or set(body) != {"revision", "workspace"}:
                raise InvalidWorkspace("Expected revision and workspace.")
            revision = self.server.repository.save(body["revision"], body["workspace"])
            return self._json(200, {"revision": revision})
        except WorkspaceConflict as exc:
            return self._json(409, {"error": str(exc)})
        except (ValueError, UnicodeError) as exc:
            return self._json(400, {"error": str(exc)})
        except sqlite3.Error:
            return self._json(500, {"error": "Unable to save the local database."})

def create_server(static_dir: Path, db_path: Path, port: int = 8080) -> LocalServer:
    if not (static_dir / "index.html").is_file():
        raise FileNotFoundError(f"Missing UI entry point: {static_dir / 'index.html'}")
    return LocalServer(static_dir, db_path, port)
