"""End-to-end: the agent runs with the stand-in brain and the fake API. No internet, no key."""
import io
import json
from contextlib import redirect_stdout
from unittest import mock

from ckagent.brains import StandInBrain
from ckagent.loop import run_agent
from tests.helpers import FIXTURES, AgentTestCase, settings

ROOT = FIXTURES.parent.parent


def quiet_run(brain, **options):
    """Run the agent and keep its printed steps, so tests can check them."""
    screen = io.StringIO()
    with redirect_stdout(screen):
        result = run_agent(brain, "Triage the open alerts.", **options)
    return result, screen.getvalue()


class EndToEndTest(AgentTestCase):
    def test_full_run_with_stand_in_brain(self):
        # Set up
        brain = StandInBrain(FIXTURES / "decisions_e2e.json")
        # The model service must never be called in this test.
        with mock.patch("ckagent.brains.requests.post", side_effect=AssertionError("no network")):
            result, screen = quiet_run(brain, settings=settings())
        # Check the result
        self.assertEqual(result["final"], "1 ticket opened for ALRT-0239.")
        tools_used = [step["tool"] for step in result["steps"]]
        self.assertEqual(tools_used, ["read_alerts", "lookup_ip", "get_asset", "open_ticket"])
        # read_alerts found the 3 open alerts, and filled in the missing severity
        alerts = result["steps"][0]["result"]
        self.assertEqual([a["id"] for a in alerts], ["ALRT-0239", "ALRT-0263", "ALRT-0278"])
        self.assertEqual(alerts[1]["severity"], "unknown")
        # lookup_ip and get_asset got answers from the fake API
        self.assertEqual(result["steps"][1]["result"]["reputation"], "unknown")  # the break-in IP
        self.assertEqual(result["steps"][2]["result"]["criticality"], "high")
        # The ticket is one line in out/actions.jsonl
        lines = self.actions()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["action"], "open_ticket")
        # Every step was logged on screen
        self.assertIn("[step 1] decide: read_alerts", screen)
        self.assertIn("[step 4] result:", screen)
        self.assertIn("why: Look first.", screen)

    def test_week5_example_runs(self):
        brain = StandInBrain(ROOT / "weeks" / "week5" / "standin_decisions.json")
        result, _ = quiet_run(brain, settings=settings())
        self.assertIn("Triage done", result["final"])
        self.assertEqual(len(self.actions()), 1)

    def test_step_limit_stops_a_brain_that_never_finishes(self):
        brain = StandInBrain(FIXTURES / "decisions_e2e.json")
        result, _ = quiet_run(brain, settings=settings(), max_steps=2)
        self.assertIn("limit of 2 steps", result["final"])

    def test_stand_in_brain_is_the_same_every_time(self):
        brain = StandInBrain(FIXTURES / "decisions_e2e.json")
        first, _ = quiet_run(brain, settings=settings())
        second, _ = quiet_run(brain, settings=settings())
        self.assertEqual([s["tool"] for s in first["steps"]], [s["tool"] for s in second["steps"]])

    def test_safeguards_are_off_in_the_starter(self):
        # Lab 7 turns them on. Until then, a one-way action runs without asking.
        from ckagent import safeguards
        self.assertFalse(any(safeguards.SETTINGS[name] for name in
                             ["use_allowlist", "dry_run", "ask_before_one_way", "keep_action_log", "use_kill_switch"]))
        brain = StandInBrain(FIXTURES / "decisions_one_way.json")
        ask = mock.Mock(return_value="no")
        result, _ = quiet_run(brain, settings=settings(), ask=ask)
        ask.assert_not_called()
        self.assertEqual(json.loads(self.actions()[0])["action"], "lock_account")

    def test_unknown_tool_is_an_error_not_a_crash(self):
        path = self.temp / "decisions.json"
        path.write_text(json.dumps([{"tool": "delete_everything", "args": {}}, {"final": "ok"}]))
        result, _ = quiet_run(StandInBrain(path), settings=settings())
        self.assertEqual(result["steps"][0]["result"]["error"], "unknown_tool")
        self.assertEqual(self.actions(), [])
