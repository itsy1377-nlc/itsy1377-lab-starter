"""Safeguards: safety checks the agent loop runs before every step.

In the starter they are ALL OFF. In Lab 7 you turn them on one at a time,
and you write a test that proves each one works.

    1. Allowlist      the agent may use only the tools you name
    2. Dry run        action tools say what they WOULD do, and do nothing
    3. Human approval a person must type "yes" before a one-way action
    4. Action log     every step is written to out/agent-log.jsonl
    5. Kill switch    a file named STOP in the project folder halts the agent
"""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STOP_FILE = ROOT / "STOP"
LOG_FILE = ROOT / "out" / "agent-log.jsonl"

SETTINGS = {
    # 1. Allowlist
    "use_allowlist": False,
    "allowed_tools": ["read_alerts", "lookup_ip", "get_asset", "open_ticket"],
    # 2. Dry run
    "dry_run": False,
    # 3. Human approval for one-way actions (things you cannot take back)
    "ask_before_one_way": False,
    "one_way_tools": ["lock_account", "notify_staff"],
    # 4. Action log
    "keep_action_log": False,
    # 5. Kill switch
    "use_kill_switch": False,
}


def should_stop(settings):
    """Kill switch: True if it is on and a STOP file exists."""
    return settings["use_kill_switch"] and STOP_FILE.exists()


def ask_human(name, args, ask=input):
    """Ask a person to approve a step. Only the word "yes" counts as yes."""
    try:
        answer = ask(f"The agent wants to run {name} with {json.dumps(args)}. Type yes to allow: ")
    except EOFError:
        # No person at the keyboard (for example, a script). Fail closed: say no.
        return False
    return answer.strip().lower() == "yes"


def check_step(name, args, settings, ask=input):
    """Return None if the step may run, or a short reason why it is blocked."""
    # 1. Allowlist
    if settings["use_allowlist"] and name not in settings["allowed_tools"]:
        return f"{name} is not on the allowlist."
    # 3. Human approval. In a dry run nothing really happens, so no need to ask.
    if settings["ask_before_one_way"] and name in settings["one_way_tools"] and not settings["dry_run"]:
        if not ask_human(name, args, ask):
            return "A person did not approve this one-way action."
    return None


def log_step(settings, entry):
    """Action log: add one line about this step to out/agent-log.jsonl."""
    if not settings["keep_action_log"]:
        return
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    entry = dict(entry)  # a copy, so we do not change the caller's dictionary
    entry["time"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(json.dumps(entry) + "\n")
