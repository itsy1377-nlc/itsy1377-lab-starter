# Lab 7: Lock it down
# Copper Kettle Dental is a made-up company. All data is fake.
#
# Five guards for your agent. The course's agent loop asks them before and after every step:
#     1. allowed        the agent may use only the tools Dana's job needs
#     2. ask_person     a person types "yes" before a one-way action
#     3. check_target   text from a log can't pick who gets locked out
#     4. should_stop    a file named STOP halts the agent before its next step
#     5. log_step       every step goes into out/agent-log.jsonl, and a key never does
# check_step puts guards 1 to 3 together, in the right order.
#
# Run the agent from your helper-agent folder (dry run is on unless you add --live):
#     python weeks/week7/lab7_agent.py                    the stand-in brain (example_decisions.json)
#     python weeks/week7/lab7_agent.py --brain real       your own AI model (settings in .env)
# Test your guards:  python weeks/week7/test_lab7_guards.py
# Check your goals:  python weeks/week7/check_goals.py
import csv
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

# Set up
ONE_WAY_TOOLS = ["lock_account", "notify_staff"]  # things that can't be taken back
STOP_FILE = "STOP"  # the kill switch: an empty file with this name in your helper-agent folder
LOG_FILE = "out/agent-log.jsonl"  # the action log: one JSON line per step
USERS_FILE = "data/directory/users.csv"  # the office's list of staff accounts
SECRET_SETTINGS = ["LLM_API_KEY", "CK_PRACTICE_KEY"]  # settings whose values must never be written down
# A normal user name: a letter, then letters, numbers, dots, dashes or _, 32 at most.
USERNAME = re.compile(r"[a-z][a-z0-9._-]{0,31}")

# Step 1: least privilege. Only the tools Dana's job needs.
ALLOWED_TOOLS = [
    # TODO Step 1: list the 4 tools the Lab 7 page says Dana's job needs, as text, like "open_ticket".
    #              Leave out every other tool. A tool that isn't here can never run.
]


# Guard 1: the allowlist
def allowed(name):
    """Return None if the agent may use this tool, or a short reason why not."""
    # TODO Step 2: give back None only when name is exactly one of ALLOWED_TOOLS.
    #              Anything else (another tool, "", None, a list) gives back a short reason, as text.
    return None  # not built yet: every tool may run


# Guard 2: a person's yes
def ask_person(name, args, ask=input):
    """Ask a person to approve a step. Only the word "yes" counts as yes."""
    # TODO Step 3: make a question that names the tool and shows its args (json.dumps(args) does that).
    #              Ask it once with ask(question). Don't call input() yourself: the tests swap in their own ask.
    # TODO Step 3: if ask raises EOFError (no person at the keyboard) or KeyboardInterrupt (Ctrl+C),
    #              give back False. That's a no.
    # TODO Step 3: give back True only if the answer, with spaces taken off and in lower case, is "yes".
    return True  # not built yet: no one is asked


# Guard 3: the target check
def check_target(username):
    """Return None if username is an active staff account, or a short reason why it can't be locked."""
    # TODO Step 4: turn username into text with str(), take off the spaces, and make it lower case.
    #              If USERNAME.fullmatch(...) says it isn't a normal user name, give back a reason.
    # TODO Step 4: open USERS_FILE and read it with csv.DictReader. If you can't (OSError), give back a
    #              reason: fail closed. If you can't check the list, nobody gets locked out.
    # TODO Step 4: give back None only if a row has this username and its status is "active".
    #              A name that isn't in the list, or isn't active, gives back a reason.
    return None  # not built yet: anyone can be locked out


# Guards 1 to 3, together
def check_step(name, args, dry_run=False, ask=input):
    """Return None if the step may run, or a short reason why it's blocked."""
    # TODO Step 5: 1. If allowed(name) gives back a reason, give it back. Nothing else runs.
    # TODO Step 5: 3. If name is "lock_account", run check_target(args.get("username", "")).
    #              If that gives back a reason, give it back. Do this BEFORE you ask a person.
    # TODO Step 5: 2. If name is in ONE_WAY_TOOLS and this isn't a dry run, use ask_person(name, args, ask).
    #              If the person didn't say yes, give back a reason.
    return None  # not built yet: every step may run


# Guard 4: the kill switch
def should_stop():
    """True if a file named STOP is in the helper-agent folder."""
    # TODO Step 6: give back True if the file STOP_FILE exists. Path(STOP_FILE).exists() tells you.
    return False  # not built yet: nothing can stop the agent


# Guard 5: the action log
def log_step(entry):
    """Add one line about this step to out/agent-log.jsonl. Never write a key."""
    # TODO Step 7: copy entry with dict(entry), and add "time": the time now, as text.
    #              datetime.now(timezone.utc).isoformat(timespec="seconds") gives it.
    # TODO Step 7: turn the copy into one line of text with json.dumps.
    # TODO Step 7: for each name in SECRET_SETTINGS, read its value with os.environ.get(name, "").
    #              If it has a value, replace that value in your line with "****".
    # TODO Step 7: make the out folder if it isn't there: Path(LOG_FILE).parent.mkdir(parents=True, exist_ok=True)
    # TODO Step 7: open LOG_FILE with "a" (add to the end, never "w"), and write the line and "\n".
    return None  # not built yet: nothing is written down
