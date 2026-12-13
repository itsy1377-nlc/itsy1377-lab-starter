"""Check the 5 goals for Lab 3's analyzer.py.

Run it from your helper-agent folder:

    python weeks/week3/check_goals.py

Each goal prints "ok" or "FAIL" with a short reason. A FAIL is a "not yet":
fix one thing, save, and run this again. This file only reads your script.
It never changes it. It runs a copy in a temporary folder, so it never
writes to your own out folder either.
"""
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
PROJECT = HERE.parents[1]  # the helper-agent folder: the script reads data/logs/auth.log from here
SCRIPT = HERE / "analyzer.py"
TESTS = HERE / "test_analyzer.py"
LOG = PROJECT / "data" / "logs" / "auth.log"
TIMEOUT = 30  # seconds

# Goal 1: whole lines from data/logs/auth.log, and the (ip, user) parse_line should give back for each.
GOOD = [
    ("Mar  4 01:12:36 web01 sshd[8916]: Failed password for root from 203.0.113.45 port 56977 ssh2",
     ["203.0.113.45", "root"], "a failed login line"),
    ("Mar  4 01:12:36 web01 sshd[8916]: Failed password for root from 203.0.113.45 port 56977 ssh2\n",
     ["203.0.113.45", "root"], "the same line with \\n at the end, as it comes from a file"),
    ("Mar  3 01:46:35 web01 sshd[9323]: Failed password for invalid user user from 192.0.2.160 port 59424 ssh2",
     ["192.0.2.160", "user"], "an 'invalid user' line"),
    ("Mar  2 22:46:45 vpn01 sshd[21316]:\tFailed password for root from 198.51.100.246 port 59119 ssh2",
     ["198.51.100.246", "root"], "a line with a tab in it (line 81)"),
    (" Mar  8 11:50:10 vpn01 sshd[45680]: Failed password for root from 203.0.113.109 port 49928 ssh2",
     ["203.0.113.109", "root"], "a line that starts with a space (line 996)"),
]
# Goal 1 also: lines parse_line must skip, giving back None with no error.
SKIP = [
    ("Mar  4 20:43:44 vpn01 sshd[44836]: Accepted password for emarsh from 198.51.100.61 port 35264 ssh2",
     "an 'Accepted' line (a login that worked)"),
    ("", "a blank line (line 320)"),
    ("Mar  3 19:0", "a line cut short inside its time (line 158)"),
    ("Mar  4 09:18:45 web01 sshd[10932]: Failed password for invalid user ",
     "a failed line cut short before the user (line 529)"),
    ("Mar  7 07:56:25 web01 sshd[40852]: Failed password for invalid user sysad",
     "a failed line cut short before the IP (line 859)"),
    ("Mar  8 03:18:40 vpn01 kernel: [868550.637] eth0: link is down", "a line from another program (line 986)"),
    ("Mar    2  03:29:50  vpn01  sshd[1663]:   Invalid user backup from 198.51.100.246 port 54220",
     "an 'Invalid user' line with odd spacing (line 19)"),
    # The last 2 are made up. The log has no lines like them yet, but a broken log could.
    ("Failed password 123 ssh2", "a line with only 4 parts (made up)"),
    ("Mar  4 01:12:36 web01 sshd[8916]: Failed password for root from 203.0.113.45 port 56x77 ssh2",
     "a line whose port, 56x77, isn't a number (made up)"),
]

