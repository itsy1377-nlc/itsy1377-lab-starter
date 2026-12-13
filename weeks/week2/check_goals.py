"""Check the 5 goals for Lab 2's count_failures.py.

Run it from your helper-agent folder:

    python weeks/week2/check_goals.py

Each goal prints "ok" or "FAIL" with a short reason. A FAIL is a "not yet":
fix one thing, save, and run this again. This file only reads your script.
It never changes it.
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]  # the helper-agent folder: the script reads data/logs/auth.log from here
SCRIPT = HERE / "count_failures.py"
LOG = PROJECT / "data" / "logs" / "auth.log"
TIMEOUT = 30  # seconds

# Goal 1: one failed line and one Accepted line (both are in data/logs/auth.log).
FAILED_LINE = "Mar  4 01:12:36 web01 sshd[8916]: Failed password for root from 203.0.113.45 port 56977 ssh2"
ACCEPTED_LINE = "Mar  4 20:43:44 vpn01 sshd[44836]: Accepted password for emarsh from 198.51.100.61 port 35264 ssh2"

# Goal 2: messy lines from data/logs/auth.log, and what parse_failed should give back for each.
MESSY = [
    ("Mar  3 01:46:35 web01 sshd[9323]: Failed password for invalid user user from 192.0.2.160 port 59424 ssh2",
     ["user", "192.0.2.160"], "an 'invalid user' line (Lab 1's messy line)"),
    ("Mar  2 22:46:45 vpn01 sshd[21316]:\tFailed password for root from 198.51.100.246 port 59119 ssh2",
     ["root", "198.51.100.246"], "a line with a tab in it (line 81)"),
    ("Mar  4 09:18:45 web01 sshd[10932]: Failed password for invalid user ",
     None, "a line cut short before the user and IP (line 529)"),
    ("Mar  7 07:56:25 web01 sshd[40852]: Failed password for invalid user sysad",
     None, "a line cut short before the IP (line 859)"),
]

# Goal 3: true counts for the whole of data/logs/auth.log (1,978 lines).
# 985 lines say "Failed password". 2 of them are cut short, so 983 failed logins have a user and an IP.
TOTAL_FAILED = 983
IP_COUNT = 93
USER_COUNT = 50
KNOWN_IPS = {"203.0.113.45": 240, "198.51.100.23": 180, "192.0.2.77": 50, "203.0.113.99": 38, "192.0.2.200": 24}
KNOWN_USERS = {"root": 343, "admin": 183, "tbanks": 40, "user": 35, "backup": 20}

# Goal 4: the report for LIMIT = 20. backup has exactly 20, so "more than 20" leaves it out.
LIMIT = 20
FLAGGED_IPS = {"203.0.113.45": 240, "198.51.100.23": 180, "192.0.2.77": 50, "203.0.113.99": 38, "192.0.2.200": 24}
FLAGGED_USERS = {"root": 343, "admin": 183, "tbanks": 40, "user": 35, "temp": 31, "support": 26,
                 "service": 23, "test": 22, "vpn": 22}

# Goal 5 swaps the whole log for these 14 lines from data/logs/auth.log and sets LIMIT = 2.
# One is a backup line, so the print(by_user["backup"]) the lab suggests still works on them.
# The counts and the flags must change to match, so typed-in values can't pass.
SWAP_LINES = [
    "Mar 12 23:10:20 vpn01 sshd[53530]: Failed password for tbanks from 203.0.113.99 port 52111 ssh2",
    "Mar 12 23:10:24 vpn01 sshd[53530]: Failed password for tbanks from 203.0.113.99 port 52111 ssh2",
    "Mar 12 23:10:28 vpn01 sshd[53530]: Failed password for tbanks from 203.0.113.99 port 52111 ssh2",
    "Mar 12 23:10:41 vpn01 sshd[53530]: Connection closed by authenticating user tbanks 203.0.113.99 port 52111 [preauth]",
    "Mar  2 00:47:02 vpn01 sshd[16918]: Failed password for invalid user pi from 198.51.100.246 port 32918 ssh2",
    "Mar  2 00:47:06 vpn01 sshd[16918]: Failed password for invalid user pi from 198.51.100.246 port 32918 ssh2",
    "Mar  2 03:29:52 vpn01 sshd[1663]: Failed password for invalid user backup from 198.51.100.246 port 54220 ssh2",
    "Mar  2 00:21:55 web01 sshd[4547]: Failed password for invalid user demo from 198.51.100.50 port 35903 ssh2",
    "Mar 11 21:39:17 vpn01 sshd[61952]: Failed password for kvaughn from 198.51.100.150 port 38687 ssh2",
    "Mar 11 21:39:38 vpn01 sshd[61832]: Accepted password for kvaughn from 198.51.100.150 port 50864 ssh2",
    "",
    "Mar  3 02:00:25 backup01 CRON[6912]: (root) CMD (/usr/local/bin/nightly-backup.sh)",
    "Mar  4 09:18:45 web01 sshd[10932]: Failed password for invalid user ",
    "Mar 12 23:23:41 vpn01 sshd[47549]: Accepted password for tbanks from 203.0.113.99 port 58205 ssh2",
]
SWAP_LIMIT = 2
SWAP_BY_IP = {"203.0.113.99": 3, "198.51.100.246": 3, "198.51.100.50": 1, "198.51.100.150": 1}
SWAP_BY_USER = {"tbanks": 3, "pi": 2, "backup": 1, "demo": 1, "kvaughn": 1}
SWAP_SUMMARY = "lines=14 failed=8 ips=4 users=5"
SWAP_FLAGS = {("ip", "203.0.113.99", 3), ("ip", "198.51.100.246", 3), ("user", "tbanks", 3)}

# Small format slips in the labels don't count against you: "Flag", extra spaces.
SUMMARY = re.compile(r"^\s*lines\s*=\s*(\d+)\s+failed\s*=\s*(\d+)\s+ips\s*=\s*(\d+)\s+users\s*=\s*(\d+)\s*$", re.I)
FLAG = re.compile(r"^\s*FLAG\s+(ip|user)\s*=\s*(\S+)\s+failed\s*=\s*(\d+)\s*$", re.I)

# Loads the script's functions, calls the ones the checker names, and prints the results as JSON.
# If the report part of the script stops with an error, the functions above it still get checked.
DRIVER = r"""
import contextlib, io, json, sys, traceback
path = sys.argv[1]
calls = json.loads(sys.stdin.read())
space = {"__name__": "count_failures", "__file__": path}

