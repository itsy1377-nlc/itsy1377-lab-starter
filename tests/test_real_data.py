"""Integration: the agent on the REAL data pack and the REAL practice API files.

Uses data/ (synced from data-pack/out by labs/sync-data.py) and api/mock_server.py serving
api/dist on 127.0.0.1. No internet, no model key. Skipped where the course build is not present.
"""
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest import mock

from ckagent import tools
from ckagent.brains import StandInBrain
from ckagent.loop import run_agent
from tests.helpers import FIXTURES, AgentTestCase, settings
from tests.real_api import ROOT, find_api, start_mock

API = find_api()
REAL_ALERTS = ROOT / "data" / "alerts" / "alerts.json"
KEY = "integration-test-key-1377"  # Fake test value for the local fake API, not a secret.  gitleaks:allow


@unittest.skipUnless(API and REAL_ALERTS.exists(), "needs the course build: api/dist and data/ (run labs/sync-data.py)")
class RealDataTest(AgentTestCase):
    def setUp(self):
        super().setUp()
        server = start_mock(API, KEY)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        for patcher in [
            mock.patch.dict(os.environ, {"CK_API_BASE_URL": f"http://127.0.0.1:{server.server_port}",
                                         "CK_PRACTICE_KEY": KEY}),
            mock.patch.object(tools, "ALERTS_FILE", REAL_ALERTS),
        ]:
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_full_run_on_real_data(self):
        with redirect_stdout(io.StringIO()):
            result = run_agent(StandInBrain(FIXTURES / "decisions_e2e.json"), "Triage", settings=settings())
        alerts, ip, asset, ticket = [step["result"] for step in result["steps"]]
        self.assertEqual(len(alerts), 5)
        self.assertTrue(all(alert["id"].startswith("ALRT-") for alert in alerts))
        # Threat intel doesn't know every address in the logs: this one comes back "unknown"
        self.assertEqual((ip["reputation"], ip["reports"]), ("unknown", 0))
        self.assertEqual(asset["criticality"], "high")
        self.assertTrue(ticket["ok"])
        self.assertEqual(len(self.actions()), 1)

    def test_week5_example_on_real_data(self):
        with redirect_stdout(io.StringIO()):
            result = run_agent(StandInBrain(ROOT / "weeks" / "week5" / "standin_decisions.json"), "Triage",
                               settings=settings())
        self.assertIn("Triage done", result["final"])
        open_ids = [alert["id"] for alert in result["steps"][0]["result"]]
        real_open = [a["id"] for a in json.loads(REAL_ALERTS.read_text(encoding="utf-8")) if a["status"] == "open"]
        self.assertEqual(open_ids, real_open[:5])

    def test_real_api_errors(self):
        self.assertEqual(tools.lookup_ip("192.0.2.254"), {"error": "not_found"})
        self.assertEqual(tools.get_asset("nas02.ckd.test"), {"error": "not_found"})  # not in assets.json
        with mock.patch.dict(os.environ, {"CK_PRACTICE_KEY": "wrong-key-0000"}):
            result = tools.lookup_ip("203.0.113.45")
        self.assertEqual(result["error"], "not_allowed")
        self.assertIn("403", result["detail"])
        self.assertIn("CK_PRACTICE_KEY", result["detail"])