# Goals 2 and 5 swap in this small log: 15 lines from data/logs/auth.log, messy ones too.
# The results must change to match, so values typed into the script can't pass.
SWAP_LINES = [
    "Mar 12 23:10:20 vpn01 sshd[53530]: Failed password for tbanks from 203.0.113.99 port 52111 ssh2",
    "Mar 12 23:10:24 vpn01 sshd[53530]: Failed password for tbanks from 203.0.113.99 port 52111 ssh2",
    "Mar 12 23:10:28 vpn01 sshd[53530]: Failed password for tbanks from 203.0.113.99 port 52111 ssh2",
    "Mar 12 23:10:41 vpn01 sshd[53530]: Connection closed by authenticating user tbanks 203.0.113.99 port 52111 [preauth]",
    "Mar  2 00:47:02 vpn01 sshd[16918]: Failed password for invalid user pi from 198.51.100.246 port 32918 ssh2",
    "Mar  2 00:47:06 vpn01 sshd[16918]: Failed password for invalid user pi from 198.51.100.246 port 32918 ssh2",
    "Mar  2 22:46:45 vpn01 sshd[21316]:\tFailed password for root from 198.51.100.246 port 59119 ssh2",
    "Mar  2 00:21:55 web01 sshd[4547]: Failed password for invalid user demo from 198.51.100.50 port 35903 ssh2",
    "Mar 11 21:39:17 vpn01 sshd[61952]: Failed password for kvaughn from 198.51.100.150 port 38687 ssh2",
    "Mar 11 21:39:38 vpn01 sshd[61832]: Accepted password for kvaughn from 198.51.100.150 port 50864 ssh2",
    "",
    "Mar  3 02:00:25 backup01 CRON[6912]: (root) CMD (/usr/local/bin/nightly-backup.sh)",
    "Mar  4 09:18:45 web01 sshd[10932]: Failed password for invalid user ",
    "Mar  7 07:56:25 web01 sshd[40852]: Failed password for invalid user sysad",
    "Mar 12 23:23:41 vpn01 sshd[47549]: Accepted password for tbanks from 203.0.113.99 port 58205 ssh2",
]
SWAP_EVENTS = [
    ["203.0.113.99", "tbanks"], ["203.0.113.99", "tbanks"], ["203.0.113.99", "tbanks"],
    ["198.51.100.246", "pi"], ["198.51.100.246", "pi"], ["198.51.100.246", "root"],
    ["198.51.100.50", "demo"], ["198.51.100.150", "kvaughn"],
]
SWAP_BY_IP = {"203.0.113.99": 3, "198.51.100.246": 3, "198.51.100.50": 1, "198.51.100.150": 1}

# Goal 2: the whole of data/logs/auth.log (1,978 lines). 985 lines say "Failed password";
# 2 of them are cut short, so 983 failed logins have an IP and a user.
TOTAL_FAILED = 983
FIRST_EVENTS = [["198.51.100.50", "demo"], ["198.51.100.246", "pi"], ["198.51.100.246", "pi"]]
LAST_EVENT = ["198.51.100.9", "root"]

# Goal 3: the bootcamp's example events, and what failed_by_ip should give back.
EXAMPLE_EVENTS = [["203.0.113.45", "root"], ["192.0.2.77", "kmori"], ["203.0.113.45", "admin"]]
EXAMPLE_BY_IP = {"203.0.113.45": 2, "192.0.2.77": 1}

# Goal 4: format_report on small dicts, and the report it should give back.
SAMPLE = {"192.0.2.77": 3, "203.0.113.45": 5, "198.51.100.50": 2}
REPORTS = [
    ((SAMPLE, 5), "203.0.113.45: 5 FLAG\n192.0.2.77: 3\n198.51.100.50: 2\nTotal: 10"),
    ((SAMPLE, 3), "203.0.113.45: 5 FLAG\n192.0.2.77: 3 FLAG\n198.51.100.50: 2\nTotal: 10"),
    (({"admin": 1, "root": 4}, 4), "root: 4 FLAG\nadmin: 1\nTotal: 5"),
    (({}, 5), "Total: 0"),
]

# Goal 5: what main() saves for the whole log, with LIMIT = 20.
IP_COUNT = 93
KNOWN_IPS = {"203.0.113.45": 240, "198.51.100.23": 180, "192.0.2.77": 50, "203.0.113.99": 38, "192.0.2.200": 24}
FLAGGED = 5
REPORT = Path("out") / "report.txt"
JSON_OUT = Path("out") / "failed_logins.json"

# Goal 5: the 2 lines the script prints, as the Lab 3 page shows them. Small slips ("found", extra spaces,
# no full stop) don't count against you.
FOUND = re.compile(r"^\s*Found\s+(\d+)\s+failed\s+logins?\s+from\s+(\d+)\s+IPs?\b", re.I)
SAVED = re.compile(r"^\s*Saved\b.*report\.txt.*failed_logins\.json|^\s*Saved\b.*failed_logins\.json.*report\.txt",
                   re.I)

# Goals 1, 2, 3 and 5 also use a log the checker makes at random each time it runs: new IPs, users, ports,
# spacing and lines to skip. The checker knows what it put in each line, so it knows the right answers.
# Values typed into the script can't match them.
NAMES = ["root", "admin", "backup", "deploy", "guest", "oracle", "pi", "test", "ubuntu", "support"]


