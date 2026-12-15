# Lab 5: Design the agent
# Copper Kettle Dental is a made-up company. All data is fake.
#
# A small agent with a stand-in brain. The loop: look -> decide -> act -> check.
#
# Run it from your helper-agent folder:
#     python weeks/week5/mini_agent.py                              the example decisions
#     python weeks/week5/mini_agent.py weeks/week5/my_brain.json    your own decisions
# Check your goals:
#     python weeks/week5/check_goals.py
import json
import os
import sys

# Set up
ALERTS_FILE = "data/alerts/alerts.json"
TICKETS_FILE = "out/tickets.jsonl"
STEPS_FILE = "out/steps.jsonl"
DECISIONS_FILE = "weeks/week5/example_decisions.json"
MAX_STEPS = 10  # stop a brain that never says it's done


# The stand-in brain: canned decisions from a JSON file
def load_decisions(path):
    """Return the list of decisions in a JSON file."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    # The file may be a plain list, or {"about": "...", "decisions": [...]}
    if isinstance(data, dict):
        data = data.get("decisions", [])
    return data


# Tool 1 (look): read the alert file
def read_alerts(severity="high", limit=10):
    """Return up to limit open alerts with this severity. "unknown" finds the ones with none."""
    with open(ALERTS_FILE, encoding="utf-8") as f:
        alerts = json.load(f)
    found = []
    for alert in alerts:
        if alert.get("status") == "open" and alert.get("severity", "unknown") == severity:
            found.append({"id": alert["id"], "rule": alert["rule"], "user": alert.get("user"),
                          "summary": alert["summary"]})
        if len(found) >= limit:
            break
    return found


# Tool 2 (act): open a ticket for the IT lead
def open_ticket(alert_id, title, severity="medium"):
    """Add one ticket to the end of out/tickets.jsonl. Return {"ok": True, "ticket": n}."""
    # TODO Step 1: make the out folder if it isn't there: os.makedirs("out", exist_ok=True)
    # TODO Step 1: make a dict with alert_id, title and severity. Add it to the END of
    #              TICKETS_FILE as one line of JSON. Open the file with "a", not "w".
    # TODO Step 1: count the lines in TICKETS_FILE now. That's n, this ticket's number.
    return {"ok": False, "ticket": 0}


# The tool list: each tool's name and its function
TOOLS = {"read_alerts": read_alerts, "open_ticket": open_ticket}


def call_tool(name, args):
    """Call a tool by its name. Return its result, or an error dict. Never crash."""
    # TODO Step 2: a name that isn't in TOOLS gives back {"error": "unknown_tool", "detail": ...}
    # TODO Step 2: args that aren't a dict give back {"error": "bad_arguments", "detail": ...}
    # TODO Step 2: call the tool with TOOLS[name](**args). If that raises TypeError (a missing
    #              or extra argument), give back {"error": "bad_arguments", "detail": ...}
    return {"error": "not_built_yet"}


def short(result):
    """One short line for the screen."""
    text = json.dumps(result)
    return text if len(text) <= 120 else text[:120] + " ..."


def log_step(entry):
    """Add one step to the end of out/steps.jsonl."""
    # TODO Step 4: add entry to the END of STEPS_FILE as one line of JSON.
    pass


# The agent loop
def run_agent(decisions, max_steps=MAX_STEPS):
    """Run the loop until the brain is done. Return {"final": text, "steps": [...]}."""
    steps = []
    # TODO Step 4: start a new step log for this run: make the out folder, then
    #              open(STEPS_FILE, "w", encoding="utf-8").close()
    for step in range(1, max_steps + 1):
        # TODO Step 3, look and decide: if step is past the end of decisions, give back
        #              {"final": "Stopped: the brain ran out of decisions.", "steps": steps}
        # TODO Step 3: decision = decisions[step - 1]. If it has "final", give back
        #              {"final": decision["final"], "steps": steps}
        # TODO Step 3: name = decision.get("tool", ""), args = decision.get("args", {})
        # TODO Step 4: print f"[step {step}] decide: {name} {json.dumps(args)}"
        #              If the decision has a "why", print f"[step {step}] why: {decision['why']}"
        # TODO Step 3, act: result = call_tool(name, args)
        # TODO Step 4, check: print f"[step {step}] result: {short(result)}"
        # TODO Step 3: entry = {"step": step, "tool": name, "args": args, "result": result}.
        #              Add it to steps. (Step 4: also log_step(entry).)
        # TODO Step 3, check: if the result is a dict with "error" in it, stop. Give back
        #              {"final": f"Stopped: step {step} failed with {result['error']}.", "steps": steps}
        pass
    return {"final": f"Stopped: reached the limit of {max_steps} steps.", "steps": steps}


# Run
def main():
    """Load the decisions, run the agent, and print the report."""
    path = sys.argv[1] if len(sys.argv) > 1 else DECISIONS_FILE
    try:
        decisions = load_decisions(path)
    except FileNotFoundError:
        print(f"Can't find {path}. Run this from your helper-agent folder.")
        return
    except json.JSONDecodeError as error:
        print(f"{path} isn't valid JSON yet: {error}")
        return
    result = run_agent(decisions)
    print(f"Done after {len(result['steps'])} tool step(s).")
    print(f"Report: {result['final']}")


if __name__ == "__main__":
    main()