def last_error():
    return (traceback.format_exc().strip().splitlines() or ["(no error text)"])[-1]

results = []
with contextlib.redirect_stdout(io.StringIO()):
    load_error = None
    try:
        exec(compile(open(path, encoding="utf-8").read(), path, "exec"), space)
    except (Exception, SystemExit):
        load_error = last_error()
    for name, args in calls:
        if not callable(space.get(name)):
            results.append({"missing": name, "load_error": load_error})
            continue
        try:
            results.append({"value": space[name](*args)})
        except Exception:
            results.append({"error": last_error(), "name": name, "arg": repr(args[0])[:100] if args else ""})
sys.__stdout__.write(json.dumps(results, default=repr))
"""


def assignment(name):
    """Matches a line like: LIMIT = 20 (at the start of a line)."""
    return re.compile(rf"^{name}\s*=.*$", re.MULTILINE)


def _run(args, source, stdin=""):
    """Run a copy of the script's source text from the project folder. Return its output."""
    with tempfile.TemporaryDirectory() as temp:
        copy = Path(temp) / "count_failures.py"
        copy.write_text(source, encoding="utf-8")
        try:
            result = subprocess.run(
                [sys.executable, *args, str(copy)], input=stdin, cwd=PROJECT,
                capture_output=True, text=True, timeout=TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            raise AssertionError(
                f"count_failures.py ran for more than {TIMEOUT} seconds. Is there a loop that never ends?") from None
    if result.returncode != 0:
        last = (result.stderr.strip().splitlines() or ["(no error text)"])[-1]
        raise AssertionError(f"count_failures.py stopped with an error: {last}")
    return result.stdout


def run(source):
    """Run the script and return its output lines."""
    return [line.rstrip() for line in _run([], source).splitlines() if line.strip()]


def call(source, *calls):
    """Call functions in the script, like call(source, ("parse_failed", [line])). Return their results."""
    results = json.loads(_run(["-c", DRIVER], source, json.dumps(calls)))
    for result in results:
        if "missing" in result:
            if result["load_error"]:
                raise AssertionError(f"count_failures.py stopped with an error before {result['missing']}() "
                                     f"was made: {result['load_error']}")
            raise AssertionError(f"Can't find the function {result['missing']}() in count_failures.py. "
                                 "Keep the def lines from the starter.")
        if "error" in result:
            raise AssertionError(f"{result['name']}() stopped with an error: {result['error']}. "
                                 f"It was given: {result['arg']}")
    return [result["value"] for result in results]


def report(lines):
    """Pick the summary line and the FLAG lines out of the output. Other lines are fine."""
    summary = next((" ".join(f"{k}={v}" for k, v in zip(("lines", "failed", "ips", "users"), m.groups()))
                    for m in map(SUMMARY.match, lines) if m), None)
    flags = [(m.group(1).lower(), m.group(2), int(m.group(3))) for m in map(FLAG.match, lines) if m]
    return summary, flags


def log_lines():
    return LOG.read_text(encoding="utf-8").splitlines()


class Lab2Goals(unittest.TestCase):
    """The 5 goals from the Lab 2 page, in the same order."""

    def setUp(self):
        if not SCRIPT.exists():
            self.fail(f"Can't find {SCRIPT}. Is count_failures.py in weeks/week2?")
        if not LOG.exists():
            self.fail(f"Can't find {LOG}. Run this from your helper-agent folder, with its data folder in place.")
        self.source = SCRIPT.read_text(encoding="utf-8")

    def test_goal_1_parse_failed_reads_a_failed_line(self):
        got_failed, got_accepted = call(self.source, ("parse_failed", [FAILED_LINE]), ("parse_failed", [ACCEPTED_LINE]))
        self.assertEqual(
            got_failed, ["root", "203.0.113.45"],
            f"parse_failed should give back ('root', '203.0.113.45') for the line from 203.0.113.45. "
            f"It gave back: {got_failed!r}",
        )
        self.assertIsNone(
            got_accepted,
            f"parse_failed should give back None for an 'Accepted' line. It gave back: {got_accepted!r}",
        )

    def test_goal_2_parse_failed_handles_messy_lines(self):
        results = call(self.source, *[("parse_failed", [line]) for line, _, _ in MESSY])
        for (line, want, what), got in zip(MESSY, results):
            want_text = "None" if want is None else repr(tuple(want))
            self.assertEqual(
                got, want,
                f"For {what}, parse_failed should give back {want_text}. It gave back: {got!r}",
            )

    def test_goal_3_the_counts_match_the_log(self):
        got = call(self.source, ("count_failures", [log_lines()]))[0]
        self.assertTrue(
            isinstance(got, list) and len(got) == 2 and all(isinstance(d, dict) for d in got),
            f"count_failures should give back 2 dicts: by_ip, by_user. It gave back: {str(got)[:80]}",
        )
        by_ip, by_user = got
        for ip, want in KNOWN_IPS.items():
            self.assertEqual(by_ip.get(ip), want,
                             f"{ip} should have {want} failed logins in by_ip. It has: {by_ip.get(ip)!r}")
        for user, want in KNOWN_USERS.items():
            self.assertEqual(by_user.get(user), want,
                             f"{user} should have {want} failed logins in by_user. It has: {by_user.get(user)!r}")
        self.assertEqual(sum(by_ip.values()), TOTAL_FAILED,
                         f"by_ip should add up to {TOTAL_FAILED} failed logins. It adds up to {sum(by_ip.values())}.")
        self.assertEqual(sum(by_user.values()), TOTAL_FAILED,
                         f"by_user should add up to {TOTAL_FAILED} failed logins. It adds up to {sum(by_user.values())}.")
        self.assertEqual(len(by_ip), IP_COUNT, f"by_ip should have {IP_COUNT} IPs. It has {len(by_ip)}.")
        self.assertEqual(len(by_user), USER_COUNT, f"by_user should have {USER_COUNT} users. It has {len(by_user)}.")

    def test_goal_4_the_report_flags_each_ip_over_the_limit(self):
        match = assignment("LIMIT").search(self.source)
        self.assertTrue(match, "Goal 4 needs the line that starts with 'LIMIT =' in count_failures.py. Put it back.")
        self.assertRegex(match.group(0), rf"^LIMIT\s*=\s*{LIMIT}\b",
                         f"Goal 4 checks the report for LIMIT = {LIMIT}. Set LIMIT back to {LIMIT}.")
        _, flags = report(run(self.source))
        ips = {key: n for kind, key, n in flags if kind == "ip"}
        users = {key: n for kind, key, n in flags if kind == "user"}
        self.assertTrue(flags, "The report printed no FLAG lines yet.")
        self.assertNotIn("backup", users,
                         "backup has exactly 20 failed logins. 'More than 20' leaves it out. Check > and >=.")
        self.assertEqual(
            ips, FLAGGED_IPS,
            f"The report should flag these {len(FLAGGED_IPS)} IPs, each with its count: {FLAGGED_IPS}. It flagged: {ips}",
        )
        self.assertEqual(
            users, FLAGGED_USERS,
            f"The report should flag these {len(FLAGGED_USERS)} users, each with its count: {FLAGGED_USERS}. "
            f"It flagged: {users}",
        )

    def test_goal_5_your_code_finds_the_values(self):
        got = call(self.source, ("count_failures", [SWAP_LINES]))[0]
        self.assertEqual(
            got, [SWAP_BY_IP, SWAP_BY_USER],
            "The checker gave count_failures 14 other lines from the log, but its counts didn't match them. "
            "Some values may be typed in instead of counted by your code.",
        )
        with tempfile.TemporaryDirectory() as temp:
            small_log = Path(temp) / "small.log"
            small_log.write_text("\n".join(SWAP_LINES) + "\n", encoding="utf-8")
            swapped = self.source
            for name, value in (("LOG_FILE", str(small_log)), ("LIMIT", SWAP_LIMIT)):
                pattern = assignment(name)
                self.assertTrue(pattern.search(swapped),
                                f"Goal 5 needs the line that starts with '{name} =' in count_failures.py. Put it back.")
                # Swap only the first one; any later change to the name still runs on the new value.
                swapped = pattern.sub(lambda _, n=name, v=value: f"{n} = {v!r}", swapped, count=1)
            summary, flags = report(run(swapped))
        self.assertEqual(
            (summary, set(flags)), (SWAP_SUMMARY, SWAP_FLAGS),
            "The checker swapped the log for 14 other lines and set LIMIT = 2, but your report didn't change to "
            "match. Some values are typed in instead of found by your code.",
        )


def show_output():
    """Print what count_failures.py prints, so you can compare it with the Lab 2 page."""
    print("Your script printed:")
    try:
        for line in run(SCRIPT.read_text(encoding="utf-8")):
            print("   ", line)
    except (OSError, AssertionError) as problem:
        print("   ", problem)
    print(flush=True)


if __name__ == "__main__":
    show_output()
    unittest.main(verbosity=2)
