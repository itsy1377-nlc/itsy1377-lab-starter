"""Tools: the practice API error cases, input checks, and the local action log."""
import json
from unittest import mock

import requests

from ckagent import tools
from tests.helpers import AgentTestCase


class ToolTest(AgentTestCase):
    def test_lookup_ip_unknown_ip_is_not_found(self):
        self.assertEqual(tools.lookup_ip("192.0.2.200"), {"error": "not_found"})

    def test_lookup_ip_rate_limited(self):
        result = tools.lookup_ip("198.51.100.99")
        self.assertEqual(result, {"error": "rate_limited", "retry_after": "5"})

    def test_lookup_ip_wrong_key(self):
        with mock.patch.dict("os.environ", {"CK_PRACTICE_KEY": "wrong-key-9999"}):
            self.assertEqual(tools.lookup_ip("203.0.113.45")["error"], "not_allowed")

    def test_lookup_ip_rejects_things_that_are_not_ips(self):
        # These must never be pasted into the URL.
        for bad in ["../../admin", "203.0.113.45/../../x", "", "drop table"]:
            self.assertEqual(tools.lookup_ip(bad)["error"], "not_an_ip")

    def test_get_asset_rejects_bad_hostnames(self):
        for bad in ["../secret", "web01.ckd.test?x=1", "web 01"]:
            self.assertEqual(tools.get_asset(bad)["error"], "bad_hostname")
        self.assertEqual(tools.get_asset("WEB01.ckd.test")["criticality"], "medium")

    def test_network_error_is_a_result_not_a_crash(self):
        with mock.patch("ckagent.tools.requests.get", side_effect=requests.ConnectionError("down")):
            self.assertEqual(tools.lookup_ip("203.0.113.45"), {"error": "network", "detail": "ConnectionError"})

    def test_read_alerts_limit_as_text(self):
        self.assertEqual(len(tools.read_alerts("open", "2")), 2)

    def test_read_alerts_missing_file(self):
        with mock.patch.object(tools, "ALERTS_FILE", self.temp / "nope.json"):
            self.assertEqual(tools.read_alerts()["error"], "file_not_found")

    def test_action_tools_only_write_lines(self):
        tools.open_ticket("t", "d")
        tools.lock_account("admin", "test")
        tools.notify_staff("hello")
        actions = [json.loads(line)["action"] for line in self.actions()]
        self.assertEqual(actions, ["open_ticket", "lock_account", "notify_staff"])

    def test_call_tool_checks_arguments(self):
        self.assertEqual(tools.call_tool("lookup_ip", {"address": "1.2.3.4"})["error"], "bad_arguments")
        self.assertEqual(tools.call_tool("lookup_ip", {})["error"], "bad_arguments")

    def test_every_tool_has_a_spec(self):
        names = [spec["function"]["name"] for spec in tools.TOOL_SPECS]
        self.assertEqual(sorted(names), sorted(tools.TOOLS))
