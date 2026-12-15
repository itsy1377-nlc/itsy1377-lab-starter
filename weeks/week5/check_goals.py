"""Check the 5 goals for Lab 5's mini_agent.py and my_brain.json.

Run it from your helper-agent folder:

    python weeks/week5/check_goals.py

Each goal prints "ok" or "FAIL" with a short reason. A FAIL is a "not yet":
fix one thing, save, and run this again. This file only reads your files.
It never changes them. It runs copies in a temporary folder, so it never
writes to your own out folder either.

Each goal checks one part of your code. To do that, the checker swaps in
its own copy of the other parts. So a bug in open_ticket fails Goal 1 only,
not every goal after it.
"""
import ast
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]  # the helper-agent folder: the script reads data/alerts/alerts.json from here
SCRIPT = HERE / "mini_agent.py"
BRAIN = HERE / "my_brain.json"
ALERTS = PROJECT / "data" / "alerts" / "alerts.json"
TIMEOUT = 30  # seconds
MAX_STEPS = 10

TICKETS = "out/tickets.jsonl"
STEPS = "out/steps.jsonl"
TOOL_ARGS = {"read_alerts": {"severity", "limit"}, "open_ticket": {"alert_id", "title", "severity"}}
NEEDED = {"read_alerts": set(), "open_ticket": {"alert_id", "title"}}
LEVELS = ("low", "medium", "high")

# Goals 3 and 4: the lines the loop prints, as the Lab 5 page shows them. Small slips (no colon,
# capital letters, extra spaces) don't count against you.
DECIDE = re.compile(r"^\s*\[\s*step\s+(\d+)\s*\]\s*decide\b:?\s*(\S*)(.*)$", re.I)
RESULT = re.compile(r"^\s*\[\s*step\s+(\d+)\s*\]\s*result\b:?\s*(.*)$", re.I)
WHY = re.compile(r"^\s*\[\s*step\s+(\d+)\s*\]\s*why\b:?\s*(.*)$", re.I)

# Random words for made-up alerts, tickets and tools. The checker knows what it put in, so it knows
# the right answers. Values typed into the script can't match them.
RULES = ["Many failed logins", "Port scan blocked", "Login outside business hours", "Backup job failed",
         "New device on guest Wi-Fi", "Login from unfamiliar IP", "Disk usage high"]
USERS = ["abello", "creyes", "dkowalski", "gnolan", "jford", "kmori", "lchen", "mlee", "tbanks", None]
WORDS = ["login", "vpn01", "late", "backup", "port", "scan", "night", "files01", "guest", "spray", "web01"]


def rng():
    return random.Random(int.from_bytes(os.urandom(8), "big"))


def random_alerts(r, count=None):
    """A made-up alert file: open and closed alerts, with high, medium, low or no severity."""
    alerts = []
    for n in r.sample(range(1000, 9999), count or r.randint(30, 50)):
        alert = {"id": f"ALRT-{n}", "created": "2026-03-10T09:00:00-05:00", "rule": r.choice(RULES),
                 "src_ip": f"203.0.113.{r.randint(1, 254)}", "user": r.choice(USERS),
                 "host": "vpn01.ckd.test", "status": r.choice(["open", "open", "closed"]),
                 "summary": " ".join(r.choice(WORDS) for _ in range(5))}
        severity = r.choice(["high", "medium", "low", "low", None])
        if severity:
            alert["severity"] = severity
        alerts.append(alert)
    return alerts


def read_alerts_from(alerts, severity="high", limit=10):
    """What the given read_alerts gives back for this alert list."""
    found = []
    for alert in alerts:
        if alert.get("status") == "open" and alert.get("severity", "unknown") == severity:
            found.append({"id": alert["id"], "rule": alert["rule"], "user": alert.get("user"),
                          "summary": alert["summary"]})
        if len(found) >= limit:
            break
    return found


def random_title(r):
    return " ".join(r.choice(WORDS) for _ in range(r.randint(3, 6)))


def random_steps(r, count):
    """count random tool decisions, for a fake brain."""
    steps = []
    for _ in range(count):
        name = r.choice(["read_alerts", "open_ticket", f"tool_{r.randint(100, 999)}"])
        if name == "open_ticket":
            args = {"alert_id": f"ALRT-{r.randint(1000, 9999)}", "title": random_title(r)}
        else:
            args = {"severity": r.choice(LEVELS)}
        steps.append({"tool": name, "args": args, "why": random_title(r)})
    return steps


