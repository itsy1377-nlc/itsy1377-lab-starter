"""Lab 6: run the agent with your 2 tools. Copper Kettle Dental is made up; all data is fake.

Run it from your helper-agent folder:
    python weeks/week6/lab6_agent.py                         stand-in brain: weeks/week6/my_decisions.json
    python weeks/week6/lab6_agent.py --decisions FILE.json   stand-in brain with other decisions
    python weeks/week6/lab6_agent.py --brain real            your own AI model (settings in .env)

It uses the course's agent loop (ckagent/loop.py), the one you read in Lab 5 Part E. That loop
has memory: the brain sees each tool's result before it picks the next step. A real model needs that.

The agent gets 3 tools: your read_failed_logins and lookup_ip, and the course's open_ticket.
Graders run it with the stand-in brain and no key, so keep the stand-in brain working.
You don't need to change this file.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # the helper-agent folder
sys.path.insert(0, str(ROOT))  # so "import ckagent" works when this file is run

from ckagent import tools as course_tools  # noqa: E402
from ckagent.brains import BrainError, OpenAICompatBrain, StandInBrain  # noqa: E402
from ckagent.env import MissingSettingError, load_env  # noqa: E402
from ckagent.loop import run_agent  # noqa: E402

import lab6_tools  # noqa: E402  (your tools, in this folder)

DECISIONS = HERE / "my_decisions.json"
MAX_STEPS = 12  # stop a brain that never says it's done
GOAL = ("Dana asks: read the analyzer's list of IPs with 20 or more failed logins, and look up each one "
        "in the practice API. Open a ticket for each malicious one. Then report what the API said about "
        "each IP, and what you did.")


def use_lab6_tools():
    """Give the course's agent exactly 3 tools: your 2 tools, and the course's open_ticket."""
    ticket_spec = [spec for spec in course_tools.TOOL_SPECS if spec["function"]["name"] == "open_ticket"]
    course_tools.TOOLS = {**lab6_tools.TOOLS, "open_ticket": course_tools.open_ticket}
    course_tools.TOOL_SPECS = list(lab6_tools.TOOL_SPECS) + ticket_spec


def main():
    # Set up: read the command-line options and your settings
    parser = argparse.ArgumentParser(description="Lab 6: the agent with your tools")
    parser.add_argument("--brain", choices=["standin", "real"], default="standin")
    parser.add_argument("--decisions", default=str(DECISIONS), help="canned decisions for the stand-in brain")
    options = parser.parse_args()
    load_env(ROOT / ".env")
    use_lab6_tools()
    # Pick the brain, then run the loop
    try:
        if options.brain == "real":
            brain = OpenAICompatBrain()
        else:
            brain = StandInBrain(options.decisions)
        result = run_agent(brain, GOAL, max_steps=MAX_STEPS)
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
