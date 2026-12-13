"""Find and start the course's real practice API mock (api/mock_server.py serving api/dist).

These exist only in the course build, not in a student's copy of the starter.
When they are missing, the integration tests are skipped with a clear reason.
"""
import importlib.util
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # the project folder


def find_api():
    """Look in the project folder and every folder above it for api/ with a built dist/."""
    for folder in [ROOT, *ROOT.parents]:
        api = folder / "api"
        if (api / "mock_server.py").is_file() and (api / "dist" / "v1" / "status.json").is_file():
            return api
    return None


def start_mock(api, key):
    """Start mock_server on a free port in a background thread. Returns the server."""
    spec = importlib.util.spec_from_file_location("ck_mock_server", api / "mock_server.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["ck_mock_server"] = module  # dataclasses in the module need it registered
    spec.loader.exec_module(module)
    # port=0: any free port. A high limit so the rate limit never trips during a test.
    server = module.make_server(api / "dist", port=0, key=key, limit=1000, quiet=True)
    threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
    return server
