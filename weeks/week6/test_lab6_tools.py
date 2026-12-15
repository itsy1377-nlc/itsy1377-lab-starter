"""Tests for your Lab 6 tools. They need no key and no internet.
Copper Kettle Dental is a made-up company. All data is fake.

Run them from your helper-agent folder:
    python weeks/week6/test_lab6_tools.py

They start a small stand-in practice API on your own computer (127.0.0.1). It answers like the
real one, from ANSWERS below. It never waits for real: time.sleep is swapped out in each test.
Part D: add your own tests at the end of the class, after the 3 given ones.
"""
import json
import os
import socketserver
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so "import lab6_tools" works from any folder
import lab6_tools  # noqa: E402

KEY = "stand-in-key-for-tests"  # a fake key for the stand-in API, not a secret  gitleaks:allow

# What the stand-in API knows. Any other IP gets 404 {"error": "not_found"}.
ANSWERS = {
    "203.0.113.45": {"ip": "203.0.113.45", "reputation": "malicious", "category": "ssh brute force", "reports": 412},
    "192.0.2.77": {"ip": "192.0.2.77", "reputation": "suspicious", "category": "password spraying", "reports": 17},
    "198.51.100.23": {"ip": "198.51.100.23", "reputation": "malicious", "category": "ssh brute force", "reports": 288},
}
BUSY_ONCE = "198.51.100.23"  # the first ask for this IP gets 429 (busy) with Retry-After: 2. The next gets 200.


class StandInApi(BaseHTTPRequestHandler):
    asked = []  # each path the API was asked for, in order

    def do_GET(self):
        StandInApi.asked.append(self.path)
        if self.headers.get("X-CK-Practice-Key") != KEY:
            return self.send_json(403, {"error": "forbidden"})
        ip = self.path.removeprefix("/v1/ip/").removesuffix(".json")
        if ip == BUSY_ONCE and StandInApi.asked.count(self.path) == 1:
            return self.send_json(429, {"error": "rate_limited"}, {"Retry-After": "2"})
        if self.path.startswith("/v1/ip/") and ip in ANSWERS:
            return self.send_json(200, ANSWERS[ip])
        return self.send_json(404, {"error": "not_found"})

    def send_json(self, status, body, headers=None):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass  # keep the test output quiet


class LocalServer(ThreadingHTTPServer):
    """A server that skips the look-up of this computer's name, so a Mac never asks about local networks."""

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name = "127.0.0.1"
        self.server_port = self.server_address[1]


class ToolTests(unittest.TestCase):
    def setUp(self):
        # Start the stand-in API on a free port. Stop it after each test.
        StandInApi.asked = []
        self.api = LocalServer(("127.0.0.1", 0), StandInApi)
        threading.Thread(target=self.api.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(self.api.server_close)
        self.addCleanup(self.api.shutdown)
        # Test settings only, never your real ones. NO_PROXY: talk to 127.0.0.1 directly.
        settings = {"CK_API_BASE_URL": f"http://127.0.0.1:{self.api.server_port}", "CK_PRACTICE_KEY": KEY,
                    "NO_PROXY": "127.0.0.1,localhost"}
        patcher = mock.patch.dict(os.environ, settings)
        patcher.start()
        self.addCleanup(patcher.stop)
        # time.sleep does nothing in a test. self.waits lists the seconds your code asked to wait.
        self.waits = []
        patcher = mock.patch("time.sleep", side_effect=self.waits.append)
        patcher.start()
        self.addCleanup(patcher.stop)
        # A temp folder for the analyzer's report. save_report() writes it there.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        patcher = mock.patch.object(lab6_tools, "FAILED_LOGINS_FILE", str(Path(temp.name) / "failed_logins.json"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def save_report(self, by_ip):
        """Write a made-up out/failed_logins.json, like {"203.0.113.45": 240}, for read_failed_logins."""
        with open(lab6_tools.FAILED_LOGINS_FILE, "w", encoding="utf-8") as f:
            json.dump(by_ip, f)

    # ---------- Given tests ----------

    def test_a_known_ip(self):
        result = lab6_tools.lookup_ip("203.0.113.45")
        self.assertEqual(result["reputation"], "malicious")

    def test_the_flagged_ips_most_first(self):
        self.save_report({"192.0.2.77": 50, "203.0.113.45": 240, "192.0.2.10": 3})
        self.assertEqual(lab6_tools.read_failed_logins(20),
                         [{"ip": "203.0.113.45", "fails": 240}, {"ip": "192.0.2.77", "fails": 50}])

    def test_no_report_yet(self):
        result = lab6_tools.read_failed_logins(20)
        self.assertEqual(result["error"], "file_not_found")

    # ---------- Your tests (Part D) ----------


if __name__ == "__main__":
    unittest.main(verbosity=2)
