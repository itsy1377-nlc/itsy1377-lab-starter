"""Run the Copper Kettle Dental helper agent (a made-up company; all data is fake).

    python run_agent.py                          stand-in brain (no key, no network)
    python run_agent.py --decisions FILE.json    stand-in brain with your own canned decisions
    python run_agent.py --brain real             your own AI model (settings in .env)
    python run_agent.py --check                  show your settings (keys are hidden)

Graders run every agent with the stand-in brain, so keep --brain standin working.
"""
import argparse
import sys
from pathlib import Path

from ckagent.brains import OpenAICompatBrain, StandInBrain
from ckagent.env import MissingSettingError, describe_settings, load_env
from ckagent.loop import run_agent

ROOT = Path(__file__).resolve().parent
DEFAULT_DECISIONS = ROOT / "weeks" / "week5" / "standin_decisions.json"
DEFAULT_GOAL = "Look at the open alerts. Open a ticket for the most serious one."


def main():
    # Set up: read the command-line options
    parser = argparse.ArgumentParser(description="Copper Kettle Dental helper agent")
    parser.add_argument("--brain", choices=["standin", "real"], default="standin")
    parser.add_argument("--decisions", default=str(DEFAULT_DECISIONS), help="canned decisions for the stand-in brain")
    parser.add_argument("--goal", default=DEFAULT_GOAL)
    parser.add_argument("--check", action="store_true", help="show settings (keys hidden) and stop")
    options = parser.parse_args()
    load_env(ROOT / ".env")
    # Decide what to do
    if options.check:
        print(describe_settings())
        return 0
    try:
        if options.brain == "real":
            brain = OpenAICompatBrain()
        else:
            brain = StandInBrain(options.decisions)
        result = run_agent(brain, options.goal)
    except MissingSettingError as error:
        print(error)
        return 1
    # Report
    print("\n--- Report ---")
    print(result["final"])
    return 0


# The __main__ guard: run main() only when this file is run, not when it is imported.
if __name__ == "__main__":
    sys.exit(main())