def random_log(seed=None, odd=False):
    """Return (lines, wants): random log lines, and for each line the [ip, user] it holds, or None.
    odd=True adds made-up broken lines too (a bad port, a short line, a cut-off line), for Goal 1 only."""
    rng = random.Random(int.from_bytes(os.urandom(8), "big") if seed is None else seed)
    ranges = ["192.0.2", "198.51.100", "203.0.113"]

    def ip():
        return f"{rng.choice(ranges)}.{rng.randint(1, 254)}"

    def user():
        made_up = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(3, 8)))
        return rng.choice(NAMES + [made_up])

    def stamp():
        return f"Mar {rng.randint(2, 15):>2} {rng.randint(0, 23):02}:{rng.randint(0, 59):02}:{rng.randint(0, 59):02}"

    def head():
        return f"{stamp()} {rng.choice(['web01', 'vpn01', 'files01'])} sshd[{rng.randint(1000, 65000)}]:"

    def spaced(text):
        """Sometimes add odd spacing: extra spaces, a tab, or a space at the start."""
        roll = rng.random()
        if roll < 0.15:
            return text.replace(" ", "  ", rng.randint(1, 4))
        if roll < 0.25:
            return text.replace("]: ", "]:\t", 1)
        if roll < 0.32:
            return " " + text
        return text

    def failed(the_ip, the_user):
        extra = "invalid user " if rng.random() < 0.3 else ""
        port = rng.randint(1024, 65535)
        return spaced(f"{head()} Failed password for {extra}{the_user} from {the_ip} port {port} ssh2")

    events = []
    burst = ip()  # one busy IP, so the report flags something at LIMIT = 20. Never exactly 20: Goal 4 checks that.
    for _ in range(rng.randint(21, 28)):
        events.append((burst, user()))
    for _ in range(rng.randint(15, 40)):
        events.append((ip(), user()))
    rng.shuffle(events)
    lines = [(failed(*event), event) for event in events]
    skip = [
        lambda: f"{head()} Accepted password for {user()} from {ip()} port {rng.randint(1024, 65535)} ssh2",
        lambda: (f"{head()} Connection closed by authenticating user {user()} {ip()} "
                 f"port {rng.randint(1024, 65535)} [preauth]"),
        lambda: f"{head()} Invalid user {user()} from {ip()} port {rng.randint(1024, 65535)}",
        lambda: "",
        lambda: f"{stamp()} vpn01 kernel: [{rng.randint(1000, 99999)}.{rng.randint(100, 999)}] eth0: link is down",
    ]
    odd_lines = [
        lambda: f"{head()} Failed password for {user()} from {ip()} port {rng.randint(10, 99)}x{rng.randint(10, 99)} ssh2",
        lambda: f"Failed password {rng.randint(1, 999)} ssh2",
        lambda: (lambda whole: whole[:rng.randint(1, whole.index(" from "))])(
            f"{head()} Failed password for invalid user {user()} from {ip()} port 22 ssh2"),
    ]
    if odd:
        skip += odd_lines
    for make in skip + [rng.choice(skip) for _ in range(rng.randint(4, 12))]:
        text = make()
        lines.insert(rng.randint(0, len(lines)), (spaced(text) if text else "", None))
    return [line for line, _ in lines], [list(event) if event else None for _, event in lines]


def counts_of(events):
    counts = {}
    for ip, _ in events:
        counts[ip] = counts.get(ip, 0) + 1
    return counts

# Loads the script's functions, calls the ones the checker names, and prints the results as JSON.
# It loads the script the way an import does (__name__ is "analyzer"), so a main() call behind the
# __main__ guard doesn't run. If code outside a function stops with an error, the functions above it
# still get checked.
DRIVER = r"""
import contextlib, io, json, os, sys, traceback
path = sys.argv[1]
calls = json.loads(sys.stdin.read())
space = {"__name__": "analyzer", "__file__": path}

def last_error():
    return (traceback.format_exc().strip().splitlines() or ["(no error text)"])[-1]

results = []
with contextlib.redirect_stdout(io.StringIO()):
    load_error = None
    try:
        exec(compile(open(path, encoding="utf-8").read(), path, "exec"), space)
    except (Exception, SystemExit):
        load_error = last_error()
    saved = [name for name in ("out/report.txt", "out/failed_logins.json") if os.path.exists(name)]
    for name, args in calls:
        if not callable(space.get(name)):
            results.append({"missing": name, "load_error": load_error})
            continue
        try:
            results.append({"value": space[name](*args)})
        except Exception:
            results.append({"error": last_error(), "name": name, "arg": repr(args[0])[:100] if args else ""})
sys.__stdout__.write(json.dumps({"saved_on_import": saved, "results": results}, default=repr))
"""


