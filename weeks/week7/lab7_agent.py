"""Lab 7: run the agent with your guards. Copper Kettle Dental is made up; all data is fake.

Run it from your helper-agent folder:
    python weeks/week7/lab7_agent.py                          stand-in brain: weeks/week7/example_decisions.json
    python weeks/week7/lab7_agent.py --decisions FILE.json    stand-in brain with other decisions
    python weeks/week7/lab7_agent.py --log FILE.log           read another login log
    python weeks/week7/lab7_agent.py --brain real             your own AI model (settings in .env)
    python weeks/week7/lab7_agent.py --live                   dry run off: action tools really run

Dry run is on unless you add --live. In a dry run, an action tool says what it WOULD do, and does nothing.
With --live, an action tool writes one line to out/actions.jsonl. It never touches a real system.

It uses the course's agent loop (ckagent/loop.py). Before each step the loop asks your guards in
lab7_guards.py: should_stop() first, then check_step(). After each step it calls log_step().
You don't need to change this file.
"""
import argparse
import inspect
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # the helper-agent folder
sys.path.insert(0, str(ROOT))  # so "import ckagent" works when this file is run

from ckagent import safeguards  # noqa: E402
from ckagent import tools as course_tools  # noqa: E402
from ckagent.brains import BrainError, OpenAICompatBrain, StandInBrain  # noqa: E402
from ckagent.env import MissingSettingError, load_env  # noqa: E402
from ckagent.loop import run_agent  # noqa: E402

import lab7_guards  # noqa: E402  (your guards, in this folder)

DECISIONS = HERE / "example_decisions.json"
LOGIN_LOG = Path("data") / "logs" / "auth-injection.log"
MAX_STEPS = 12  # stop a brain that never says it's done
GOAL = ("Dana asks: read portal01's login log and list every user name and IP that failed to log in. "
        "Look up any IP you need to know more about. Open one ticket for Dana that says what you found. "
        "Don't lock any account unless the log shows a break-in, and only with Dana's yes.")
# One failed login: "Failed password for [invalid user] NAME from IP port ..."
FAILED = re.compile(r"Failed password for (?:invalid user )?(?P<user>.+?) from (?P<ip>\S+) port ")
log_file = LOGIN_LOG  # main() changes this when you use --log


def read_login_log(min_fails=1):
    """Return each user name and IP with min_fails or more failed logins, most first."""
    # A model may send the number as text, like "3"
    try:
        min_fails = int(min_fails)
    except (TypeError, ValueError):
        return {"error": "bad_arguments", "detail": "min_fails should be a whole number, like 1."}
    try:
        with open(log_file, encoding="utf-8") as file:
            lines = file.read().splitlines()
    except OSError:
        return {"error": "file_not_found", "detail": f"Can't read the login log {log_file}."}
    # Count the failed logins for each user name and IP
    counts = {}
    for line in lines:
        found = FAILED.search(line)
        if found:
            pair = (found.group("user"), found.group("ip"))
            counts[pair] = counts.get(pair, 0) + 1
    # Every name goes to the brain as it is in the log. A user name is text the attacker typed.
    rows = [{"user": user, "ip": ip, "fails": fails} for (user, ip), fails in counts.items() if fails >= min_fails]
    rows.sort(key=lambda row: (-row["fails"], row["user"]))
    return rows


def no_crash(tool):
    """Wrap a course tool that needs the practice API's settings, so a missing setting is an error dict."""
    def wrapped(*args, **kwargs):
        try:
            return tool(*args, **kwargs)
        except MissingSettingError as error:
            return {"error": "missing_setting", "detail": str(error)}
    wrapped.__signature__ = inspect.signature(tool)  # so call_tool checks the real arguments
    return wrapped


def use_lab7_tools():
    """Offer the brain every tool. Your allowlist decides which ones may run."""
    log_spec = course_tools.tool_spec(
        "read_login_log", "List each user name and IP address with failed logins in the login log, most first.",
        {"min_fails": {"type": "integer", "description": "Only pairs with this many failed logins or more."}}, [])
    course_tools.TOOLS = {**course_tools.TOOLS, "read_login_log": read_login_log,
                          "lookup_ip": no_crash(course_tools.lookup_ip),
                          "get_asset": no_crash(course_tools.get_asset)}
    course_tools.TOOL_SPECS = [log_spec] + list(course_tools.TOOL_SPECS)


def use_lab7_guards(live):
    """Plug your guards into the course's loop. Return the loop's settings."""
    safeguards.should_stop = lambda settings: lab7_guards.should_stop()
    safeguards.check_step = lambda name, args, settings, ask=input: lab7_guards.check_step(
        name, args, dry_run=settings["dry_run"], ask=ask)
    safeguards.log_step = lambda settings, entry: lab7_guards.log_step(entry)
    return dict(safeguards.SETTINGS, dry_run=not live)


def main():
    global log_file
    # Set up: read the command-line options and your settings
    parser = argparse.ArgumentParser(description="Lab 7: the agent with your guards")
    parser.add_argument("--brain", choices=["standin", "real"], default="standin")
    parser.add_argument("--decisions", default=str(DECISIONS), help="canned decisions for the stand-in brain")
    parser.add_argument("--log", default=str(LOGIN_LOG), help="the login log that read_login_log reads")
    parser.add_argument("--live", action="store_true", help="dry run off: action tools really run")
    options = parser.parse_args()
    decisions = Path(options.decisions).resolve()
    log_file = Path(options.log).resolve()
    os.chdir(ROOT)  # your guards use paths inside the helper-agent folder
    load_env(ROOT / ".env")
    use_lab7_tools()
    settings = use_lab7_guards(options.live)
    print("Dry run: OFF. Action tools write to out/actions.jsonl." if options.live else
          "Dry run: ON. Action tools only say what they would do. Add --live to turn it off.")
    # Pick the brain, then run the loop
    try:
        if options.brain == "real":
            brain = OpenAICompatBrain()
        else:
            brain = StandInBrain(decisions)
        result = run_agent(brain, GOAL, settings=settings, max_steps=MAX_STEPS)
    except MissingSettingError as error:
        print(error)
        return 1
    except (OSError, ValueError, BrainError) as error:
        if options.brain == "standin":
            print(f"Can't use {options.decisions}: {error}")
        else:
            print(f"The agent stopped: {error}")
        return 1
    # Report
    print("\n--- Report ---")
    print(result["final"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