# Loads the script's functions, swaps in the checker's own parts if asked, calls the ones the checker
# names, and prints the results as JSON. It loads the script the way an import does (__name__ is
# "mini_agent"), so a main() call behind the __main__ guard doesn't run.
DRIVER = r"""
import contextlib, io, json, os, sys, traceback
path = sys.argv[1]
plan = json.loads(sys.stdin.read())
space = {"__name__": "mini_agent", "__file__": path}
sys.argv = [path]  # as if the script were run with no file named

def last_error():
    return (traceback.format_exc().strip().splitlines() or ["(no error text)"])[-1]

def read(name):
    if not os.path.isfile(name):
        return None
    with open(name, encoding="utf-8") as f:
        return f.read()

# The checker's own parts. Goal 2 swaps in these tools, so it checks call_tool alone.
tickets_made = []

def checker_read_alerts(severity="high", limit=10):
    with open("data/alerts/alerts.json", encoding="utf-8") as f:
        alerts = json.load(f)
    found = []
    for alert in alerts:
        if alert.get("status") == "open" and alert.get("severity", "unknown") == severity:
            found.append({"id": alert["id"], "rule": alert["rule"], "user": alert.get("user"),
                          "summary": alert["summary"]})
        if len(found) >= limit:
            break
    return found

def checker_open_ticket(alert_id, title, severity="medium"):
    tickets_made.append({"alert_id": alert_id, "title": title, "severity": severity})
    return {"ok": True, "ticket": len(tickets_made)}

# Goals 3 and 4 swap in this call_tool, so they check the loop alone. It gives back the results the
# checker planned, in order, and keeps a list of every call.
calls_made = []
planned = list(plan.get("results", []))

def checker_call_tool(name, args):
    calls_made.append([name, args])
    return planned.pop(0) if planned else {"ok": True}

out = io.StringIO()
results = []
with contextlib.redirect_stdout(out):
    load_error = None
    before = {name: read(name) for name in ("out/tickets.jsonl", "out/steps.jsonl")}
    try:
        exec(compile(open(path, encoding="utf-8").read(), path, "exec"), space)
    except (Exception, SystemExit):
        load_error = last_error()
    # Importing should run nothing. If it did, note it (Goal 4), then put the files back as they were,
    # so the other goals still check what they check.
    made_on_import = [name for name, text in before.items() if read(name) != text]
    for name, text in before.items():
        if text is None and os.path.exists(name):
            os.remove(name)
        elif text is not None:
            with open(name, "w", encoding="utf-8") as f:
                f.write(text)
    if plan.get("swap") == "tools":
        space["TOOLS"] = {"read_alerts": checker_read_alerts, "open_ticket": checker_open_ticket}
        space["read_alerts"], space["open_ticket"] = checker_read_alerts, checker_open_ticket
    if plan.get("swap") in ("call_tool", "loop"):
        space["call_tool"] = checker_call_tool
    if plan.get("swap") == "loop":
        space["log_step"] = lambda entry: None  # Goal 3 checks the loop, not the step log
    for name, args, kwargs in plan["calls"]:
        if name == "$files":
            results.append({"value": {"tickets": read("out/tickets.jsonl"), "steps": read("out/steps.jsonl")}})
            continue
        if name.startswith("$"):
            results.append({"value": space.get(name[1:], "(not set)")})
            continue
        if not callable(space.get(name)):
            results.append({"missing": name, "load_error": load_error})
            continue
        start = len(out.getvalue())
        try:
            value = space[name](*args, **kwargs)
            results.append({"value": value, "printed": out.getvalue()[start:]})
        except Exception:
            results.append({"error": last_error(), "name": name, "arg": repr(args)[:100]})
sys.__stdout__.write(json.dumps({"made_on_import": made_on_import, "load_error": load_error, "results": results,
                                 "calls_made": calls_made, "tickets_made": tickets_made}, default=repr))
"""


def project(temp, source, alerts=None, tickets=None):
    """Make a small copy of the helper-agent folder in temp: the script, its JSON files and the alerts.
    alerts: a list to save as data/alerts/alerts.json, or None for the real file.
    tickets: lines to put in out/tickets.jsonl before the run, or None for no out folder."""
    root = Path(temp)
    (root / "weeks" / "week5").mkdir(parents=True)
    (root / "weeks" / "week5" / "mini_agent.py").write_text(source, encoding="utf-8")
    for name in HERE.glob("*.json"):
        shutil.copyfile(name, root / "weeks" / "week5" / name.name)
    (root / "data" / "alerts").mkdir(parents=True)
    if alerts is None:
        shutil.copyfile(ALERTS, root / "data" / "alerts" / "alerts.json")
    else:
        (root / "data" / "alerts" / "alerts.json").write_text(json.dumps(alerts, indent=2), encoding="utf-8")
    if tickets is not None:
        (root / "out").mkdir()
        (root / TICKETS).write_text("".join(json.dumps(t) + "\n" for t in tickets), encoding="utf-8")
    return root


