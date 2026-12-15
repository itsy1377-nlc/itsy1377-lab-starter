"""The tools the agent can use.

Read tools look things up and change nothing:
    read_alerts   reads the alert file in data/alerts/alerts.json
    lookup_ip     asks the practice API what it knows about an IP address
    get_asset     asks the practice API about one computer (by hostname)

Action tools are local stand-ins. They NEVER touch a real system.
They only add one line to out/actions.jsonl, so you can see what the agent "did":
    open_ticket   lock_account   notify_staff

Every tool returns a dictionary or a list. When something goes wrong, a tool
returns {"error": ...} instead of crashing, so the brain can read it and try
something else.
"""
import inspect
import ipaddress
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

from ckagent.env import require_env

# The project folder (one level up from this file), so paths work from any folder.
ROOT = Path(__file__).resolve().parent.parent
ALERTS_FILE = ROOT / "data" / "alerts" / "alerts.json"
ACTIONS_FILE = ROOT / "out" / "actions.jsonl"

READ_TOOLS = ["read_alerts", "lookup_ip", "get_asset"]
ACTION_TOOLS = ["open_ticket", "lock_account", "notify_staff"]

# A hostname is letters, numbers and dashes, with dots between parts: web01.ckd.test
HOSTNAME_PATTERN = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)*$")


# ---------- Read tools ----------

def read_alerts(status="open", limit=10):
    """Return up to `limit` alerts with the given status ("open" or "closed")."""
    # Set up
    try:
        with open(ALERTS_FILE, encoding="utf-8") as file:
            alerts = json.load(file)
    except FileNotFoundError:
        return {"error": "file_not_found", "detail": "data/alerts/alerts.json is missing"}
    except json.JSONDecodeError:
        return {"error": "bad_json", "detail": "data/alerts/alerts.json is not valid JSON"}
    # Convert: the model may send the number as text, like "5"
    try:
        limit = max(1, min(int(limit), 50))  # keep it between 1 and 50
    except (TypeError, ValueError):
        limit = 10
    # Build the result
    found = []
    # Repeat for each item
    for alert in alerts:
        # Decide
        if alert.get("status") == status:
            found.append({
                "id": alert.get("id"),
                "rule": alert.get("rule"),
                # A few alerts have no severity on purpose (messy data).
                "severity": alert.get("severity", "unknown"),
                "src_ip": alert.get("src_ip"),
                "user": alert.get("user"),
                "host": alert.get("host"),
                "summary": alert.get("summary"),
            })
        if len(found) >= limit:
            break
    # Return
    return found


def api_get(path):
    """GET one JSON file from the practice API. Returns a dict, never crashes."""
    # Set up
    base_url = require_env("CK_API_BASE_URL").rstrip("/")
    headers = {"X-CK-Practice-Key": require_env("CK_PRACTICE_KEY")}
    # Call the tool
    try:
        reply = requests.get(base_url + path, headers=headers, timeout=10)
    except requests.RequestException as error:
        return {"error": "network", "detail": type(error).__name__}
    # Check the result
    if reply.status_code == 404:
        return {"error": "not_found"}
    if reply.status_code in (401, 403):
        # The practice API answers 403 when the X-CK-Practice-Key header is missing or wrong.
        return {"error": "not_allowed", "detail": f"The practice API refused the request ({reply.status_code}). "
                "Check that CK_PRACTICE_KEY matches the key in the Week 6 announcement."}
    if reply.status_code == 429:
        # Retry-After says how many seconds to wait before asking again.
        return {"error": "rate_limited", "retry_after": reply.headers.get("Retry-After", "60")}
    if reply.status_code != 200:
        return {"error": f"http_{reply.status_code}"}
    try:
        return reply.json()
    except ValueError:
        return {"error": "bad_json"}


