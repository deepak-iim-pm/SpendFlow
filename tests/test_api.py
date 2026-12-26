"""Run with: python -m unittest discover -s tests -v"""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from spendflow.server import create_server

ROOT = Path(__file__).resolve().parents[1]

def example():
    return {"seq": 1, "requirements": [{"id": "REQ-1", "title": "Test"}],
            "bids": [], "orders": [], "invoices": [], "payments": [], "audit": []}

class LocalApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "workspace.db"
        self.start()

    def start(self):
        self.server = create_server(ROOT / "dist", self.path, port=0)
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def tearDown(self):
        self.stop()
        self.temp.cleanup()

    def request(self, path, payload=None, headers=None):
        body = json.dumps(payload).encode() if payload is not None else None
        request = Request(self.base + path, data=body,
                          headers={"Content-Type": "application/json", **(headers or {})},
                          method="PUT" if payload is not None else "GET")
        try:
            with urlopen(request, timeout=5) as response:
                return response.status, response.read()
        except HTTPError as error:
            return error.code, error.read()

    def test_dashboard_and_assets(self):
        status, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(b"SpendFlow", body)
        for file in ["local.js", "app.js", "enterprise.js", "enterprise.css", "violet.css"]:
            self.assertEqual(self.request("/" + file)[0], 200)
        self.assertEqual(self.request("/api/health")[0], 200)

    def test_workspace_round_trip_and_restart(self):
        code, raw = self.request("/api/workspace")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(raw), {"revision": 0, "workspace": None})
        code, raw = self.request("/api/workspace", {"revision": 0, "workspace": example()})
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(raw)["revision"], 1)
        self.stop()
        self.start()
        data = json.loads(self.request("/api/workspace")[1])
        self.assertEqual(data, {"revision": 1, "workspace": example()})

    def test_stale_write_is_rejected(self):
        payload = {"revision": 0, "workspace": example()}
        self.assertEqual(self.request("/api/workspace", payload)[0], 200)
        self.assertEqual(self.request("/api/workspace", payload)[0], 409)

    def test_invalid_document_and_duplicate_id(self):
        self.assertEqual(self.request("/api/workspace", {"revision": 0, "workspace": {}})[0], 400)
        data = example()
        data["requirements"] *= 2
        self.assertEqual(self.request("/api/workspace", {"revision": 0, "workspace": data})[0], 400)

    def test_foreign_origin_and_nonpublic_files(self):
        data = {"revision": 0, "workspace": example()}
        self.assertEqual(self.request("/api/workspace", data,
                                     {"Origin": "https://example.org"})[0], 403)
        self.assertEqual(self.request("/data/spendflow.db")[0], 404)
        self.assertEqual(self.request("/../app.py")[0], 404)
        self.assertEqual(self.request("/", headers={"Host": "example.org"})[0], 403)

if __name__ == "__main__":
    unittest.main()
