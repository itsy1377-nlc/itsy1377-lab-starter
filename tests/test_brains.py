"""OpenAICompatBrain: reading sample replies, the request it sends, and HTTP errors.

No provider is ever called: requests.post is replaced with a mock.
"""
import io
import json
from contextlib import redirect_stdout
from unittest import mock

import requests

from ckagent.brains import BrainError, OpenAICompatBrain, StandInBrain, parse_reply
from ckagent.loop import run_agent
from tests.helpers import SAMPLES, AgentTestCase, settings

FAKE_KEY = "fake-llm-key-for-tests-9876"


def sample(name):
    return json.loads((SAMPLES / name).read_text(encoding="utf-8"))


def fake_reply(status, body, headers=None):
    """Make a stand-in for a requests Response."""
    reply = mock.Mock()
    reply.status_code = status
    reply.json.return_value = body
    reply.headers = headers or {}
    return reply


class ParseReplyTest(AgentTestCase):
    def test_groq_tool_call(self):
        self.assertEqual(parse_reply(sample("groq_tool_call.json")),
                         {"tool": "lookup_ip", "args": {"ip": "203.0.113.45"}, "id": "call_d5wg"})

    def test_gemini_tool_call_with_null_content(self):
        decision = parse_reply(sample("gemini_tool_call.json"))
        self.assertEqual(decision["tool"], "read_alerts")
        self.assertEqual(decision["args"], {"status": "open", "limit": 5})

    def test_ollama_tool_call(self):
        decision = parse_reply(sample("ollama_tool_call.json"))
        self.assertEqual(decision["tool"], "open_ticket")
        self.assertEqual(decision["args"]["severity"], "medium")

    def test_two_tool_calls_uses_the_first(self):
        decision = parse_reply(sample("openrouter_two_tool_calls.json"))
        self.assertEqual(decision["tool"], "get_asset")
        self.assertEqual(decision["id"], "call_aa1")

    def test_arguments_as_object_and_missing_id(self):
        decision = parse_reply(sample("object_arguments.json"))
        self.assertEqual(decision, {"tool": "lookup_ip", "args": {"ip": "198.51.100.23"}, "id": "call_1"})

    def test_text_reply_is_final(self):
        self.assertEqual(parse_reply(sample("text_reply.json")),
                         {"final": "Report: 1 real attack (ALRT-0001). Ticket opened."})

    def test_bad_arguments_raise_brain_error(self):
        with self.assertRaises(BrainError):
            parse_reply(sample("bad_arguments.json"))

    def test_empty_reply_raises_brain_error(self):
        for body in [{}, {"choices": []}, None]:
            with self.assertRaises(BrainError):
                parse_reply(body)


class OpenAICompatBrainTest(AgentTestCase):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.dict("os.environ", {
            "LLM_BASE_URL": "https://llm.example.test/v1/",
            "LLM_API_KEY": FAKE_KEY,
            "LLM_MODEL": "example-model",
        })
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_request_shape(self):
        brain = OpenAICompatBrain()
        with mock.patch("ckagent.brains.requests.post", return_value=fake_reply(200, sample("text_reply.json"))) as post:
            brain.decide([{"role": "user", "content": "hi"}], [{"type": "function", "function": {"name": "x"}}])
        args, kwargs = post.call_args
        # The trailing "/" in LLM_BASE_URL does not make a "//"
        self.assertEqual(args[0], "https://llm.example.test/v1/chat/completions")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer " + FAKE_KEY)
        self.assertEqual(set(kwargs["json"]), {"model", "messages", "tools"})  # nothing extra, like tool_choice
        self.assertEqual(kwargs["timeout"], 60)

    def test_no_key_means_no_authorization_header(self):
        # Ollama on your own computer needs no key.
        with mock.patch.dict("os.environ", {"LLM_API_KEY": ""}):
            brain = OpenAICompatBrain()
        with mock.patch("ckagent.brains.requests.post", return_value=fake_reply(200, sample("text_reply.json"))) as post:
            brain.decide([], [])
        self.assertNotIn("Authorization", post.call_args.kwargs["headers"])

    def test_http_errors_are_explained_and_never_show_the_key(self):
        brain = OpenAICompatBrain()
        cases = {
            401: "LLM_API_KEY", 404: "LLM_BASE_URL", 429: "Wait a minute", 400: "tool calling", 500: "Try again later",
        }
        for status, hint in cases.items():
            # Some services repeat the key in the error. It must be masked.
            body = {"error": {"message": f"Invalid API key {FAKE_KEY}"}}
            with mock.patch("ckagent.brains.requests.post", return_value=fake_reply(status, body)):
                with self.assertRaises(BrainError) as caught:
                    brain.decide([], [])
            message = str(caught.exception)
            self.assertIn(str(status), message)
            self.assertIn(hint, message)
            self.assertNotIn(FAKE_KEY, message)
            self.assertIn("****9876", message)

    def test_timeout_is_a_brain_error(self):
        brain = OpenAICompatBrain()
        with mock.patch("ckagent.brains.requests.post", side_effect=requests.Timeout("slow")):
            with self.assertRaises(BrainError) as caught:
                brain.decide([], [])
        self.assertIn("Timeout", str(caught.exception))

    def test_missing_model_setting(self):
        with mock.patch.dict("os.environ", {"LLM_MODEL": ""}):
            with self.assertRaises(Exception) as caught:
                OpenAICompatBrain()
        self.assertIn("LLM_MODEL", str(caught.exception))

    def test_loop_sends_tool_results_back_in_openai_format(self):
        # First reply: call lookup_ip. Second reply: the final report.
        replies = [fake_reply(200, sample("groq_tool_call.json")), fake_reply(200, sample("text_reply.json"))]
        brain = OpenAICompatBrain()
        with mock.patch("ckagent.brains.requests.post", side_effect=replies) as post:
            with redirect_stdout(io.StringIO()):
                result = run_agent(brain, "Check 203.0.113.45", settings=settings())
        self.assertIn("Report:", result["final"])
        second_messages = post.call_args_list[1].kwargs["json"]["messages"]
        assistant, tool_message = second_messages[-2], second_messages[-1]
        self.assertEqual(assistant["tool_calls"][0]["id"], "call_d5wg")
        self.assertEqual(tool_message["role"], "tool")
        self.assertEqual(tool_message["tool_call_id"], "call_d5wg")
        self.assertEqual(json.loads(tool_message["content"])["reputation"], "malicious")
        self.assertNotIn("name", tool_message)  # Groq rejects messages[].name


class StandInBrainFileTest(AgentTestCase):
    def test_bad_decision_file(self):
        path = self.temp / "bad.json"
        path.write_text(json.dumps([{"args": {}}]))
        with self.assertRaises(BrainError):
            StandInBrain(path)

    def test_plain_list_file_works(self):
        path = self.temp / "list.json"
        path.write_text(json.dumps([{"final": "done"}]))
        self.assertEqual(StandInBrain(path).decide([], []), {"final": "done"})