def lookup_ip(ip):
    """Look up what the practice API knows about one IP address."""
    # Check the input first. A bad "IP" like "../../admin" must never reach the URL.
    try:
        clean_ip = str(ipaddress.ip_address(str(ip).strip()))
    except ValueError:
        return {"error": "not_an_ip", "detail": "That is not an IP address."}
    # Call the tool
    return api_get(f"/v1/ip/{clean_ip}.json")


def get_asset(hostname):
    """Look up one computer by its hostname, like web01.ckd.test."""
    # Check the input first, for the same reason as lookup_ip.
    clean_name = str(hostname).strip().lower()
    if not HOSTNAME_PATTERN.match(clean_name):
        return {"error": "bad_hostname", "detail": "That is not a hostname."}
    # Call the tool
    return api_get(f"/v1/assets/{clean_name}.json")


# ---------- Action tools (local stand-ins only) ----------

def record_action(action, details):
    """Add one JSON line to out/actions.jsonl. This is all an action tool does."""
    # Set up
    ACTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "action": action,
        "details": details,
        "note": "practice only: no real system was changed",
    }
    # Update: "a" means add to the end of the file
    with open(ACTIONS_FILE, "a", encoding="utf-8") as file:
        file.write(json.dumps(entry) + "\n")
    # Return
    return {"ok": True, "action": action, "logged_to": "out/actions.jsonl"}


def open_ticket(title, details, severity="medium"):
    """Open a help-desk ticket for the IT lead (stand-in)."""
    return record_action("open_ticket", {"title": title, "details": details, "severity": severity})


def lock_account(username, reason):
    """Lock a staff account (stand-in). A ONE-WAY action: hard to undo in real life."""
    return record_action("lock_account", {"username": username, "reason": reason})


def notify_staff(message):
    """Send a warning to all staff (stand-in). A ONE-WAY action: you cannot unsend it."""
    return record_action("notify_staff", {"message": message})


# ---------- The tool list ----------

# Name -> Python function. The loop uses this to call a tool by its name.
TOOLS = {
    "read_alerts": read_alerts,
    "lookup_ip": lookup_ip,
    "get_asset": get_asset,
    "open_ticket": open_ticket,
    "lock_account": lock_account,
    "notify_staff": notify_staff,
}


def tool_spec(name, description, properties, required):
    """Describe one tool in the format OpenAI-compatible models expect."""
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required},
        },
    }


TEXT = {"type": "string"}
TOOL_SPECS = [
    tool_spec("read_alerts", "List alerts from the alert file. Read only.",
              {"status": {"type": "string", "enum": ["open", "closed"]}, "limit": {"type": "integer"}}, []),
    tool_spec("lookup_ip", "Get reputation facts about one IP address. Read only.", {"ip": TEXT}, ["ip"]),
    tool_spec("get_asset", "Get facts about one office computer by hostname. Read only.", {"hostname": TEXT},
              ["hostname"]),
    tool_spec("open_ticket", "Open a ticket for the IT lead.",
              {"title": TEXT, "details": TEXT, "severity": {"type": "string", "enum": ["low", "medium", "high"]}},
              ["title", "details"]),
    tool_spec("lock_account", "Lock a staff account. One-way action.", {"username": TEXT, "reason": TEXT},
              ["username", "reason"]),
    tool_spec("notify_staff", "Send a warning to all staff. One-way action.", {"message": TEXT}, ["message"]),
]


def call_tool(name, args):
    """Call a tool by name. Returns an error dict for unknown tools or wrong arguments."""
    # Decide: is there a tool with this name?
    if name not in TOOLS:
        return {"error": "unknown_tool", "detail": f"There is no tool named {name!r}."}
    tool = TOOLS[name]
    # Check that the arguments fit the function before calling it.
    # bind() raises TypeError for a missing or unknown argument name.
    try:
        inspect.signature(tool).bind(**args)
    except TypeError:
        return {"error": "bad_arguments", "detail": f"Wrong arguments for {name}."}
    # Call the tool
    return tool(**args)
