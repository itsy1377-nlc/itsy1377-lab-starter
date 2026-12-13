"""Brains decide the agent's next step.

Every brain has one method: decide(messages, tools).
It returns one of two things:
    {"tool": "lookup_ip", "args": {"ip": "203.0.113.45"}}   call a tool next
    {"final": "Here is my report..."}                       the job is done

StandInBrain        canned decisions from a JSON file. No network, no key.
OpenAICompatBrain   a real AI model you pick, through any OpenAI-compatible service.
"""
import json
import os

import requests

from ckagent.env import mask, require_env


class BrainError(Exception):
    """Raised when a brain cannot give a usable decision."""


class StandInBrain:
    """A fake brain for practice, tests, and grading.

    It reads a list of decisions from a JSON file and hands them out in order.
    It never uses the network and never needs a key. The same file always
    gives the same run, so tests can count on it.
    """

    def __init__(self, decisions_file):
        # Set up
        with open(decisions_file, encoding="utf-8") as file:
            data = json.load(file)
        # The file may be a plain list, or {"about": "...", "decisions": [...]}
        if isinstance(data, dict):
            data = data.get("decisions", [])
        # Check the result: every decision needs "tool" or "final"
        for number, decision in enumerate(data, start=1):
            if "tool" not in decision and "final" not in decision:
                raise BrainError(f"Decision {number} in {decisions_file} needs a 'tool' or a 'final'.")
        self.decisions = data

    def decide(self, messages, tools):
        # Set up: count the brain's earlier turns to know which decision is next.
        # Counting from the messages (not a counter we keep) means no hidden state.
        step = 0
        for message in messages:
            if message["role"] == "assistant":
                step += 1
        # Decide
        if step >= len(self.decisions):
            return {"final": "Stand-in brain: out of canned decisions."}
        # Return a copy, so the caller cannot change our list by accident
        return dict(self.decisions[step])


# What to tell the student for each HTTP status code the model service sends back.
STATUS_HELP = {
    400: "The service did not accept the request. Check LLM_MODEL, and pick a model that supports tool calling.",
    401: "The service did not accept your key. Check LLM_API_KEY.",
    403: "Your key is not allowed to do this. Check LLM_API_KEY and your account.",
    404: "Not found. Check LLM_BASE_URL and LLM_MODEL.",
    429: "Too many requests. Wait a minute, then try again.",
}


class OpenAICompatBrain:
    """A real AI model, reached through an OpenAI-compatible chat/completions API.

    Settings come from the environment (your .env file or a Codespaces secret):
        LLM_BASE_URL   for example https://api.groq.com/openai/v1
        LLM_API_KEY    your key (may be empty for Ollama on your own computer)
        LLM_MODEL      the model name your provider lists
    """

    def __init__(self, timeout=60):
        self.base_url = require_env("LLM_BASE_URL").rstrip("/")
        # The key may be empty (local models), so we do not require it.
        self.api_key = os.environ.get("LLM_API_KEY", "").strip()
        self.model = require_env("LLM_MODEL")
        # Seconds to wait for an answer. Local models on a laptop can be slow.
        self.timeout = timeout

    def decide(self, messages, tools):
        # Set up
        url = self.base_url + "/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        # We send only the fields every provider in docs/PROVIDERS.md accepts.
        body = {"model": self.model, "messages": messages, "tools": tools}
        # Call the tool (here, the tool is the model service)
        try:
            reply = requests.post(url, json=body, headers=headers, timeout=self.timeout)
        except requests.RequestException as error:
            # Show the kind of error only. The full error text could hold the URL or more.
            raise BrainError(f"Could not reach the model at {self.base_url} ({type(error).__name__}).")
        # Check the result
        if reply.status_code != 200:
            raise BrainError(self.explain_status(reply))
        try:
            data = reply.json()
        except ValueError:
            raise BrainError("The model service sent back something that is not JSON.")
        # Return
        return parse_reply(data)

    def explain_status(self, reply):
        """Turn a bad HTTP answer into a helpful message that never shows the key."""
        help_text = STATUS_HELP.get(reply.status_code, "The service had a problem. Try again later.")
        detail = provider_error_text(reply)
        # Some services repeat part of the key in their error. Hide it if they do.
        if self.api_key:
            detail = detail.replace(self.api_key, mask(self.api_key))
        return f"Model service answered {reply.status_code}. {help_text} {detail}".strip()


def provider_error_text(reply):
    """Get the provider's own short error message, if there is one."""
    try:
        error = reply.json().get("error", "")
    except (ValueError, AttributeError):
        return ""
    # Most providers send {"error": {"message": "..."}}; some send {"error": "..."}
    if isinstance(error, dict):
        error = error.get("message", "")
    # Keep it short so a long error does not flood the screen.
    return f"(Service said: {str(error)[:200]})" if error else ""


def parse_reply(data):
    """Turn a chat/completions reply into a decision for the agent loop."""
    # Get input
    try:
        message = data["choices"][0]["message"]
    except (KeyError, IndexError, TypeError):
        raise BrainError("The model's reply had no message in it.")
    calls = message.get("tool_calls") or []
    # Decide: no tool call means the model thinks the job is done
    if len(calls) == 0:
        return {"final": message.get("content") or ""}
    # We take the first tool call only: the loop does one step at a time.
    call = calls[0]
    function = call.get("function") or {}
    arguments = function.get("arguments") or "{}"
    # Convert: the standard is a JSON string, but some local servers send an object.
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except json.JSONDecodeError:
            raise BrainError("The model sent tool arguments that are not valid JSON.")
    if not isinstance(arguments, dict):
        raise BrainError("The model sent tool arguments that are not a set of name/value pairs.")
    # Return. The "id" lets the model match the tool result to its call.
    return {"tool": function.get("name", ""), "args": arguments, "id": call.get("id") or "call_1"}
