"""Check the 5 goals for Lab 4's analyzer.py and test_analyzer.py.

Run it from your helper-agent folder:

    python weeks/week4/check_goals.py

Each goal prints "ok" or "FAIL" with a short reason. A FAIL is a "not yet":
fix one thing, save, and run this again. This file only reads your files.
It never changes them. It runs copies in a temporary folder, so it never
writes to your own out folder either.
"""
import datetime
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
PROJECT = HERE.parents[1]  # the helper-agent folder: the script reads data/logs/auth-v2.log from here
SCRIPT = HERE / "analyzer.py"
TESTS = HERE / "test_analyzer.py"
LOG = PROJECT / "data" / "logs" / "auth-v2.log"
LOG_NAME = "auth-v2.log"
TIMEOUT = 30  # seconds

# Goal 1: lines from data/logs/auth-v2.log, and the (ip, user) parse_line should give back for each.
GOOD = [
    ("2026-03-12T23:10:20-05:00 host=vpn01 svc=sshd event=auth_failure user=tbanks src=203.0.113.99 port=52111",
     ["203.0.113.99", "tbanks"], "a failed login line"),
    ("2026-03-12T23:10:20-05:00 host=vpn01 svc=sshd event=auth_failure user=tbanks src=203.0.113.99 port=52111\n",
     ["203.0.113.99", "tbanks"], "the same line with \\n at the end, as it comes from a file"),
    ("2026-03-02T00:21:55-06:00 host=web01 svc=sshd event=auth_failure user=demo src=198.51.100.50 port=35903 "
     "user_known=false", ["198.51.100.50", "demo"], "a failed login for a user that doesn't exist (user_known=false)"),
    # Made up: the log keeps its fields in one order, but key=value fields can come in any order.
    ("2026-03-12T23:10:24-05:00 event=auth_failure src=203.0.113.99 user=tbanks port=52111 svc=sshd host=vpn01",
     ["203.0.113.99", "tbanks"], "a failed login line with its fields in a new order (made up)"),
]
# Goal 1 also: lines parse_line must skip, giving back None with no error.
SKIP = [
    ("2026-03-02T00:21:55-06:00 host=web01 svc=sshd event=invalid_user user=demo src=198.51.100.50 port=35903",
     "an invalid_user line (its own auth_failure line comes next, and that's the one to count)"),
    ("2026-03-12T23:23:41-05:00 host=vpn01 svc=sshd event=auth_success user=tbanks src=203.0.113.99 port=58205 "
     "method=password", "an auth_success line (a login that worked)"),
    ("2026-03-12T23:10:41-05:00 host=vpn01 svc=sshd event=conn_closed user=tbanks src=203.0.113.99 port=52111 "
     "stage=preauth", "a conn_closed line with a user"),
    ("2026-03-02T00:00:05-06:00 host=web01 svc=sshd event=conn_closed src=10.20.0.25 port=54420 stage=preauth",
     "a conn_closed line with no user"),
    ("", "a blank line"),
    # The last 2 are made up. The new log has no broken lines yet, but a broken log could.
    ("2026-03-12T23:10:24-05:00 host=vpn01 svc=sshd event=auth_failure user=tbanks",
     "a failed login line cut short before src (made up)"),
    ("2026-03-12T23:10:28-05:00 host=vpn01 svc=sshd event=auth_failure src=203.0.113.99 port=52111",
     "a failed login line with no user field (made up)"),
]

# Goals 2, 3 and 4 swap in this small log: 15 lines from data/logs/auth-v2.log.
# The results must change to match, so values typed into the script can't pass.
SWAP_LINES = [
    "2026-03-12T23:10:20-05:00 host=vpn01 svc=sshd event=auth_failure user=tbanks src=203.0.113.99 port=52111",
    "2026-03-12T23:10:24-05:00 host=vpn01 svc=sshd event=auth_failure user=tbanks src=203.0.113.99 port=52111",
    "2026-03-12T23:10:28-05:00 host=vpn01 svc=sshd event=auth_failure user=tbanks src=203.0.113.99 port=52111",
    "2026-03-12T23:10:41-05:00 host=vpn01 svc=sshd event=conn_closed user=tbanks src=203.0.113.99 port=52111 "
    "stage=preauth",
    "2026-03-02T00:47:00-06:00 host=vpn01 svc=sshd event=invalid_user user=pi src=198.51.100.246 port=32918",
    "2026-03-02T00:47:02-06:00 host=vpn01 svc=sshd event=auth_failure user=pi src=198.51.100.246 port=32918 "
    "user_known=false",
    "2026-03-02T00:47:06-06:00 host=vpn01 svc=sshd event=auth_failure user=pi src=198.51.100.246 port=32918 "
    "user_known=false",
    "2026-03-02T22:46:45-06:00 host=vpn01 svc=sshd event=auth_failure user=root src=198.51.100.246 port=59119",
    "2026-03-02T00:21:55-06:00 host=web01 svc=sshd event=invalid_user user=demo src=198.51.100.50 port=35903",
    "2026-03-02T00:21:55-06:00 host=web01 svc=sshd event=auth_failure user=demo src=198.51.100.50 port=35903 "
    "user_known=false",
    "2026-03-11T21:39:17-05:00 host=vpn01 svc=sshd event=auth_failure user=kvaughn src=198.51.100.150 port=38687",
    "2026-03-11T21:39:38-05:00 host=vpn01 svc=sshd event=auth_success user=kvaughn src=198.51.100.150 port=50864 "
    "method=password",
    "2026-03-02T00:00:05-06:00 host=web01 svc=sshd event=conn_closed src=10.20.0.25 port=54420 stage=preauth",
    "2026-03-05T22:07:49-06:00 host=vpn01 svc=sshd event=auth_failure user=tbanks src=192.0.2.77 port=59529",
    "2026-03-12T23:23:41-05:00 host=vpn01 svc=sshd event=auth_success user=tbanks src=203.0.113.99 port=58205 "
    "method=password",
]
SWAP_EVENTS = [
    ["203.0.113.99", "tbanks"], ["203.0.113.99", "tbanks"], ["203.0.113.99", "tbanks"],
    ["198.51.100.246", "pi"], ["198.51.100.246", "pi"], ["198.51.100.246", "root"],
    ["198.51.100.50", "demo"], ["198.51.100.150", "kvaughn"], ["192.0.2.77", "tbanks"],
]
SWAP_BY_IP = {"203.0.113.99": 3, "198.51.100.246": 3, "198.51.100.50": 1, "198.51.100.150": 1, "192.0.2.77": 1}
# Goal 3: the logins that worked in the small log, and how many failed logins came from each IP before them.
SWAP_WINS = [("198.51.100.150", "kvaughn", 1, None), ("203.0.113.99", "tbanks", 3, None)]
# Goal 3: find_break_ins on the small log, at 3 limits.
SWAP_BREAK_INS = [
    (1, [{"ip": "198.51.100.150", "user": "kvaughn", "fails": 1}, {"ip": "203.0.113.99", "user": "tbanks", "fails": 3}]),
    (3, [{"ip": "203.0.113.99", "user": "tbanks", "fails": 3}]),
    (4, []),
]