def project(temp, source, log_lines=None, tests=None, files=None):
    """Make a small copy of the helper-agent folder in temp: the script, and a log unless log_lines is False.
    files: other logs to add to data/logs, as {name: lines}."""
    root = Path(temp)
    (root / "weeks" / "week3").mkdir(parents=True)
    (root / "weeks" / "week3" / "analyzer.py").write_text(source, encoding="utf-8")
    if tests is not None:
        (root / "weeks" / "week3" / "test_analyzer.py").write_text(tests, encoding="utf-8")
    if log_lines is not False:
        (root / "data" / "logs").mkdir(parents=True)
        if log_lines is None:
            shutil.copyfile(LOG, root / "data" / "logs" / "auth.log")
        else:
            (root / "data" / "logs" / "auth.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
        (root / "data" / "logs" / "small.log").write_text("\n".join(SWAP_LINES) + "\n", encoding="utf-8")
        for name, lines in (files or {}).items():
            (root / "data" / "logs" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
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
            f"analyzer.py ran for more than {TIMEOUT} seconds. Is there a loop that never ends?") from None
    return result.returncode, result.stdout, result.stderr


def last_line(text):
    return (text.strip().splitlines() or ["(no error text)"])[-1]


def run(source, log_lines=None):
    """Run the script as python weeks/week3/analyzer.py. Return (output, error text, saved files)."""
    with tempfile.TemporaryDirectory() as temp:
        root = project(temp, source, log_lines)
        code, out, err = _run(root, [str(Path("weeks") / "week3" / "analyzer.py")])
        saved = {}
        for name in (REPORT, JSON_OUT):
            path = root / name
            saved[name.as_posix()] = path.read_text(encoding="utf-8") if path.is_file() else None
    if code != 0 and "Traceback" in err and log_lines is not False:
        raise AssertionError(f"analyzer.py stopped with an error: {last_line(err)}")
    return out, err, saved


def call(source, *calls, project_log=None, files=None):
    """Call functions in the script, like call(source, ("parse_line", [line])). Return their results."""
    with tempfile.TemporaryDirectory() as temp:
        root = project(temp, source, project_log, files=files)
        code, out, err = _run(root, ["-c", DRIVER, str(Path("weeks") / "week3" / "analyzer.py")], json.dumps(calls))
    if code != 0 or not out.strip():
        raise AssertionError(f"analyzer.py stopped the checker with an error: {last_line(err)}")
    found = json.loads(out)
    for result in found["results"]:
        if "missing" in result:
            if result["load_error"]:
                raise AssertionError(f"analyzer.py stopped with an error before {result['missing']}() "
                                     f"was made: {result['load_error']}")
            raise AssertionError(f"Can't find the function {result['missing']}() in analyzer.py. "
                                 "Keep the def lines from the starter.")
        if "error" in result:
            raise AssertionError(f"{result['name']}() stopped with an error: {result['error']}. "
                                 f"It was given: {result['arg']}")
    return [result["value"] for result in found["results"]], found["saved_on_import"]


def report_lines(text):
    """The lines of a saved report. One \\n at the end is fine."""
    return text[:-1].split("\n") if text.endswith("\n") else text.split("\n")


def check_report(test, text, counts, limit, what):
    """The report holds one line per IP, most fails first, FLAG at limit or more, then the Total line."""
    test.assertIsNotNone(text, f"{what}: analyzer.py didn't save out/report.txt yet.")
    lines = report_lines(text)
    want = {f"{ip}: {n} FLAG" if n >= limit else f"{ip}: {n}" for ip, n in counts.items()}
    test.assertEqual(lines[-1], f"Total: {sum(counts.values())}",
                     f"{what}: the last line of out/report.txt should be 'Total: {sum(counts.values())}'. "
                     f"It's {lines[-1]!r}.")
    test.assertEqual(set(lines[:-1]), want,
                     f"{what}: out/report.txt should have one line per IP, like '203.0.113.45: 240 FLAG', "
                     f"then the Total line. Save the text that format_report gives back. It starts: {lines[:3]}")
    test.assertEqual(len(lines) - 1, len(counts), f"{what}: out/report.txt has a line twice.")
    numbers = [int(line.split(": ")[1].split()[0]) for line in lines[:-1]]
    test.assertEqual(numbers, sorted(numbers, reverse=True),
                     f"{what}: out/report.txt should list the most fails first.")


def check_json(test, text, what):
    test.assertIsNotNone(text, f"{what}: analyzer.py didn't save out/failed_logins.json yet.")
    try:
        return json.loads(text)
    except ValueError:
        raise AssertionError(f"{what}: out/failed_logins.json isn't JSON yet. Save it with "
                             "json.dump(by_ip, f, indent=2).") from None


def check_status(test, out, failed, ips, what):
    """Goal 5: main() prints the Found line with the right numbers, and the Saved line."""
    lines = out.splitlines()
    found = [FOUND.match(line) for line in lines]
    found = [match for match in found if match]
    test.assertTrue(found, f"{what}: analyzer.py should print \"Found {failed} failed logins from {ips} IPs.\" "
                           f"It printed: {out.strip()[:160]!r}. Keep the Found print from the starter.")
    test.assertEqual((int(found[0].group(1)), int(found[0].group(2))), (failed, ips),
                     f"{what}: analyzer.py should print \"Found {failed} failed logins from {ips} IPs.\" "
                     f"It printed: {found[0].group(0).strip()!r}.")
    test.assertTrue(any(SAVED.search(line) for line in lines),
                    f"{what}: analyzer.py should print \"Saved {REPORT.as_posix()} and {JSON_OUT.as_posix()}.\" "
                    f"after it saves both files. It printed: {out.strip()[:160]!r}")


def as_pair(value):
    return list(value) if isinstance(value, (list, tuple)) else value


class Lab3Goals(unittest.TestCase):
    """The 5 goals from the Lab 3 page, in the same order."""

    def setUp(self):
        if not SCRIPT.exists():
            self.fail(f"Can't find {SCRIPT}. Is analyzer.py in weeks/week3?")
        if not LOG.exists():
            self.fail(f"Can't find {LOG}. Run this from your helper-agent folder, with its data folder in place.")
        self.source = SCRIPT.read_text(encoding="utf-8")
        self.lines, self.wants = random_log()
        self.events = [want for want in self.wants if want]
        self.odd_lines, self.odd_wants = random_log(odd=True)

    def test_goal_1_parse_line_reads_and_skips_lines(self):
        results, _ = call(self.source, *[("parse_line", [line]) for line, _, _ in GOOD],
                          *[("parse_line", [line]) for line, _ in SKIP])
        for (line, want, what), got in zip(GOOD, results):
            if as_pair(got) == want[::-1]:
                self.fail(f"For {what}, parse_line gave back the user first: {got!r}. Put the IP first: "
                          "(ip, user), as in the bootcamp. (Lab 2's parse_failed gave (user, ip).)")
            self.assertEqual(as_pair(got), want,
                             f"For {what}, parse_line should give back {tuple(want)!r}. It gave back: {got!r}")
        for (line, what), got in zip(SKIP, results[len(GOOD):]):
            self.assertIsNone(got, f"For {what}, parse_line should give back None. It gave back: {got!r}")
        results, _ = call(self.source, *[("parse_line", [line]) for line in self.odd_lines])
        for line, want, got in zip(self.odd_lines, self.odd_wants, results):
            got = as_pair(got)
            self.assertEqual(got, want,
                             f"The checker made {len(self.odd_lines)} random lines. For the line {line!r}, parse_line "
                             f"should give back {tuple(want) if want else None!r}. It gave back: {got!r}. "
                             "Some values may be typed in instead of found by your code.")

    def test_goal_2_load_events_reads_the_whole_log(self):
        (events, small, made), _ = call(self.source, ("load_events", ["data/logs/auth.log"]),
                                        ("load_events", ["data/logs/small.log"]),
                                        ("load_events", ["data/logs/random.log"]),
                                        files={"random.log": self.lines})
        self.assertIsInstance(events, list, f"load_events should give back a list. It gave back: {str(events)[:80]}")
        events = [as_pair(event) for event in events]
        self.assertNotIn(None, events, "load_events kept a None. Keep only what isn't None.")
        self.assertEqual(len(events), TOTAL_FAILED,
                         f"load_events should find {TOTAL_FAILED} failed logins in data/logs/auth.log. "
                         f"It found {len(events)}.")
        self.assertEqual(events[:3], FIRST_EVENTS,
                         f"load_events should keep the events in file order. The first 3 should be "
                         f"{FIRST_EVENTS}. They are {events[:3]}.")
        self.assertEqual(events[-1], LAST_EVENT, f"The last event should be {LAST_EVENT}. It is {events[-1]}.")
        self.assertEqual(
            [as_pair(event) for event in small or []], SWAP_EVENTS,
            "The checker gave load_events a small file of 15 other lines, but the events didn't match them. "
            "Open the file named by path, not LOG_FILE or a name typed in.")
        self.assertEqual(
            [as_pair(event) for event in made or []], self.events,
            f"The checker made a log of {len(self.lines)} random lines with {len(self.events)} failed logins, "
            "but load_events didn't give back the same events in file order. "
            "Some values may be typed in instead of found by your code.")

    def test_goal_3_failed_by_ip_counts_each_ip(self):
        (example, empty, swap, made), _ = call(self.source, ("failed_by_ip", [EXAMPLE_EVENTS]),
                                               ("failed_by_ip", [[]]), ("failed_by_ip", [SWAP_EVENTS]),
                                               ("failed_by_ip", [self.events]))
        self.assertEqual(example, EXAMPLE_BY_IP,
                         f"For the events {EXAMPLE_EVENTS}, failed_by_ip should give back {EXAMPLE_BY_IP}. "
                         f"It gave back: {example!r}")
        self.assertEqual(empty, {}, f"For no events, failed_by_ip should give back {{}}. It gave back: {empty!r}")
        self.assertEqual(swap, SWAP_BY_IP,
                         f"The checker gave failed_by_ip 8 other events, but the counts didn't match them. "
                         f"It should give back {SWAP_BY_IP}. It gave back: {swap!r}")
        want = counts_of(self.events)
        self.assertEqual(made, want,
                         f"The checker made {len(self.events)} random events, but failed_by_ip didn't count them "
                         f"right. It should give back {want}. It gave back: {made!r}. "
                         "Some values may be typed in instead of counted by your code.")

    def test_goal_4_format_report_builds_the_report(self):
        results, _ = call(self.source, *[("format_report", list(args)) for args, _ in REPORTS])
        for (args, want), got in zip(REPORTS, results):
            shown = f"format_report({args[0]}, {args[1]})"
            self.assertIsInstance(got, str, f"{shown} should give back the report as one string. It gave back: "
                                            f"{got!r}. Build the lines, then return them joined with \"\\n\".")
            self.assertFalse(got.endswith("\n"), f"{shown} gave back a report that ends with \\n. Join the lines "
                                                 "with \"\\n\".join(lines) and add nothing at the end.")
            for name, count in args[0].items():
                if count == args[1] and f"{name}: {count}\n" in got + "\n":
                    self.fail(f"{shown}: {name} has exactly {count} fails, so a limit of {count} flags it. "
                              "FLAG a count that is the limit or more: use >=, not >.")
            self.assertEqual(got, want, f"{shown} should give back {want!r}. It gave back: {got!r}")

    def test_goal_5_the_analyzer_runs_by_itself(self):
        self.assertTrue(re.search(r"^def main\(", self.source, re.MULTILINE),
                        "Can't find def main(): in analyzer.py. Keep the def line from the starter.")
        out, _, saved = run(self.source)
        counts = check_json(self, saved[JSON_OUT.as_posix()], "For data/logs/auth.log")
        self.assertTrue(isinstance(counts, dict) and all(isinstance(n, int) for n in counts.values()),
                        "out/failed_logins.json should hold the dict from failed_by_ip: each IP and its count.")
        for ip, want in KNOWN_IPS.items():
            self.assertEqual(counts.get(ip), want,
                             f"In out/failed_logins.json, {ip} should have {want}. It has {counts.get(ip)!r}.")
        self.assertEqual((len(counts), sum(counts.values())), (IP_COUNT, TOTAL_FAILED),
                         f"out/failed_logins.json should hold {IP_COUNT} IPs and {TOTAL_FAILED} failed logins.")
        check_report(self, saved[REPORT.as_posix()], counts, 20, "For data/logs/auth.log")
        self.assertEqual(saved[REPORT.as_posix()].count(" FLAG"), FLAGGED,
                         f"With LIMIT = 20, out/report.txt should flag {FLAGGED} IPs. Keep LIMIT = 20.")
        check_status(self, out, TOTAL_FAILED, IP_COUNT, "For data/logs/auth.log")

        _, _, swapped = run(self.source, SWAP_LINES)
        self.assertEqual(check_json(self, swapped[JSON_OUT.as_posix()], "For another log"), SWAP_BY_IP,
                         "The checker swapped data/logs/auth.log for 15 other lines, but out/failed_logins.json "
                         "didn't change to match. Some values are typed in instead of found by your code.")
        check_report(self, swapped[REPORT.as_posix()], SWAP_BY_IP, 20,
                     "The checker swapped data/logs/auth.log for 15 other lines")

        want = counts_of(self.events)
        what = f"The checker swapped data/logs/auth.log for {len(self.lines)} random lines"
        out, _, made = run(self.source, self.lines)
        self.assertEqual(check_json(self, made[JSON_OUT.as_posix()], what), want,
                         f"{what}, but out/failed_logins.json didn't change to match. "
                         "Some values may be typed in instead of counted by your code.")
        check_report(self, made[REPORT.as_posix()], want, 20, what)
        check_status(self, out, len(self.events), len(want), what)

        out, err, missing = run(self.source, log_lines=False)
        said = (out + err).strip()
        self.assertNotIn("Traceback", said,
                         f"With no data/logs/auth.log, analyzer.py stopped with a traceback: {last_line(said)}. "
                         "Catch FileNotFoundError in main() and print a short message instead.")
        self.assertIn("auth.log", said,
                      f"With no data/logs/auth.log, analyzer.py should print a short message that names the file. "
                      f"It printed: {said[:120]!r}")
        for name in (REPORT, JSON_OUT):
            self.assertIsNone(missing[name.as_posix()],
                              f"With no data/logs/auth.log, analyzer.py still saved {name.as_posix()}. An empty "
                              "report looks like a quiet night. Stop main() with return before anything is saved.")

        _, saved_on_import = call(self.source)
        self.assertEqual(saved_on_import, [],
                         "Importing analyzer.py ran main(): it saved out/report.txt. Put the main() call at the "
                         "bottom behind if __name__ == \"__main__\":, so tests can import your functions.")


def show_output():
    """Print what analyzer.py prints, and how your own tests did, so you can compare with the Lab 3 page."""
    print("Your analyzer printed:")
    try:
        out, err, saved = run(SCRIPT.read_text(encoding="utf-8"))
        for line in (out + err).strip().splitlines()[:12]:
            print("   ", line)
        report = saved[REPORT.as_posix()]
        if report:
            print("The first lines of out/report.txt:")
            for line in report.splitlines()[:6]:
                print("   ", line)
    except (OSError, AssertionError) as problem:
        print("   ", problem)
    print("Your own tests (python weeks/week3/test_analyzer.py):")
    print("   ", own_tests())
    print(flush=True)


def own_tests():
    """Run test_analyzer.py on a copy and sum it up in one line."""
    if not TESTS.exists():
        return "Can't find weeks/week3/test_analyzer.py yet."
    try:
        with tempfile.TemporaryDirectory() as temp:
            root = project(temp, SCRIPT.read_text(encoding="utf-8"), None, TESTS.read_text(encoding="utf-8"))
            code, out, err = _run(root, [str(Path("weeks") / "week3" / "test_analyzer.py")])
    except (OSError, AssertionError) as problem:
        return str(problem)
    ran = re.search(r"^Ran (\d+) tests?", err, re.MULTILINE)
    if not ran:
        return f"They didn't run: {last_line(err)}"
    status = last_line(err)
    status = status if status.startswith(("OK", "FAILED")) else "see the output above"
    return f"{ran.group(0)}: {status}"


if __name__ == "__main__":
    show_output()
    unittest.main(verbosity=2)