def _run(root, args, stdin=""):
    """Run Python in the copied folder. Return (exit code, output, error text)."""
    try:
        result = subprocess.run(
            [sys.executable, *args], input=stdin, cwd=root, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        raise AssertionError(
            f"Your code ran for more than {TIMEOUT} seconds. Is there a loop that never ends?") from None
    return result.returncode, result.stdout, result.stderr


def last_line(text):
    return (text.strip().splitlines() or ["(no error text)"])[-1]


def call(source, *calls, swap=None, results=None, alerts=None, tickets=None):
    """Call functions in the script, like call(source, ("open_ticket", ["ALRT-1", "A title"], {})).
    Return (the values, what each call printed, the whole driver report)."""
    plan = {"calls": [list(c) for c in calls], "swap": swap, "results": results or []}
    with tempfile.TemporaryDirectory() as temp:
        root = project(temp, source, alerts, tickets)
        code, out, err = _run(root, ["-c", DRIVER, str(Path("weeks") / "week5" / "mini_agent.py")], json.dumps(plan))
    if code != 0 or not out.strip():
        raise AssertionError(f"mini_agent.py stopped the checker with an error: {last_line(err)}")
    report = json.loads(out)
    values, printed = [], []
    for result in report["results"]:
        if "missing" in result:
            if result["load_error"]:
                raise AssertionError(f"mini_agent.py stopped with an error before {result['missing']}() "
                                     f"was made: {result['load_error']}")
            raise AssertionError(f"Can't find the function {result['missing']}() in mini_agent.py. "
                                 "Keep the def lines the starter gives.")
        if "error" in result:
            raise AssertionError(f"{result['name']}() stopped with an error: {result['error']}. "
                                 f"It was given: {result['arg']}")
        values.append(result["value"])
        printed.append(result.get("printed", ""))
    return values, printed, report


def run_script(source, *args):
    """Run python weeks/week5/mini_agent.py in a copy. Return its output."""
    with tempfile.TemporaryDirectory() as temp:
        root = project(temp, source)
        code, out, err = _run(root, [str(Path("weeks") / "week5" / "mini_agent.py"), *args])
    if code != 0 and "Traceback" in err:
        raise AssertionError(f"mini_agent.py stopped with an error: {last_line(err)}")
    return out + err


def json_lines(test, text, name, what):
    """The lines of a .jsonl file, each read as JSON."""
    test.assertIsNotNone(text, f"{what}: mini_agent.py didn't save {name}.")
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            found.append(json.loads(line))
        except ValueError:
            test.fail(f"{what}: line {number} of {name} isn't JSON: {line[:80]!r}. Write each one with "
                      "json.dumps(...) and a \"\\n\" at the end.")
    return found


# Goal 5: words that say an alert was skipped, and words that give a reason.
SKIPPED = r"\bskip|\bleft\b|\balone\b|\bno ticket\b|\bdidn'?t\b|\bdid not\b|\bnot open|\bignor|\bwithout a ticket\b"
REASON = (r"\bbecause\b|\bso\b|\bsince\b|\bcould\b|\bmay\b|\bmight\b|\bunder\b|\bover\b|\bmeans\b|\blooks\b"
          r"|\bseems\b|\blikely\b|\brisk|\battack|\bnormal\b|\blimit\b")


def what_final_says_about(final, alert_id, ids):
    """The sentences of a final report about one alert: the one that names it, and the ones after it,
    up to the next sentence that names another alert."""
    about, mine = [], False
    for sentence in re.split(r"(?<=[.!?])\s+", final):
        named = [x for x in ids if x in sentence]
        if named:
            mine = alert_id in named
        if mine:
            about.append(sentence)
    return " ".join(about)


def has_main_guard(source):
    """True if the script's last top-level statement is: if __name__ == "__main__": main(), after def main()."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    if not tree.body:
        return False
    last = tree.body[-1]
    test = getattr(last, "test", None)
    sides = ([test.left, *test.comparators] if isinstance(test, ast.Compare) and len(test.ops) == 1
             and isinstance(test.ops[0], ast.Eq) else [])
    names = [x.id for x in sides if isinstance(x, ast.Name)]
    texts = [x.value for x in sides if isinstance(x, ast.Constant)]
    calls_main = any(isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                     and isinstance(n.value.func, ast.Name) and n.value.func.id == "main"
                     and not n.value.args and not n.value.keywords for n in last.body) \
        if isinstance(last, ast.If) else False
    main_first = any(isinstance(n, ast.FunctionDef) and n.name == "main" for n in tree.body[:-1])
    return isinstance(last, ast.If) and names == ["__name__"] and texts == ["__main__"] and calls_main and main_first


def same_step(got, want):
    """A step the loop gave back or logged: the 4 fields must match. Extra fields are fine."""
    return isinstance(got, dict) and all(got.get(key) == want[key] for key in ("step", "tool", "args", "result"))


def plan_steps(decisions, results, max_steps=MAX_STEPS):
    """What a right loop does with these decisions and these tool results: (calls, steps, how it ends).
    How it ends: ("final", text), ("error", code), ("limit", max_steps) or ("out", None)."""
    calls, steps = [], []
    results = list(results)
    for step in range(1, max_steps + 1):
        if step > len(decisions):
            return calls, steps, ("out", None)
        decision = decisions[step - 1]
        if "final" in decision:
            return calls, steps, ("final", decision["final"])
        result = results.pop(0) if results else {"ok": True}
        calls.append([decision["tool"], decision["args"]])
        steps.append({"step": step, "tool": decision["tool"], "args": decision["args"], "result": result})
        if isinstance(result, dict) and "error" in result:
            return calls, steps, ("error", result["error"])
    return calls, steps, ("limit", max_steps)


class Lab5Goals(unittest.TestCase):
    """The 5 goals on the Lab 5 page."""

    maxDiff = 600

    def setUp(self):
        if not SCRIPT.exists():
            self.fail(f"Can't find {SCRIPT}. Run this from your helper-agent folder.")
        if not ALERTS.exists():
            self.fail(f"Can't find {ALERTS}. Run this from your helper-agent folder, with its data folder in place.")
        self.source = SCRIPT.read_text(encoding="utf-8")
        self.r = rng()

    # ---------- Goal 1 ----------
    def test_goal_1_open_ticket_saves_a_ticket(self):
        r = self.r
        first = (f"ALRT-{r.randint(1000, 9999)}", random_title(r))
        second = (f"ALRT-{r.randint(1000, 9999)}", random_title(r), r.choice(LEVELS))
        folder = (f"The out folder wasn't there yet, so open_ticket couldn't save {TICKETS}. Make the folder "
                  "first with os.makedirs(\"out\", exist_ok=True).")
        try:
            (one, two, files), _, _ = call(self.source, ("open_ticket", list(first), {}),
                                           ("open_ticket", list(second), {}), ("$files", [], {}))
        except AssertionError as error:
            self.fail(f"{error} {folder}" if "FileNotFoundError" in str(error) else str(error))
        if files["tickets"] is None:
            self.fail(f"open_ticket didn't save {TICKETS}. {folder}")
        saved = json_lines(self, files["tickets"], TICKETS, "After 2 tickets")
        self.assertEqual(len(saved), 2, f"After 2 tickets, {TICKETS} should have 2 lines. It has {len(saved)}. "
                                        "Open the file with \"a\" (add to the end), not \"w\".")
        for got, number in ((one, 1), (two, 2)):
            self.assertTrue(isinstance(got, dict) and got.get("ok") is True and got.get("ticket") == number,
                            f"Ticket {number} of a new file: open_ticket should give back "
                            f"{{'ok': True, 'ticket': {number}}}. It gave back: {got!r}. The ticket number is how "
                            f"many lines {TICKETS} has now.")
        wants = [dict(zip(("alert_id", "title"), first), severity="medium"),
                 dict(zip(("alert_id", "title", "severity"), second))]
        for got, want in zip(saved, wants):
            self.assertTrue(isinstance(got, dict) and all(got.get(k) == v for k, v in want.items()),
                            f"Each line of {TICKETS} should hold the ticket's alert_id, title and severity, like "
                            f"{json.dumps(want)}. One holds: {json.dumps(got)[:160]}"
                            + (" With no severity given, use \"medium\"." if want["severity"] == "medium" else ""))

        old = [{"alert_id": f"ALRT-{r.randint(1000, 9999)}", "title": random_title(r), "severity": "low"}
               for _ in range(r.randint(2, 4))]
        third = (f"ALRT-{r.randint(1000, 9999)}", random_title(r))
        (got, files), _, _ = call(self.source, ("open_ticket", list(third), {}), ("$files", [], {}), tickets=old)
        saved = json_lines(self, files["tickets"], TICKETS, f"With {len(old)} tickets already in {TICKETS}")
        self.assertEqual(saved[:len(old)], old,
                         f"{TICKETS} already had {len(old)} tickets, but open_ticket wrote over them. Open the file "
                         "with \"a\" (add to the end), not \"w\". A ticket system never loses old tickets.")
        self.assertEqual(len(saved), len(old) + 1, f"With {len(old)} tickets already there, one more ticket should "
                                                   f"make {len(old) + 1} lines. There are {len(saved)}.")
        self.assertTrue(isinstance(got, dict) and got.get("ok") is True and got.get("ticket") == len(old) + 1,
                        f"With {len(old)} tickets already there, open_ticket should give back "
                        f"{{'ok': True, 'ticket': {len(old) + 1}}}. It gave back: {got!r}. Count the lines in the "
                        "file after you add the new one.")

    # ---------- Goal 2 ----------
    def test_goal_2_call_tool_calls_a_tool_by_name(self):
        r = self.r
        alerts = random_alerts(r)
        level = r.choice(LEVELS + ("unknown",))
        ticket = {"alert_id": f"ALRT-{r.randint(1000, 9999)}", "title": random_title(r), "severity": r.choice(LEVELS)}
        unknown = r.choice(["lock_account", "notify_staff", "delete_alerts", f"tool_{r.randint(100, 999)}"])
        calls = [
            ("call_tool", ["read_alerts", {"severity": level}], {}),
            ("call_tool", ["read_alerts", {"severity": level, "limit": 2}], {}),
            ("call_tool", ["read_alerts", {}], {}),
            ("call_tool", ["open_ticket", ticket], {}),
        ]
        values, _, report = call(self.source, *calls, swap="tools", alerts=alerts)
        reads, limited, plain, made = values
        self.assertEqual(reads, read_alerts_from(alerts, level),
                         f"call_tool(\"read_alerts\", {{\"severity\": \"{level}\"}}) should call read_alerts with "
                         f"severity=\"{level}\" and give back what it gives back. It gave back: {str(reads)[:160]}. "
                         "Call the tool with TOOLS[name](**args).")
        self.assertEqual(limited, read_alerts_from(alerts, level, 2),
                         f"call_tool(\"read_alerts\", {{\"severity\": \"{level}\", \"limit\": 2}}) should pass "
                         f"both arguments on. It gave back {len(limited) if isinstance(limited, list) else limited!r} "
                         "alerts. Use **args, so every argument gets through.")
        self.assertEqual(plain, read_alerts_from(alerts),
                         "call_tool(\"read_alerts\", {}) should call read_alerts with no arguments, so it uses its "
                         f"own defaults. It gave back: {str(plain)[:120]}")
        self.assertEqual(made, {"ok": True, "ticket": 1},
                         f"call_tool(\"open_ticket\", {ticket}) should give back what open_ticket gives back. "
                         f"It gave back: {made!r}")
        for name, args, why, code in (
                (unknown, {"username": "tbanks"}, f"\"{unknown}\" isn't a tool this agent has", "unknown_tool"),
                ("open_ticket", {"alert_id": ticket["alert_id"]}, "open_ticket needs a title, and none was given",
                 "bad_arguments"),
                ("open_ticket", {"alert": ticket["alert_id"], "title": "x"},
                 "open_ticket has no argument named \"alert\"", "bad_arguments"),
                ("read_alerts", ["high"], "the arguments are a list, not a dict", "bad_arguments")):
            hint = {"unknown_tool": "Check that the name is in TOOLS before you call it.",
                    "bad_arguments": "Catch the TypeError that a wrong argument raises, and check that args is a "
                                     "dict."}[code]
            want = f"Here {why}, so call_tool should give back a dict like {{\"error\": \"{code}\", \"detail\": ...}}."
            try:
                (got,), _, report = call(self.source, ("call_tool", [name, args], {}), swap="tools", alerts=alerts)
            except AssertionError as error:
                self.fail(f"{want} It stopped with an error instead: {error} {hint} call_tool should never crash.")
            self.assertTrue(isinstance(got, dict) and got.get("error") == code,
                            f"{want} It gave back: {got!r}. {hint}")
            self.assertTrue(isinstance(got.get("detail"), str) and got["detail"].strip(),
                            f"{want} It gave back {got!r}, with no \"detail\". Add a short \"detail\" that says "
                            "what went wrong, so Dana can see why the step failed.")
            self.assertEqual(report["tickets_made"], [],
                             f"Here {why}, but call_tool still opened a ticket. Give back the error, and don't "
                             "call the tool.")


    # ---------- Goal 3 ----------
    def check_run(self, decisions, results, what, max_steps=None):
        kwargs = {} if max_steps is None else {"max_steps": max_steps}
        try:
            (got,), _, report = call(self.source, ("run_agent", [decisions], kwargs), swap="loop",
                                     results=results, tickets=[])
        except AssertionError as error:
            hint = (" Before you read decisions[step - 1], check that the brain hasn't run out of decisions."
                    if "IndexError" in str(error) else "")
            self.fail(f"{what}: {error}{hint}")
        calls, steps, (how, detail) = plan_steps(decisions, results, max_steps or MAX_STEPS)
        self.assertTrue(isinstance(got, dict) and "final" in got and "steps" in got,
                        f"{what}: run_agent should give back a dict like {{\"final\": ..., \"steps\": [...]}}. "
                        f"It gave back: {str(got)[:120]}")
        made = report["calls_made"]
        if how == "final" and len(made) > len(calls):
            self.fail(f"{what}: run_agent kept going after the brain's \"final\" decision. It called "
                      f"{made[len(calls)][0]} after the brain said it was done. Stop at the first \"final\": "
                      "give back its text.")
        if how == "error" and len(made) > len(calls):
            self.fail(f"{what}: step {len(calls)} gave back {{\"error\": \"{detail}\"}}, but run_agent went on to "
                      "the next step. Check each result: if it has \"error\" in it, stop and say so.")
        if how == "limit" and len(made) != len(calls):
            self.fail(f"{what}: the brain never says it's done, so run_agent should stop after {detail} tool "
                      f"steps (max_steps). It ran {len(made)}.")
        self.assertEqual(made, calls,
                         f"{what}: run_agent should call each tool the brain picks, in order, with its args. "
                         f"It should call: {str(calls)[:200]}. It called: {str(made)[:200]}")
        self.assertTrue(isinstance(got["steps"], list) and len(got["steps"]) == len(steps)
                        and all(same_step(g, w) for g, w in zip(got["steps"], steps)),
                        f"{what}: \"steps\" should hold one dict per tool step, with step, tool, args and result, "
                        f"like {json.dumps(steps[0]) if steps else '[]'}. It holds: {str(got['steps'])[:200]}")
        final = str(got["final"])
        if how == "final":
            self.assertEqual(final, detail, f"{what}: \"final\" should be the brain's final text, {detail!r}. "
                                            f"It's {final!r}.")
        elif how == "error":
            self.assertTrue("stop" in final.lower() and detail in final
                            and re.search(rf"\bstep\s*#?\s*{len(steps)}\b", final, re.I),
                            f"{what}: step {len(steps)} gave back {{\"error\": \"{detail}\"}}. \"final\" should say "
                            f"the agent stopped, which step failed, and the error, like \"Stopped: step {len(steps)} "
                            f"failed with {detail}.\" It's {final!r}.")
        elif how == "limit":
            self.assertTrue("stop" in final.lower() and str(detail) in final and "limit" in final.lower()
                            and "ran out" not in final.lower(),
                            f"{what}: \"final\" should say the agent stopped at the limit, like \"Stopped: reached "
                            f"the limit of {detail} steps.\" It's {final!r}.")
        else:
            self.assertTrue("stop" in final.lower() and "ran out" in final.lower() and "limit" not in final.lower(),
                            f"{what}: the brain ran out of decisions with no \"final\". \"final\" should say the "
                            f"agent stopped, like \"Stopped: the brain ran out of decisions.\" It's {final!r}.")

    def test_goal_3_the_loop_follows_the_brain(self):
        r = self.r
        decisions = random_steps(r, r.randint(2, 5))
        after = random_steps(r, 1)
        text = "Done: " + random_title(r)
        results = [{"ok": True, "n": r.randint(1, 99)} for _ in decisions]
        self.check_run(decisions + [{"final": text}] + after, results,
                       f"A brain with {len(decisions)} tool steps, then a final")
        self.check_run([{"final": text}], [], "A brain that says it's done at once")

        k = r.randint(1, 3)
        decisions = random_steps(r, k + 2) + [{"final": "All done."}]
        code = r.choice(["unknown_tool", "bad_arguments", f"error_{r.randint(10, 99)}"])
        results = [{"ok": True} for _ in range(k - 1)] + [{"error": code, "detail": "made up"}] + [{"ok": True}] * 3
        self.check_run(decisions, results, f"A brain whose step {k} gives back an error")

        forever = random_steps(r, 12)
        limit = r.randint(3, 6)
        self.check_run(forever, [], f"A brain with 12 tool steps and no final, at max_steps={limit}", limit)
        self.check_run(forever, [], "A brain with 12 tool steps and no final, at the default MAX_STEPS")

        short = random_steps(r, r.randint(1, 3))
        self.check_run(short, [], f"A brain with {len(short)} tool steps and no final")
        self.check_run([], [], "A brain with no decisions at all")

    # ---------- Goal 4 ----------
    def check_printed(self, printed, want, decisions, what):
        """The decide, why and result lines for one run, against the steps a right loop takes."""
        lines = printed.splitlines()
        decides = [m for m in map(DECIDE.match, lines) if m]
        shown = [(int(m.group(1)), m.group(2)) for m in decides]
        self.assertEqual(shown, [(w["step"], w["tool"]) for w in want],
                         f"{what}: run_agent should print one decide line per tool step, like "
                         f"\"[step 1] decide: {want[0]['tool']} {json.dumps(want[0]['args'])}\". "
                         f"It printed: {printed.strip()[:240]!r}")
        for m, step in zip(decides, want):
            args = step["args"]
            self.assertTrue(json.dumps(args) in m.group(0) or str(args) in m.group(0),
                            f"{what}: the decide line for step {step['step']} should show its args too: "
                            f"\"[step {step['step']}] decide: {step['tool']} {json.dumps(args)}\". "
                            f"It printed: {m.group(0).strip()!r}")
        whys = {int(m.group(1)): m.group(2).strip() for m in map(WHY.match, lines) if m}
        for step in want:
            why = decisions[step["step"] - 1].get("why")
            if why:
                self.assertEqual(whys.get(step["step"]), why,
                                 f"{what}: step {step['step']} has a \"why\", so run_agent should print "
                                 f"\"[step {step['step']}] why: {why}\" after its decide line. "
                                 f"It printed: {printed.strip()[:240]!r}")
            else:
                self.assertNotIn(step["step"], whys,
                                 f"{what}: step {step['step']} has no \"why\", so it should get no why line. "
                                 "Print the why line only if the decision has one.")
        results = [m for m in map(RESULT.match, lines) if m]
        self.assertEqual([int(m.group(1)) for m in results], [w["step"] for w in want],
                         f"{what}: run_agent should also print one result line per step, after its decide line, like "
                         f"\"[step 1] result: {json.dumps(want[0]['result'])}\". It printed: {printed.strip()[:240]!r}")
        for m, step in zip(results, want):
            res = step["result"]
            self.assertTrue(json.dumps(res)[:60] in m.group(2) or str(res)[:60] in m.group(2),
                            f"{what}: the result line for step {step['step']} should show what the tool gave back, "
                            f"like \"[step {step['step']}] result: {json.dumps(res)}\". It printed: "
                            f"{m.group(0).strip()!r}. Use short(result).")

    def test_goal_4_every_step_is_logged(self):
        r = self.r
        first = random_steps(r, r.randint(3, 5))
        for step in r.sample(first, 2):
            del step["why"]  # some decisions have no why
        results1 = [{"ok": True, "n": r.randint(1, 99)} for _ in first]
        second = random_steps(r, 2)
        k = r.randint(1, 3)
        # The failed step is the last tool step, so a loop that doesn't stop on errors (Goal 3) logs the same steps
        third = random_steps(r, k) + [{"final": "Third run done."}]
        code = r.choice(["unknown_tool", "bad_arguments"])
        results3 = [{"ok": True} for _ in range(k - 1)] + [{"error": code, "detail": "made up"}]
        calls = [("run_agent", [first + [{"final": "First run done."}]], {}), ("$files", [], {}),
                 ("run_agent", [second + [{"final": "Second run done."}]], {}), ("$files", [], {}),
                 ("run_agent", [third], {}), ("$files", [], {})]
        try:
            (one, files1, two, files2, three, files3), printed, report = call(
                self.source, *calls, swap="call_tool", results=results1 + [{"ok": True}] * len(second) + results3)
        except AssertionError as error:
            hint = (" Make the out folder at the top of run_agent, before you start the step log: "
                    "os.makedirs(\"out\", exist_ok=True)." if "FileNotFoundError" in str(error) else "")
            self.fail(f"{error}{hint}")
        _, want1, _ = plan_steps(first, results1)
        _, want2, _ = plan_steps(second, [])
        _, want3, _ = plan_steps(third, results3)
        self.check_printed(printed[0], want1, first, f"A brain with {len(first)} tool steps")

        logged = json_lines(self, files1["steps"], STEPS, f"After a run with {len(first)} tool steps")
        self.assertTrue(len(logged) == len(want1) and all(same_step(g, w) for g, w in zip(logged, want1)),
                        f"After a run with {len(first)} tool steps, {STEPS} should hold {len(first)} lines, one per "
                        f"step, each with step, tool, args and result, like {json.dumps(want1[0])}. "
                        f"It holds {len(logged)}: {str(logged)[:200]}"
                        + (" Open the file with \"a\" in log_step, so each step adds a line." if len(logged) == 1
                           else ""))
        logged = json_lines(self, files2["steps"], STEPS, "After a second run")
        if len(logged) == len(want1) + len(want2):
            self.fail(f"After a second run, {STEPS} still holds the first run's steps too. Start a new step log "
                      "at the top of run_agent: open(STEPS_FILE, \"w\", encoding=\"utf-8\").close()")
        self.assertTrue(len(logged) == len(want2) and all(same_step(g, w) for g, w in zip(logged, want2)),
                        f"After a second run with {len(second)} tool steps, {STEPS} should hold only those "
                        f"{len(second)} steps. It holds: {str(logged)[:200]}")
        self.check_printed(printed[4], want3, third, f"A brain whose step {k} gives back an error")
        logged = json_lines(self, files3["steps"], STEPS, f"After a run whose step {k} failed")
        self.assertTrue(len(logged) == len(want3) and all(same_step(g, w) for g, w in zip(logged, want3)),
                        f"Step {k} gave back {{\"error\": \"{code}\"}}. {STEPS} should hold steps 1 to {k}, the "
                        f"failed step too, so Dana can see what went wrong. It holds: {str(logged)[:200]}. "
                        "Log the step before you stop.")

        (_,), printed, report = call(self.source, ("main", [], {}), swap="call_tool")
        self.assertIsNone(report["load_error"],
                          f"mini_agent.py stops with an error when it loads: {report['load_error']}. "
                          "Python never gets to main(). Fix the line the error names.")
        self.assertEqual(report["made_on_import"], [],
                         "Importing mini_agent.py ran the agent: it saved files in out. Keep the main() call at "
                         "the bottom behind if __name__ == \"__main__\":.")
        self.assertIn("Report:", printed[0],
                      "main() should run the agent and print \"Done after ... tool step(s).\" and \"Report: ...\". "
                      f"It printed: {printed[0].strip()[:200]!r}. Keep main() as the starter gives it.")
        self.assertTrue(has_main_guard(self.source),
                        "python weeks/week5/mini_agent.py should run main(). Keep these 2 lines as the last lines "
                        "of the file, after def main(): if __name__ == \"__main__\": and main() under it.")

    # ---------- Goal 5 ----------
    def test_goal_5_your_brain_does_danas_job(self):
        if not BRAIN.exists():
            self.fail(f"Can't find {BRAIN}. Keep the my_brain.json the starter gives, and fill it in (Part C).")
        try:
            data = json.loads(BRAIN.read_text(encoding="utf-8"), parse_constant=not_json)
        except ValueError as error:
            self.fail(f"my_brain.json isn't valid JSON yet: {error}. Check for a missing comma or quote. "
                      "Compare it with example_decisions.json.")
        decisions = data.get("decisions") if isinstance(data, dict) else data
        self.assertTrue(isinstance(decisions, list) and all(isinstance(d, dict) for d in decisions),
                        "my_brain.json should be in the same shape as example_decisions.json: "
                        "{\"about\": ..., \"decisions\": [ {...}, {...} ]}.")
        self.assertTrue(decisions and decisions[0].get("tool") == "read_alerts"
                        and isinstance(decisions[0].get("args"), dict)
                        and decisions[0]["args"].get("severity") == "unknown",
                        "Step 1 of my_brain.json should look first: read_alerts with {\"severity\": \"unknown\"}. "
                        "That finds the open alerts with no severity, which is Dana's job.")
        alerts = json.loads(ALERTS.read_text(encoding="utf-8"))
        seen, tickets, ticketed = [], 0, set()
        for number, decision in enumerate(decisions, start=1):
            if "final" in decision:
                break
            name, args = decision.get("tool"), decision.get("args", {})
            self.assertIn(name, TOOL_ARGS,
                          f"Step {number} asks for {name!r}. This agent has only 2 tools: read_alerts and "
                          "open_ticket. A one-way action like locking an account is for a person, not this agent.")
            self.assertTrue(isinstance(args, dict) and set(args) <= TOOL_ARGS[name] and NEEDED[name] <= set(args),
                            f"Step {number} gives {name} the args {args!r}. {name} takes "
                            f"{sorted(TOOL_ARGS[name])}, and needs {sorted(NEEDED[name]) or 'none of them'}.")
            why = decision.get("why")
            self.assertTrue(isinstance(why, str) and len(why.split()) >= 3,
                            f"Step {number} has no \"why\" yet, or only a word or two. Say why the brain picks "
                            "this step, so Dana can follow its thinking.")
            if name == "read_alerts":
                try:
                    found = read_alerts_from(alerts, **args)
                except TypeError:
                    found = []
                seen += [a["id"] for a in found if a["id"] not in seen]
            else:
                tickets += 1
                ticketed.add(args["alert_id"])
                self.assertIn(args["alert_id"], seen,
                              f"Step {number} opens a ticket for {args['alert_id']}, but no earlier read_alerts "
                              f"step found it. A brain acts only on what it has looked at. It saw: {seen}")
                self.assertIn(args.get("severity", "medium"), LEVELS,
                              f"Step {number}: a ticket's severity should be low, medium or high. "
                              f"It's {args.get('severity')!r}.")
        else:
            self.fail("my_brain.json never says it's done. End it with a {\"final\": ...} decision: the report "
                      "for Dana.")
        self.assertLessEqual(number - 1, MAX_STEPS,
                             f"my_brain.json has {number - 1} tool steps before its final. The loop stops after "
                             f"{MAX_STEPS}, so it never gets there.")
        missed = [a["id"] for a in read_alerts_from(alerts, "unknown", limit=len(alerts)) if a["id"] not in seen]
        self.assertFalse(missed, f"Dana asked about every open alert with no severity. Your brain read {seen}, "
                                 f"but it never read {missed}. Leave out \"limit\", or make it big enough.")
        self.assertGreaterEqual(tickets, 1, "my_brain.json opens no ticket yet. Dana asked for a ticket for each "
                                            "alert that could be a real attack.")
        final = str(decisions[number - 1]["final"])
        left_out = [alert_id for alert_id in seen if alert_id not in final]
        self.assertFalse(left_out, f"The final report should name every alert the brain looked at, so Dana knows "
                                   f"which ones it skipped, and why. It doesn't name: {left_out}")
        for alert_id in seen:
            about = what_final_says_about(final, alert_id, seen)
            if alert_id in ticketed:
                done = "ticket" in about.lower()
                did = "opened a ticket for it"
            else:
                done = re.search(SKIPPED, about, re.I) is not None
                did = "skipped it (for example, \"I didn't open a ticket\" or \"I left it alone\")"
            self.assertTrue(done and re.search(REASON, about, re.I),
                            f"The final report names {alert_id}, but doesn't yet say what the brain did with it and "
                            f"why. The brain {did}. Say that, and give a reason, like \"because ...\". "
                            f"About {alert_id} it says: {about[:160]!r}")


def not_json(word):
    """Python reads NaN and Infinity, but they aren't JSON, so a brain file with them isn't valid."""
    raise ValueError(f"{word} isn't a JSON value")


def show_output():
    """Print what mini_agent.py prints for the example, so you can compare with the Lab 5 page."""
    print("Your agent printed, with weeks/week5/example_decisions.json:")
    try:
        for line in run_script(SCRIPT.read_text(encoding="utf-8")).strip().splitlines()[:16]:
            print("   ", line)
    except (OSError, AssertionError) as problem:
        print("   ", problem)
    print(flush=True)


if __name__ == "__main__":
    show_output()
    unittest.main(verbosity=2)