# Goal 2: the whole of data/logs/auth-v2.log (1,968 lines). 986 lines say event=auth_failure.
TOTAL_FAILED = 986
INVALID_LINES = 185  # lines that say event=invalid_user
FIRST_EVENTS = [["198.51.100.50", "demo"], ["198.51.100.246", "pi"], ["198.51.100.246", "pi"]]
LAST_EVENT = ["198.51.100.9", "root"]
IP_COUNT = 93
KNOWN_IPS = {"203.0.113.45": 240, "198.51.100.23": 180, "192.0.2.77": 50, "203.0.113.99": 38, "192.0.2.200": 24}
FLAGGED = 5

# Goal 3 also: a made-up log with broken lines, and 2 logins that worked from one IP. Broken lines (no src or
# no user) don't count, and each login that worked from that IP is its own break-in.
EDGE_LINES = [
    "2026-03-03T01:00:00-06:00 host=vpn01 svc=sshd event=auth_failure user=jsmith src=192.0.2.10 port=40001",
    "2026-03-03T01:00:04-06:00 host=vpn01 svc=sshd event=auth_failure user=jsmith src=192.0.2.10 port=40001",
    "2026-03-03T01:00:08-06:00 host=vpn01 svc=sshd event=auth_failure user=jsmith",
    "2026-03-03T01:00:12-06:00 host=vpn01 svc=sshd event=auth_failure src=192.0.2.10 port=40001",
    "",
    "2026-03-03T01:00:20-06:00 host=vpn01 svc=sshd event=auth_success user=jsmith src=192.0.2.10 port=40002 "
    "method=password",
    "2026-03-03T01:00:24-06:00 host=vpn01 svc=sshd event=auth_success src=192.0.2.10 port=40003",
    "2026-03-03T01:00:26-06:00 host=vpn01 svc=sshd event=auth_success user=mlee",
    "2026-03-03T01:00:30-06:00 host=vpn01 svc=sshd event=auth_failure user=mlee src=192.0.2.10 port=40004",
    "2026-03-03T01:00:40-06:00 host=vpn01 svc=sshd event=auth_success user=mlee src=192.0.2.10 port=40005 "
    "method=password",
]
EDGE_WINS = [("192.0.2.10", "jsmith", 2, None), ("192.0.2.10", "mlee", 3, None)]
EDGE_BREAK_INS = [
    (2, [{"ip": "192.0.2.10", "user": "jsmith", "fails": 2}, {"ip": "192.0.2.10", "user": "mlee", "fails": 3}]),
    (3, [{"ip": "192.0.2.10", "user": "mlee", "fails": 3}]),
]

# Goals 3 and 4: the one break-in in data/logs/auth-v2.log at LIMIT = 20. It's also the only one at 38,
# and there's none at 39.
BREAK_IN = {"ip": "203.0.113.99", "user": "tbanks", "fails": 38}
LOG_BREAK_INS = [(20, [BREAK_IN]), (38, [BREAK_IN]), (39, [])]
# 2 of the log's 82 logins that worked: tbanks from the file server had no failed logins from its own IP.
LOG_WINS = [("10.20.0.240", "tbanks", 0, "user"), ("203.0.113.99", "tbanks", 38, None)]
SHAPE = "a list of dicts like {'ip': '203.0.113.99', 'user': 'tbanks', 'fails': 38}"

REPORT = Path("out") / "report.txt"
JSON_OUT = Path("out") / "failed_logins.json"
BREAK_OUT = Path("out") / "break_ins.json"
OUT_FILES = (REPORT, JSON_OUT, BREAK_OUT)

# Goals 2 and 4: the lines the script prints, as the Lab 4 page shows them. Small slips ("found", extra
# spaces, no full stop) don't count against you.
FOUND = re.compile(r"^\s*Found\s+(\d+)\s+failed\s+logins?\s+from\s+(\d+)\s+IPs?\b", re.I)
ALERT = re.compile(r"^\s*ALERT\b\W*(\S+)\s+logged\s+in\s+as\s+(\S+)\s+after\s+(\d+)\s+failed\s+logins?\b", re.I)
SAVED = re.compile(r"^\s*Saved\b(?=.*report\.txt)(?=.*failed_logins\.json)(?=.*break_ins\.json)", re.I)

