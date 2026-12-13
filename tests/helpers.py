"""Shared test set-up: a temp folder for out/, the fake API, and test settings."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ckagent import safeguards, tools
from tests.fake_api import PRACTICE_KEY, FakeApi

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
SAMPLES = HERE / "samples"


class AgentTestCase(unittest.TestCase):
    """Each test gets its own temp folder, a running fake API, and clean settings.

    Nothing is written to the real out/ folder, and nothing uses the internet.
    """

    def setUp(self):
        # Set up: a temp folder that is deleted after each test
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        # Point every file path at the temp folder or the fixtures
        for target, value in [
            ("ALERTS_FILE", FIXTURES / "alerts.json"),
            ("ACTIONS_FILE", self.temp / "out" / "actions.jsonl"),
        ]:
            patcher = mock.patch.object(tools, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        for target, value in [("STOP_FILE", self.temp / "STOP"), ("LOG_FILE", self.temp / "out" / "agent-log.jsonl")]:
            patcher = mock.patch.object(safeguards, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        # Start the fake API on 127.0.0.1
        self.api = FakeApi().start()
        self.addCleanup(self.api.stop)
        # Test settings only. clear=True drops any real keys from this test run.
        env = {
            "CK_API_BASE_URL": self.api.base_url,
            "CK_PRACTICE_KEY": PRACTICE_KEY,
            "NO_PROXY": "127.0.0.1,localhost",  # talk to the fake API directly, never through a proxy
            "PATH": os.environ.get("PATH", ""),
        }
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def actions(self):
        """Return the lines in the temp out/actions.jsonl (empty list if none)."""
        path = self.temp / "out" / "actions.jsonl"
        if not path.exists():
            return []
        return path.read_text(encoding="utf-8").splitlines()


def settings(**changes):
    """A copy of the safeguard settings with some changes, for one test."""
    result = dict(safeguards.SETTINGS)
    result.update(changes)
    return result
