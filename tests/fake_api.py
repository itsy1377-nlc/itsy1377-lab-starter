"""A tiny fake Copper Kettle Dental practice API for tests.

It runs on your own computer (127.0.0.1), so tests need no internet.
It acts like the real one: needs the X-CK-Practice-Key header, answers GET only,
and sends 404 {"error": "not_found"} for unknown paths.
One special IP (198.51.100.99) always answers 429, so tests can check rate limits.
"""
import json
import threading
import socketserver
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PRACTICE_KEY = "test-practice-key-1234"  # Fake test value for the local fake API, not a secret.  gitleaks:allow

# Path -> JSON body. Copied from the real api/dist (seed 1377) on 2026-12-12.
ROUTES = {
    '/v1/status.json': {'service': 'Copper Kettle Dental IT API', 'version': '1', 'fictional': True},
    '/v1/ip/203.0.113.45.json': {'ip': '203.0.113.45', 'reputation': 'malicious', 'category': 'ssh brute force', 'first_seen': '2025-11-03', 'last_seen': '2026-03-04', 'reports': 412},
    '/v1/ip/203.0.113.99.json': {'ip': '203.0.113.99', 'reputation': 'unknown', 'category': 'residential broadband', 'first_seen': '2026-03-12', 'last_seen': '2026-03-12', 'reports': 0},
    '/v1/ip/198.51.100.23.json': {'ip': '198.51.100.23', 'reputation': 'malicious', 'category': 'ssh brute force', 'first_seen': '2025-12-14', 'last_seen': '2026-03-09', 'reports': 288},
    '/v1/ip/192.0.2.77.json': {'ip': '192.0.2.77', 'reputation': 'suspicious', 'category': 'password spraying', 'first_seen': '2026-02-20', 'last_seen': '2026-03-07', 'reports': 17},
    '/v1/ip/198.51.100.7.json': {'ip': '198.51.100.7', 'reputation': 'suspicious', 'category': 'ssh scanner', 'first_seen': '2026-01-28', 'last_seen': '2026-03-14', 'reports': 9},
    '/v1/assets/web01.ckd.test.json': {'hostname': 'web01.ckd.test', 'ip': '10.20.0.30', 'role': 'Public website (internet-facing)', 'os': 'Linux server', 'owner': 'dkowalski', 'criticality': 'medium'},
    '/v1/assets/vpn01.ckd.test.json': {'hostname': 'vpn01.ckd.test', 'ip': '10.20.0.5', 'role': 'VPN and SSH gateway for remote staff (internet-facing)', 'os': 'Linux server', 'owner': 'dkowalski', 'criticality': 'high'},
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Check the key first, like the real API.
        if self.headers.get("X-CK-Practice-Key") != PRACTICE_KEY:
            return self.send_json(403, {"error": "forbidden"})
        if self.path == "/v1/ip/198.51.100.99.json":
            return self.send_json(429, {"error": "rate_limited"}, {"Retry-After": "5"})
        if self.path in ROUTES:
            return self.send_json(200, ROUTES[self.path])
        return self.send_json(404, {"error": "not_found"})

    def do_POST(self):
        self.send_json(405, {"error": "method_not_allowed"})

    def send_json(self, status, body, extra_headers=None):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass  # keep test output quiet


class LocalServer(ThreadingHTTPServer):
    """A server that skips the look-up of this computer's full name.

    The standard server looks up that name when it starts. On a Mac, the look-up
    can make the system ask whether Python may find devices on local networks,
    and the tests wait until someone answers. This server only needs its address.
    """

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name = "127.0.0.1"
        self.server_port = self.server_address[1]


class FakeApi:
    """Start with .start(); the address is in .base_url. Stop with .stop()."""

    def start(self):
        # Port 0 means "pick any free port".
        self.server = LocalServer(("127.0.0.1", 0), Handler)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        # A short poll_interval makes stop() fast (the default waits up to 0.5 s).
        self.thread = threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True)
        self.thread.start()
        return self

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