# Goals 1 to 4 also use logs the checker makes at random each time it runs: new IPs, users, times and
# break-ins. The checker knows what it put in each line, so it knows the right answers. Values typed into
# the script can't match them.
NAMES = ["root", "admin", "backup", "deploy", "guest", "oracle", "pi", "test", "ubuntu", "support"]
STAFF = ["abello", "acastillo", "creyes", "fdelgado", "gnolan", "hbrooks", "jford", "jsmith", "kmori",
         "lromero", "mlee", "nhaddad", "pvenkat", "radebayo", "slindqvist", "vhale"]
FIRST_DAY = datetime.datetime(2026, 3, 2)
CLOCKS_CHANGE = datetime.datetime(2026, 3, 8, 2)  # daylight saving time starts: 2:00 a.m. becomes 3:00 a.m.

# What each kind of login in a random log tests, for the messages in Goal 3.
WHY = {
    "over": "{ip} had {fails} failed logins before it logged in as {user}, so it's a break-in at limit {limit}.",
    "exact": ("{ip} had exactly {limit} failed logins before it logged in as {user}, so it's a break-in at limit "
              "{limit}. Exactly the limit counts: use >=, not >."),
    "reset": ("{ip} had {fails} failed logins before its second login that worked, some of them before its first "
              "login. Count every failed login from that IP so far. Don't start over after a login that worked."),
    "under": "{ip} had only {before} failed logins before it logged in as {user}, and the limit is {limit}.",
    "after": ("{ip} had {before} failed logins before it logged in as {user}, and more after. Count only the failed "
              "logins that come before the login, not ones later in the log."),
    "invalid": ("Before {ip} logged in as {user}, it had {before} auth_failure lines and {before} invalid_user lines. "
                "Only auth_failure lines count. Each invalid_user line has its own auth_failure line."),
    "user": ("{ip} had no failed logins of its own. The failed logins for {user} came from another IP. Count by "
             "the IP (src), not by the user."),
    "quiet": "{ip} had no failed logins before it logged in as {user}.",
}


