# Lab 6: Give it tools
# Copper Kettle Dental is a made-up company. All data is fake.
#
# Two tools for your agent:
#     read_failed_logins   reads your analyzer's out/failed_logins.json   (a file tool)
#     lookup_ip            asks the practice API about one IP address     (an API tool)
# A tool gives back a dict or a list. When something goes wrong, it gives back
# {"error": ..., "detail": ...} and never crashes, so the brain can read what happened.
#
# Run the agent from your helper-agent folder:
#     python weeks/week6/lab6_agent.py                  the stand-in brain (my_decisions.json)
#     python weeks/week6/lab6_agent.py --brain real     your own AI model (settings in .env)
# Test your tools:   python weeks/week6/test_lab6_tools.py
# Check your goals:  python weeks/week6/check_goals.py
import ipaddress
import json
import os
import time

import requests

# Set up
FAILED_LOGINS_FILE = "out/failed_logins.json"  # your analyzer writes this (Labs 3 and 4)
TIMEOUT = 10  # seconds to wait for the API before giving up
TRIES = 3  # ask at most 3 times in all when the API says it's busy (429)


# Tool 1 (look): read your analyzer's JSON
def read_failed_logins(min_count=20):
    """Return the IPs with min_count or more failed logins, most first: [{"ip": ..., "fails": n}, ...]."""
    # TODO Step 3: a model may send the number as text, like "20". Turn it into a number with int().
    #              If that raises TypeError or ValueError, give back {"error": "bad_arguments", "detail": ...}
    # TODO Step 3: open FAILED_LOGINS_FILE and json.load() it. It's a dict: {"203.0.113.45": 240, ...}
    #              No file? Give back {"error": "file_not_found", "detail": ...} that says to run the analyzer.
    #              Not valid JSON (json.JSONDecodeError)? Give back {"error": "bad_json", "detail": ...}
    # TODO Step 3: make a list of {"ip": ip, "fails": fails} for each IP with min_count or more fails.
    #              Sort it so the most fails come first, and give it back.
    return {"error": "not_built_yet"}


# Tool 2 (look): ask the practice API about one IP address
def lookup_ip(ip):
    """Return what the practice API knows about one IP address, or an error dict. Never crash."""
    # Set up: the address and the key come from .env (or a Codespaces secret), never from code.
    base_url = os.environ.get("CK_API_BASE_URL", "").strip().rstrip("/")
    key = os.environ.get("CK_PRACTICE_KEY", "").strip()
    if not base_url or not key:
        return {"error": "missing_setting", "detail": "Add CK_API_BASE_URL and CK_PRACTICE_KEY to your .env file."}
    # TODO Step 1: check the input first. ipaddress.ip_address(...) raises ValueError for text that
    #              isn't an IP. Then give back {"error": "not_an_ip", "detail": ...} and don't ask the API.
    # TODO Step 1: the URL is f"{base_url}/v1/ip/{ip}.json". Send the key in the header
    #              "X-CK-Practice-Key". Ask with requests.get(url, headers=..., timeout=TIMEOUT).
    # TODO Step 1: if requests.get raises requests.RequestException (no network, or too slow),
    #              give back {"error": "network", "detail": ...}. Never put the key in a detail.
    # TODO Step 1: 200 means it worked: give back reply.json(). If that raises ValueError,
    #              give back {"error": "bad_json", "detail": ...}
    # TODO Step 2: 404 gives back {"error": "not_found", ...}. 403 gives back {"error": "not_allowed", ...}.
    #              Don't ask again after a 403 or a 404: the answer won't change.
    # TODO Step 2: 429 means the API is busy. Wait the seconds in the Retry-After header (10 if
    #              it's missing) with time.sleep, then ask again. Ask at most TRIES times in all.
    #              Don't wait after the last ask: no ask comes next.
    #              Still busy? Give back {"error": "rate_limited", "detail": ...}
    # TODO Step 2: any other code gives back {"error": f"http_{reply.status_code}", ...}
    return {"error": "not_built_yet"}


# The tool list: each tool's name and its function
TOOLS = {"read_failed_logins": read_failed_logins, "lookup_ip": lookup_ip}


def tool_spec(name, description, properties, required):
    """Describe one tool in the shape OpenAI-compatible models read."""
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required},
        },
    }


# What the brain reads about each tool. A real model picks a tool by these words, so make them clear.
TOOL_SPECS = [
    # TODO Step 4: one tool_spec(...) for read_failed_logins. Its argument min_count is an "integer",
    #              and it isn't required (it has a default).
    # TODO Step 4: one tool_spec(...) for lookup_ip. Its argument ip is a "string", and it's required.
    #              Each description says what the tool does, in a full sentence.
]