def random_log(limit, tricky=True, odd=False, seed=None):
    """Return (lines, wants, wins) for a random new-format log.

    wants: for each line, the [ip, user] parse_line should give back, or None.
    wins: for each login that worked, in log order: (ip, user, kind, fails before it, the break-in dict or None).
    tricky=True adds logins that people often get wrong (exactly the limit, failed logins after the login,
    invalid_user lines, another IP). odd=True adds made-up broken lines, for Goal 1 only."""
    rng = random.Random(int.from_bytes(os.urandom(8), "big") if seed is None else seed)
    used = set()

    def ip():
        while True:
            made = f"{rng.choice(['192.0.2', '198.51.100', '203.0.113'])}.{rng.randint(1, 254)}"
            if made not in used:
                used.add(made)
                return made

    def office():
        while True:
            made = f"10.20.0.{rng.randint(100, 250)}"
            if made not in used:
                used.add(made)
                return made

    def user():
        made_up = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(3, 8)))
        return rng.choice(NAMES + [made_up])

    def fails(the_ip, n, the_user=None):
        return [("fail", the_ip, the_user or user()) for _ in range(n)]

    # Each story is a list of steps in order. A story's IPs and staff name are its own, so its counts are known.
    staff = iter(rng.sample(STAFF, len(STAFF)))
    stories = []
    burst = ip()  # one busy IP that never gets in, so the report flags something at LIMIT = 20
    stories.append(fails(burst, rng.randint(21, 28)))
    for _ in range(rng.randint(12, 24)):  # background: a few failed logins each, and no login that works
        the_ip = ip()
        steps = []
        for _ in range(rng.randint(1, max(1, limit - 1))):
            if rng.random() < 0.3:
                name = user()
                steps += [("invalid", the_ip, name), ("fail", the_ip, name, "unknown")]
            else:
                steps.append(("fail", the_ip, user()))
            if rng.random() < 0.4:
                steps.append(("closed", the_ip, steps[-1][2]))
        stories.append(steps)
    for _ in range(rng.randint(2, 5)):  # staff who log in with no failed logins
        stories.append([("win", office(), next(staff), "quiet")])
    for _ in range(rng.randint(1, 2)):
        the_ip, name = ip(), next(staff)
        stories.append(fails(the_ip, limit + rng.randint(1, 6), name) + [("win", the_ip, name, "over")])
    if tricky:
        the_ip, name = ip(), next(staff)
        stories.append(fails(the_ip, limit, name) + [("win", the_ip, name, "exact")])
        the_ip, name = ip(), next(staff)
        stories.append(fails(the_ip, limit - 1, name) + [("win", the_ip, name, "under")])
        the_ip, name = ip(), next(staff)
        first = rng.randint(1, limit - 1)
        stories.append(fails(the_ip, first, name) + [("win", the_ip, name, "after")]
                       + fails(the_ip, limit - first + rng.randint(1, 2), name) + [("win", the_ip, name, "reset")])
        the_ip, name = ip(), next(staff)
        stories.append([("win", the_ip, name, "after")] + fails(the_ip, limit + rng.randint(0, 3), name))
        the_ip, name, steps = ip(), next(staff), []
        for _ in range(limit - 1):
            guess = user()
            steps += [("invalid", the_ip, guess), ("fail", the_ip, guess, "unknown")]
        stories.append(steps + [("win", the_ip, name, "invalid")])
        name = next(staff)
        stories.append(fails(ip(), limit + rng.randint(0, 3), name) + [("win", ip(), name, "user")])
    else:
        the_ip, name = ip(), next(staff)
        stories.append(fails(the_ip, rng.randint(1, max(1, limit // 2)), name) + [("win", the_ip, name, "under")])

    # Mix the stories together. Each story keeps its own order.
    turns = [n for n, story in enumerate(stories) for _ in story]
    rng.shuffle(turns)
    steps = [stories[n].pop(0) for n in turns]
    for _ in range(rng.randint(3, 8)):
        steps.insert(rng.randint(0, len(steps)), ("closed", ip(), None))
    if odd:
        for make in ("moved", "cut", "no user", "blank"):
            steps.insert(rng.randint(0, len(steps)), ("odd", ip(), user(), make))

    # Times only go forward, and skip the hour the clocks jump ahead.
    span = int((datetime.datetime(2026, 3, 16) - FIRST_DAY).total_seconds())
    times = []
    while len(times) < len(steps):
        when = FIRST_DAY + datetime.timedelta(seconds=rng.randrange(span))
        if not CLOCKS_CHANGE <= when < CLOCKS_CHANGE + datetime.timedelta(hours=1):
            times.append(when)
    times.sort()

    lines, wants, wins, before = [], [], [], {}
    for step, when in zip(steps, times):
        kind, the_ip, name = step[:3]
        stamp = when.strftime("%Y-%m-%dT%H:%M:%S") + ("-06:00" if when < CLOCKS_CHANGE else "-05:00")
        head = f"{stamp} host={rng.choice(['web01', 'vpn01', 'files01'])} svc=sshd"
        port = rng.randint(1024, 65535)
        want = None
        if kind == "fail":
            line = f"{head} event=auth_failure user={name} src={the_ip} port={port}"
            if len(step) > 3:
                line += " user_known=false"
            want = [the_ip, name]
            before[the_ip] = before.get(the_ip, 0) + 1
        elif kind == "invalid":
            line = f"{head} event=invalid_user user={name} src={the_ip} port={port}"
        elif kind == "closed":
            line = f"{head} event=conn_closed{f' user={name}' if name else ''} src={the_ip} port={port} stage=preauth"
        elif kind == "win":
            line = (f"{head} event=auth_success user={name} src={the_ip} port={port} "
                    f"method={rng.choice(['password', 'publickey'])}")
            count = before.get(the_ip, 0)
            found = {"ip": the_ip, "user": name, "fails": count} if count >= limit else None
            wins.append((the_ip, name, step[3], count, found))
        else:
            fields = [stamp.split()[0], "event=auth_failure", f"src={the_ip}", f"user={name}", f"port={port}",
                      "svc=sshd", f"host={rng.choice(['web01', 'vpn01'])}"]
            if step[3] == "moved":
                first, rest = fields[0], fields[1:]
                rng.shuffle(rest)
                line, want = " ".join([first] + rest), [the_ip, name]
            elif step[3] == "cut":
                line = f"{head} event=auth_failure user={name}"
            elif step[3] == "no user":
                line = f"{head} event=auth_failure src={the_ip} port={port}"
            else:
                line = ""
        lines.append(line)
        wants.append(want)
    return lines, wants, wins


def known_wins(known, limit):
    """Turn (ip, user, failed logins before, kind or None) into the wins check_break_ins uses, at a limit."""
    wins = []
    for ip, user, before, kind in known:
        found = {"ip": ip, "user": user, "fails": before} if before >= limit else None
        kind = kind or ("under" if found is None else "exact" if before == limit else "over")
        wins.append((ip, user, kind, before, found))
    return wins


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
    saved = [name for name in ("out/report.txt", "out/failed_logins.json", "out/break_ins.json")
             if os.path.exists(name)]
    for name, args in calls:
        if name.startswith("$"):
            results.append({"value": space.get(name[1:], "(not set)")})
            continue
        if not callable(space.get(name)):
            results.append({"missing": name, "load_error": load_error})
            continue
        try:
            value = space[name](*args)
            if not isinstance(value, (str, int, float, bool, type(None), list, tuple, dict)):
                value = repr(value)
            results.append({"value": value})
        except Exception:
            results.append({"error": last_error(), "name": name, "arg": repr(args[0])[:100] if args else ""})
sys.__stdout__.write(json.dumps({"saved_on_import": saved, "results": results}, default=repr))
"""


def project(temp, source, log_lines=None, tests=None, files=None):
    """Make a small copy of the helper-agent folder in temp: the script, and a log unless log_lines is False.
    files: other logs to add to data/logs, as {name: lines}."""
    root = Path(temp)
    (root / "weeks" / "week4").mkdir(parents=True)
    (root / "weeks" / "week4" / "analyzer.py").write_text(source, encoding="utf-8")
    if tests is not None:
        (root / "weeks" / "week4" / "test_analyzer.py").write_text(tests, encoding="utf-8")
    if log_lines is not False:
        (root / "data" / "logs").mkdir(parents=True)
        if log_lines is None:
            shutil.copyfile(LOG, root / "data" / "logs" / LOG_NAME)
        else:
            (root / "data" / "logs" / LOG_NAME).write_text("\n".join(log_lines) + "\n", encoding="utf-8")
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
            f"Your code ran for more than {TIMEOUT} seconds. Is there a loop that never ends?") from None
    return result.returncode, result.stdout, result.stderr


def last_line(text):
    return (text.strip().splitlines() or ["(no error text)"])[-1]


def run(source, log_lines=None):
    """Run the script as python weeks/week4/analyzer.py. Return (output, error text, saved files)."""
    with tempfile.TemporaryDirectory() as temp:
        root = project(temp, source, log_lines)
        code, out, err = _run(root, [str(Path("weeks") / "week4" / "analyzer.py")])
        saved = {}
        for name in OUT_FILES:
            path = root / name
            saved[name.as_posix()] = path.read_text(encoding="utf-8") if path.is_file() else None
    if code != 0 and "Traceback" in err and log_lines is not False:
        raise AssertionError(f"analyzer.py stopped with an error: {last_line(err)}")
    return out, err, saved


def call(source, *calls, files=None):
    """Call functions in the script, like call(source, ("parse_line", [line])). Return their results."""
    with tempfile.TemporaryDirectory() as temp:
        root = project(temp, source, files=files)
        code, out, err = _run(root, ["-c", DRIVER, str(Path("weeks") / "week4" / "analyzer.py")], json.dumps(calls))
    if code != 0 or not out.strip():
        raise AssertionError(f"analyzer.py stopped the checker with an error: {last_line(err)}")
    found = json.loads(out)
    for result in found["results"]:
        if "missing" in result:
            if result["load_error"]:
                raise AssertionError(f"analyzer.py stopped with an error before {result['missing']}() "
                                     f"was made: {result['load_error']}")
            raise AssertionError(f"Can't find the function {result['missing']}() in analyzer.py. "
                                 "Use the name and the def line the Lab 4 page gives.")
        if "error" in result:
            raise AssertionError(f"{result['name']}() stopped with an error: {result['error']}. "
                                 f"It was given: {result['arg']}")
    return [result["value"] for result in found["results"]], found["saved_on_import"]


def report_lines(text):
    """The lines of a saved report. One \\n at the end is fine."""
    return text[:-1].split("\n") if text.endswith("\n") else text.split("\n")


def not_saved(test, source, name, what):
    """The message for a file main() didn't save: name the log if LOG_FILE still points at the old one."""
    if LOG_NAME not in source:
        test.fail(f"{what}: analyzer.py didn't save {name}. Set LOG_FILE = \"data/logs/{LOG_NAME}\". "
                  "The new log has a new name.")
    test.fail(f"{what}: analyzer.py didn't save {name} yet.")


def check_report(test, source, text, counts, limit, what):
    """The report holds one line per IP, most fails first, FLAG at limit or more, then the Total line."""
    if text is None:
        not_saved(test, source, REPORT.as_posix(), what)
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


def check_json(test, source, text, name, what, indented=False):
    """The saved file as JSON. indented=True: it must be saved with indent=2, so people can read it."""
    if text is None:
        not_saved(test, source, name, what)
    try:
        found = json.loads(text)
    except ValueError:
        raise AssertionError(f"{what}: {name} isn't JSON yet. Save it with json.dump(..., f, indent=2).") from None
    if indented and text.strip() != json.dumps(found, indent=2):
        test.fail(f"{what}: {name} is JSON, but not saved with indent=2. Save it with json.dump(..., f, indent=2), "
                  "so people can read it too.")
    return found


def check_found(test, out, failed, ips, what):
    """main() prints the Found line with the right numbers."""
    found = [match for match in map(FOUND.match, out.splitlines()) if match]
    test.assertTrue(found, f"{what}: analyzer.py should print \"Found {failed} failed logins from {ips} IPs.\" "
                           f"It printed: {out.strip()[:160]!r}. Keep the Found print from Lab 3.")
    test.assertEqual((int(found[0].group(1)), int(found[0].group(2))), (failed, ips),
                     f"{what}: analyzer.py should print \"Found {failed} failed logins from {ips} IPs.\" "
                     f"It printed: {found[0].group(0).strip()!r}.")


def check_alerts(test, out, break_ins, what):
    """main() prints one ALERT line for each break-in, and the Saved line."""
    alerts = [match for match in map(ALERT.match, out.splitlines()) if match]
    shown = [{"ip": m.group(1), "user": m.group(2), "fails": int(m.group(3))} for m in alerts]
    for found in break_ins:
        test.assertIn(found, shown,
                      f"{what}: analyzer.py should print \"ALERT: {found['ip']} logged in as {found['user']} after "
                      f"{found['fails']} failed logins.\" It printed: {out.strip()[:200]!r}")
    test.assertEqual(len(alerts), len(break_ins),
                     f"{what}: analyzer.py printed {len(alerts)} ALERT lines. It should print {len(break_ins)}: "
                     "one for each break-in, and no others.")
    test.assertTrue(any(SAVED.search(line) for line in out.splitlines()),
                    f"{what}: analyzer.py should print \"Saved out/report.txt, out/failed_logins.json and "
                    f"out/break_ins.json.\" after it saves all 3 files. It printed: {out.strip()[:200]!r}")


def as_pair(value):
    return list(value) if isinstance(value, (list, tuple)) else value


def check_break_ins(test, got, want, what, limit, wins=()):
    """find_break_ins gave back `got`; it should be `want`. wins say why, for a random log."""
    ok_shape = isinstance(got, list) and all(isinstance(item, dict) and set(item) == {"ip", "user", "fails"}
                                             for item in got)
    test.assertTrue(ok_shape, f"{what}: find_break_ins should give back {SHAPE}, one for each break-in. "
                              f"It gave back: {str(got)[:160]}")
    if got == want:
        return
    for ip in dict.fromkeys(ip for ip, *_ in wins):
        mine = [win for win in wins if win[0] == ip]
        listed = [item for item in got if item["ip"] == ip]
        right = [found for *_, found in mine if found]
        if listed == right:
            continue
        info = {"ip": ip, "limit": limit}
        if len(listed) > len(right):
            _, user, kind, before, _ = next(win for win in mine if win[4] is None)
            test.fail(f"{what}: find_break_ins listed {ip} as a break-in, but it isn't one. "
                      + WHY[kind].format(user=user, before=before, fails=before, **info))
        missed = [win for win in mine if win[4] and win[4] not in listed]
        _, user, kind, before, found = missed[0]
        if len(listed) == len(right):
            if kind == "reset":
                test.fail(f"{what}: for {ip}, 'fails' should be {found['fails']}. "
                          + WHY[kind].format(user=user, before=before, fails=before, **info))
            test.fail(f"{what}: for {ip}, 'fails' should be {found['fails']}: every auth_failure line from that IP "
                      f"before the login. It gave back: {listed}")
        test.fail(f"{what}: find_break_ins missed {found}. "
                  + WHY[kind].format(user=user, before=before, fails=before, **info))
    for item in want:
        if item not in got and item["fails"] == limit:
            test.fail(f"{what}: find_break_ins missed {item}. {item['ip']} had exactly {limit} failed logins before "
                      f"it logged in, so it's a break-in at limit {limit}. Exactly the limit counts: use >=, not >.")
    if sorted(map(str, got)) == sorted(map(str, want)):
        test.fail(f"{what}: find_break_ins found the right break-ins, but not in log order. List each one when "
                  "you reach its login that worked.")
    test.fail(f"{what}: find_break_ins should give back {want}. It gave back: {str(got)[:200]}")


# Goal 5: 4 broken versions of the code, each with a mistake people often make here. The checker adds one
# to the end of a copy of your analyzer.py, runs your tests on it, and checks that at least one test fails.
# Each one wraps your own function, so it breaks it in only one way.
MUTANTS = [
    ("parse_line counts invalid_user lines as failed logins",
     "Add a test that gives parse_line an invalid_user line and expects None.",
     '''
_checker_parse_line = parse_line


def parse_line(line):
    return _checker_parse_line(line.replace("event=invalid_user", "event=auth_failure"))
'''),
    ("find_break_ins uses > (more than) where the rule says limit or more (>=)",
     "Add a test where an IP has exactly the limit of failed logins before it logs in.",
     '''
_checker_find_break_ins = find_break_ins


def find_break_ins(lines, limit):
    return _checker_find_break_ins(lines, limit + 1)
'''),
    ("find_break_ins counts an IP's failed logins from the whole log, even ones after the login",
     "Add a test with failed logins that come after the login that worked.",
     '''
_checker_find_break_ins = find_break_ins


def find_break_ins(lines, limit):
    lines = list(lines)
    fails = [line for line in lines if "event=auth_failure" in line]
    others = [line for line in lines if "event=auth_failure" not in line]
    return _checker_find_break_ins(fails + others, limit)
'''),
    ("find_break_ins counts failed logins by user name, not by IP",
     "Add a test where one IP fails and a different IP logs in as the same user.",
     '''
import re as _checker_re

_checker_find_break_ins = find_break_ins


def find_break_ins(lines, limit):
    swapped, wins, fake = [], [], {}
    for line in list(lines):
        user = _checker_re.search(r"(?:^|\\s)user=(\\S+)", line)
        src = _checker_re.search(r"(?:^|\\s)src=(\\S+)", line)
        if user and src:
            token = fake.setdefault(user.group(1), f"10.255.{len(fake) // 250}.{len(fake) % 250 + 1}")
            if "event=auth_success" in line:
                wins.append((token, src.group(1)))
            line = line[:src.start(1)] + token + line[src.end(1):]
        swapped.append(line)
    found = _checker_find_break_ins(swapped, limit)
    try:
        at = 0
        for item in found:
            while at < len(wins) and wins[at][0] != item["ip"]:
                at += 1
            if at < len(wins):
                item["ip"] = wins[at][1]
                at += 1
    except (TypeError, KeyError, IndexError):
        pass
    return found
'''),
]


def run_tests(source, tests):
    """Run test_analyzer.py next to a copy of the script. Return (passed?, how many ran, last line)."""
    with tempfile.TemporaryDirectory() as temp:
        root = project(temp, source, None, tests)
        code, out, err = _run(root, [str(Path("weeks") / "week4" / "test_analyzer.py")])
    text = out + err
    ran = re.search(r"^Ran (\d+) tests?", text, re.MULTILINE)
    status = last_line(text)
    return code == 0 and ran is not None and status.startswith("OK"), int(ran.group(1)) if ran else None, status


class Lab4Goals(unittest.TestCase):
    """The 5 goals from the Lab 4 page, in the same order."""

    def setUp(self):
        if not SCRIPT.exists():
            self.fail(f"Can't find {SCRIPT}. Copy your Week 3 analyzer.py into weeks/week4 first (Part A).")
        if not LOG.exists():
            self.fail(f"Can't find {LOG}. Run this from your helper-agent folder, with its data folder in place.")
        self.source = SCRIPT.read_text(encoding="utf-8")
        self.limit = random.SystemRandom().randint(3, 6)
        self.lines, self.wants, self.wins = random_log(self.limit)
        self.events = [want for want in self.wants if want]
        self.break_ins = [found for *_, found in self.wins if found]
        self.odd_lines, self.odd_wants, _ = random_log(self.limit, odd=True)

    def test_goal_1_parse_line_reads_the_new_format(self):
        results, _ = call(self.source, *[("parse_line", [line]) for line, _, _ in GOOD],
                          *[("parse_line", [line]) for line, _ in SKIP])
        for (line, want, what), got in zip(GOOD, results):
            if as_pair(got) == want[::-1]:
                self.fail(f"For {what}, parse_line gave back the user first: {got!r}. Put the IP first: "
                          "(ip, user), as in Lab 3.")
            hint = ("Is it still reading the old format? A failed login now says event=auth_failure."
                    if got is None and "new order" not in what
                    else "Read each field by its name (src, user), not by its place in the line.")
            self.assertEqual(as_pair(got), want,
                             f"For {what}, parse_line should give back {tuple(want)!r}. It gave back: {got!r}. {hint}")
        for (line, what), got in zip(SKIP, results[len(GOOD):]):
            self.assertIsNone(got, f"For {what}, parse_line should give back None. It gave back: {got!r}")
        results, _ = call(self.source, *[("parse_line", [line]) for line in self.odd_lines])
        for line, want, got in zip(self.odd_lines, self.odd_wants, results):
            got = as_pair(got)
            self.assertEqual(got, want,
                             f"The checker made {len(self.odd_lines)} random lines. For the line {line!r}, parse_line "
                             f"should give back {tuple(want) if want else None!r}. It gave back: {got!r}. "
                             "Some values may be typed in instead of found by your code.")

    def test_goal_2_the_report_works_on_the_new_log(self):
        (events, small, made), _ = call(self.source, ("load_events", [f"data/logs/{LOG_NAME}"]),
                                        ("load_events", ["data/logs/small.log"]),
                                        ("load_events", ["data/logs/random.log"]),
                                        files={"random.log": self.lines})
        self.assertIsInstance(events, list, f"load_events should give back a list. It gave back: {str(events)[:80]}")
        events = [as_pair(event) for event in events]
        extra = (f" That's {INVALID_LINES} too many: one for each invalid_user line."
                 if len(events) == TOTAL_FAILED + INVALID_LINES else "")
        self.assertEqual(len(events), TOTAL_FAILED,
                         f"load_events should find {TOTAL_FAILED} failed logins in data/logs/{LOG_NAME}. "
                         f"It found {len(events)}.{extra}")
        self.assertEqual(events[:3], FIRST_EVENTS,
                         f"load_events should keep the events in file order. The first 3 should be "
                         f"{FIRST_EVENTS}. They're {events[:3]}.")
        self.assertEqual(events[-1], LAST_EVENT, f"The last event should be {LAST_EVENT}. It's {events[-1]}.")
        self.assertEqual(
            [as_pair(event) for event in small or []], SWAP_EVENTS,
            "The checker gave load_events a small file of 15 other lines, but the events didn't match them. "
            "Open the file named by path, not LOG_FILE or a name typed in.")
        self.assertEqual(
            [as_pair(event) for event in made or []], self.events,
            f"The checker made a log of {len(self.lines)} random lines with {len(self.events)} failed logins, "
            "but load_events didn't give back the same events in file order. "
            "Some values may be typed in instead of found by your code.")

        out, _, saved = run(self.source)
        what = f"For data/logs/{LOG_NAME}"
        counts = check_json(self, self.source, saved[JSON_OUT.as_posix()], JSON_OUT.as_posix(), what)
        self.assertTrue(isinstance(counts, dict) and all(isinstance(n, int) for n in counts.values()),
                        "out/failed_logins.json should hold the dict from failed_by_ip: each IP and its count.")
        for ip, want in KNOWN_IPS.items():
            self.assertEqual(counts.get(ip), want,
                             f"In out/failed_logins.json, {ip} should have {want}. It has {counts.get(ip)!r}.")
        self.assertEqual((len(counts), sum(counts.values())), (IP_COUNT, TOTAL_FAILED),
                         f"out/failed_logins.json should hold {IP_COUNT} IPs and {TOTAL_FAILED} failed logins.")
        check_report(self, self.source, saved[REPORT.as_posix()], counts, 20, what)
        self.assertEqual(saved[REPORT.as_posix()].count(" FLAG"), FLAGGED,
                         f"With LIMIT = 20, out/report.txt should flag {FLAGGED} IPs. Keep LIMIT = 20.")
        check_found(self, out, TOTAL_FAILED, IP_COUNT, what)

        want = counts_of(self.events)
        what = f"The checker swapped data/logs/{LOG_NAME} for {len(self.lines)} random lines"
        out, _, made = run(self.source, self.lines)
        self.assertEqual(check_json(self, self.source, made[JSON_OUT.as_posix()], JSON_OUT.as_posix(), what), want,
                         f"{what}, but out/failed_logins.json didn't change to match. "
                         "Some values may be typed in instead of counted by your code.")
        check_report(self, self.source, made[REPORT.as_posix()], want, 20, what)
        check_found(self, out, len(self.events), len(want), what)

    def test_goal_3_find_break_ins_finds_each_break_in(self):
        with LOG.open(encoding="utf-8") as log:
            whole = log.readlines()
        calls = ([("find_break_ins", [whole, limit]) for limit, _ in LOG_BREAK_INS]
                 + [("find_break_ins", [SWAP_LINES, limit]) for limit, _ in SWAP_BREAK_INS]
                 + [("find_break_ins", [[], 3]), ("find_break_ins", [self.lines, self.limit])])
        results, _ = call(self.source, *calls)
        for (limit, want), got in zip(LOG_BREAK_INS, results):
            check_break_ins(self, got, want, f"For data/logs/{LOG_NAME} at limit {limit}", limit,
                            known_wins(LOG_WINS, limit))
        for (limit, want), got in zip(SWAP_BREAK_INS, results[len(LOG_BREAK_INS):]):
            check_break_ins(self, got, want, f"For 15 lines from the log at limit {limit}", limit,
                            known_wins(SWAP_WINS, limit))
        check_break_ins(self, results[-2], [], "For a log with no lines", 3)
        check_break_ins(self, results[-1], self.break_ins,
                        f"The checker made a log of {len(self.lines)} random lines, at limit {self.limit}",
                        self.limit, self.wins)
        try:
            edge, _ = call(self.source, *[("find_break_ins", [EDGE_LINES, limit]) for limit, _ in EDGE_BREAK_INS])
        except AssertionError as error:
            self.fail(f"For a made-up log with 4 broken lines (no src or no user): {error} "
                      "Skip broken lines with no error, as parse_line does.")
        for (limit, want), got in zip(EDGE_BREAK_INS, edge):
            check_break_ins(self, got, want, f"For a made-up log with 4 broken lines (no src or no user) at limit "
                                             f"{limit}. Skip broken lines: they don't count. And list each login "
                                             "that worked, even 2 from one IP", limit,
                            known_wins(EDGE_WINS, limit))

    def test_goal_4_main_reports_the_break_ins(self):
        self.assertTrue(re.search(r"^def main\(", self.source, re.MULTILINE),
                        "Can't find def main(): in analyzer.py. Keep it from Lab 3.")
        (limit,), _ = call(self.source, ("$LIMIT", []))
        self.assertEqual(limit, 20, f"LIMIT should still be 20, as in Lab 3. It's {limit!r}.")
        what = f"For data/logs/{LOG_NAME}"
        out, _, saved = run(self.source)
        found = check_json(self, self.source, saved[BREAK_OUT.as_posix()], BREAK_OUT.as_posix(), what, True)
        self.assertEqual(found, [BREAK_IN],
                         f"{what}, out/break_ins.json should hold [{BREAK_IN}]. It holds: {str(found)[:160]}. "
                         "Save the list that find_break_ins gives back, and keep LIMIT = 20.")
        check_alerts(self, out, [BREAK_IN], what)

        lines, _, wins = random_log(20, tricky=False)
        want = [found for *_, found in wins if found]
        what = f"The checker swapped data/logs/{LOG_NAME} for {len(lines)} random lines"
        out, _, made = run(self.source, lines)
        self.assertEqual(check_json(self, self.source, made[BREAK_OUT.as_posix()], BREAK_OUT.as_posix(), what, True), want,
                         f"{what}, with {len(want)} break-ins, but out/break_ins.json didn't change to match. "
                         "Some values may be typed in instead of found by your code.")
        check_alerts(self, out, want, what)

        what = f"The checker swapped data/logs/{LOG_NAME} for 15 lines with no break-ins at LIMIT = 20"
        out, _, quiet = run(self.source, SWAP_LINES)
        self.assertEqual(check_json(self, self.source, quiet[BREAK_OUT.as_posix()], BREAK_OUT.as_posix(), what, True), [],
                         f"{what}, so out/break_ins.json should hold []. Save the list find_break_ins gives back, "
                         "even when it's empty.")
        check_alerts(self, out, [], what)

        out, err, missing = run(self.source, log_lines=False)
        said = (out + err).strip()
        self.assertNotIn("Traceback", said,
                         f"With no data/logs/{LOG_NAME}, analyzer.py stopped with a traceback: {last_line(said)}. "
                         "Catch FileNotFoundError in main() and print a short message instead.")
        self.assertIn(LOG_NAME, said,
                      f"With no data/logs/{LOG_NAME}, analyzer.py should print a short message that names the file. "
                      f"It printed: {said[:120]!r}")
        for name in OUT_FILES:
            self.assertIsNone(missing[name.as_posix()],
                              f"With no data/logs/{LOG_NAME}, analyzer.py still saved {name.as_posix()}. An empty "
                              "report looks like a quiet night. Stop main() with return before anything is saved.")

        _, saved_on_import = call(self.source)
        self.assertEqual(saved_on_import, [],
                         "Importing analyzer.py ran main(): it saved files in out. Keep the main() call at the "
                         "bottom behind if __name__ == \"__main__\":, so tests can import your functions.")

    def test_goal_5_your_tests_catch_4_common_mistakes(self):
        if not TESTS.exists():
            self.fail(f"Can't find {TESTS}. Keep the test file from the starter in weeks/week4.")
        tests = TESTS.read_text(encoding="utf-8")
        passed, ran, status = run_tests(self.source, tests)
        if ran is None:
            self.fail(f"Your tests didn't run: {status}. Run python weeks/week4/test_analyzer.py to see why.")
        self.assertGreater(ran, 0, "Your test file has no tests yet. Each test's name starts with test_.")
        self.assertTrue(passed, f"Your tests don't all pass on your analyzer.py yet ({status}). Run "
                                "python weeks/week4/test_analyzer.py. Fix the code, or the test if the test is wrong.")
        missed = []
        for mistake, hint, code in MUTANTS:
            broken = self.source.rstrip("\n") + "\n\n\n# Added by check_goals.py: a broken version\n" + code
            still_passed, _, _ = run_tests(broken, tests)
            if still_passed:
                missed.append(f"A version where {mistake}. {hint}")
        if missed:
            self.fail(f"Your tests caught {len(MUTANTS) - len(missed)} of the {len(MUTANTS)} broken versions. "
                      "Every one of your tests still passed on these:\n  - " + "\n  - ".join(missed))


def show_output():
    """Print what analyzer.py prints, and how your own tests did, so you can compare with the Lab 4 page."""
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
    print("Your own tests (python weeks/week4/test_analyzer.py):")
    print("   ", own_tests())
    print(flush=True)


def own_tests():
    """Run test_analyzer.py on a copy and sum it up in one line."""
    if not TESTS.exists():
        return "Can't find weeks/week4/test_analyzer.py yet."
    try:
        _, ran, status = run_tests(SCRIPT.read_text(encoding="utf-8"), TESTS.read_text(encoding="utf-8"))
    except (OSError, AssertionError) as problem:
        return str(problem)
    if ran is None:
        return f"They didn't run: {status}"
    status = status if status.startswith(("OK", "FAILED")) else "see the output above"
    return f"Ran {ran} test{'s' if ran != 1 else ''}: {status}"


if __name__ == "__main__":
    show_output()
    unittest.main(verbosity=2)
