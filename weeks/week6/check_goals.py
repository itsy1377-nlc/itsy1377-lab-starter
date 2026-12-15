"""Check the 5 goals for Lab 6: lab6_tools.py, test_lab6_tools.py and my_decisions.json.

Run it from your helper-agent folder:

    python weeks/week6/check_goals.py

Each goal prints "ok" or "FAIL" with a short reason. A FAIL is a "not yet":
fix one thing, save, and run this again. This file only reads your files.
It never changes them. It runs copies in a temporary folder.

It needs no key and no internet. It starts its own stand-in practice API on
your computer (127.0.0.1), with a new made-up key and new made-up answers on
every run. So a value typed into your code can't pass.
"""
import ast
import ipaddress
import json
import os
import random
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]  # the helper-agent folder
TOOLS_FILE = HERE / "lab6_tools.py"
TESTS = HERE / "test_lab6_tools.py"
DECISIONS = HERE / "my_decisions.json"
AUTH_LOG = PROJECT / "data" / "logs" / "auth.log"
INTEL = PROJECT / "data" / "intel" / "ip-intel.json"
TIMEOUT = 30  # seconds
TRIES = 3
LIMIT = 20  # Lab 3's rule: 20 or more failed logins
# Goal 3's random min_count: never LIMIT itself, or a typed-in 20 would give the right answer and pass
GOAL_3_LIMITS = [n for n in range(5, 41) if n != LIMIT]
MAX_STEPS = 12  # lab6_agent.py stops after this many tool steps
LEVELS = ("low", "medium", "high")
REPUTATIONS = ("malicious", "suspicious", "unknown", "benign")
TOOL_ARGS = {"read_failed_logins": {"min_count"}, "lookup_ip": {"ip"}, "open_ticket": {"title", "details", "severity"}}
NEEDED = {"read_failed_logins": set(), "lookup_ip": {"ip"}, "open_ticket": {"title", "details"}}
WORDS = ["ssh", "brute", "force", "scanner", "botnet", "spraying", "hosting", "residential", "proxy", "mail"]


def rng():
    return random.Random(int.from_bytes(os.urandom(8), "big"))


def random_ips(r, count):
    """count different made-up IPs from the documentation ranges, like the data pack's."""
    found = set()
    while len(found) < count:
        found.add(f"{r.choice(['192.0.2', '198.51.100', '203.0.113'])}.{r.randint(1, 254)}")
    return sorted(found)


def random_intel(r, ip):
    """A made-up practice API answer for one IP."""
    return {"ip": ip, "reputation": r.choice(REPUTATIONS), "category": " ".join(r.sample(WORDS, 2)),
            "first_seen": f"2026-0{r.randint(1, 2)}-{r.randint(10, 28)}", "reports": r.randint(1, 500)}


# ---------- The checker's own stand-in practice API ----------

class CheckerApi(BaseHTTPRequestHandler):
    """Answers from PLANS: path -> a list of (status, body, headers). Each ask takes the next one; the last
    one repeats. A path with no plan gets 404. A missing or wrong key gets 403, like the real API."""
    KEY = None
    PLANS = {}
    ASKED = []

    def do_GET(self):
        CheckerApi.ASKED.append([self.path, self.headers.get("X-CK-Practice-Key")])
        if self.headers.get("X-CK-Practice-Key") != CheckerApi.KEY:
            return self.reply(403, b'{"error": "forbidden"}', {})
        plan = CheckerApi.PLANS.get(self.path)
        if not plan:
            return self.reply(404, b'{"error": "not_found"}', {})
        status, body, headers = plan.pop(0) if len(plan) > 1 else plan[0]
        return self.reply(status, body, headers)

    def reply(self, status, body, headers):
        self.send_response(status)
        self.send_header("Content-Type", headers.get("Content-Type", "application/json"))
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers.items():
            if name != "Content-Type":
                self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class LocalServer(ThreadingHTTPServer):
    """Skips the look-up of this computer's name, so a Mac never asks about local networks."""

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name = "127.0.0.1"
        self.server_port = self.server_address[1]


def json_reply(body, status=200, headers=None):
    return (status, json.dumps(body).encode("utf-8"), headers or {})


def dead_port():
    """A port on 127.0.0.1 where nothing listens, so a request there fails at once."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# Runs first in every copy: the code may talk only to this computer (127.0.0.1), never to the internet.
# A request anywhere else fails at once, as if there were no network.
LOCAL_ONLY = r"""
import ipaddress as _ip, socket as _socket

def _is_local(host):
    if host in (None, "localhost", b"localhost"):
        return True
    try:
        return _ip.ip_address(host.decode() if isinstance(host, bytes) else str(host)).is_loopback
    except ValueError:
        return False

_getaddrinfo, _connect, _connect_ex = _socket.getaddrinfo, _socket.socket.connect, _socket.socket.connect_ex

def _local_getaddrinfo(host, *args, **kwargs):
    if not _is_local(host):
        raise _socket.gaierror("check_goals.py: only 127.0.0.1 is allowed")
    return _getaddrinfo(host, *args, **kwargs)

def _local_connect(self, address):
    if isinstance(address, tuple) and not _is_local(address[0]):
        raise ConnectionRefusedError("check_goals.py: only 127.0.0.1 is allowed")
    return _connect(self, address)

def _local_connect_ex(self, address):
    if isinstance(address, tuple) and not _is_local(address[0]):
        return 111
    return _connect_ex(self, address)

def _local_only(real, where):
    def guarded(*args, **kwargs):
        if not _is_local(args[where]):
            raise _socket.gaierror("check_goals.py: only 127.0.0.1 is allowed")
        return real(*args, **kwargs)
    return guarded

def _local_sendto(self, data, *rest):
    address = rest[-1]
    if isinstance(address, tuple) and not _is_local(address[0]):
        raise ConnectionRefusedError("check_goals.py: only 127.0.0.1 is allowed")
    return _sendto(self, data, *rest)

def _local_sendmsg(self, buffers, *rest):
    if len(rest) >= 3 and isinstance(rest[2], tuple) and not _is_local(rest[2][0]):
        raise ConnectionRefusedError("check_goals.py: only 127.0.0.1 is allowed")
    return _sendmsg(self, buffers, *rest)

_sendto, _sendmsg = _socket.socket.sendto, getattr(_socket.socket, "sendmsg", None)
_socket.getaddrinfo, _socket.socket.connect, _socket.socket.connect_ex = (
    _local_getaddrinfo, _local_connect, _local_connect_ex)
_socket.socket.sendto = _local_sendto
if _sendmsg is not None:
    _socket.socket.sendmsg = _local_sendmsg
for _name in ("gethostbyname", "gethostbyname_ex", "gethostbyaddr"):
    setattr(_socket, _name, _local_only(getattr(_socket, _name), 0))
"""

# Runs a test file as if by "python test_lab6_tools.py", after LOCAL_ONLY.
TEST_RUNNER = r"""
import runpy, sys
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""

# Loads lab6_tools.py the way an import does, calls the functions the checker names, and prints the
# results as JSON. time.sleep only notes the seconds, so nothing waits for real. Every requests call
# notes its timeout.
DRIVER = r"""
import contextlib, inspect, io, json, os, sys, time, traceback
path = sys.argv[1]
plan = json.loads(sys.stdin.read())
waits, timeouts = [], []
time.sleep = lambda seconds=0: waits.append(seconds)
try:
    import requests.sessions
    _request = requests.sessions.Session.request
    def _noted(self, method, url, *args, **kwargs):
        timeouts.append(kwargs.get("timeout"))
        return _request(self, method, url, *args, **kwargs)
    requests.sessions.Session.request = _noted
except ImportError:
    pass

def last_error():
    return (traceback.format_exc().strip().splitlines() or ["(no error text)"])[-1]

def describe_tools(space):
    tools = space.get("TOOLS")
    if not isinstance(tools, dict):
        return None
    out = {}
    for name, function in tools.items():
        try:
            params = inspect.signature(function).parameters.values()
            out[str(name)] = [[p.name, p.default is not inspect.Parameter.empty] for p in params]
        except (TypeError, ValueError):
            out[str(name)] = None
    return out

space = {"__name__": "lab6_tools", "__file__": path}
out = io.StringIO()
results = []
with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
    load_error = None
    try:
        exec(compile(open(path, encoding="utf-8").read(), path, "exec"), space)
    except (Exception, SystemExit):
        load_error = last_error()
    for name, args, env in plan["calls"]:
        for key, value in env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        if name == "$tools":
            tools = space.get("TOOLS") if isinstance(space.get("TOOLS"), dict) else {}
            same = {str(n): f is space.get(n) for n, f in tools.items()}
            results.append({"value": {"tools": describe_tools(space), "specs": space.get("TOOL_SPECS"),
                                      "same": same}})
            continue
        if not callable(space.get(name)):
            results.append({"missing": name, "load_error": load_error})
            continue
        start, w, t = len(out.getvalue()), len(waits), len(timeouts)
        try:
            value = space[name](*args)
            results.append({"value": value, "printed": out.getvalue()[start:], "waits": waits[w:], "timeouts": timeouts[t:]})
        except Exception:
            results.append({"error": last_error(), "name": name, "arg": repr(args)[:100]})
sys.__stdout__.write(json.dumps({"load_error": load_error, "results": results, "all_printed": out.getvalue()},
                                default=repr))
"""


def project(temp, source, by_ip=None, report_text=None):
    """A small copy of the helper-agent folder: weeks/week6/lab6_tools.py and, if given, out/failed_logins.json."""
    root = Path(temp)
    (root / "weeks" / "week6").mkdir(parents=True)
    (root / "weeks" / "week6" / "lab6_tools.py").write_text(source, encoding="utf-8")
    if by_ip is not None or report_text is not None:
        (root / "out").mkdir()
        text = report_text if report_text is not None else json.dumps(by_ip, indent=2)
        (root / "out" / "failed_logins.json").write_text(text, encoding="utf-8")
    return root


# Only these settings reach the copies, so a key in your .env or your computer's settings never does.
KEEP_SETTINGS = ["PATH", "SYSTEMROOT", "SystemRoot", "WINDIR", "TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE",
                 "LANG", "LC_ALL", "LC_CTYPE", "PYTHONIOENCODING"]


def child_env(base_url, key):
    """Settings for the copy: the checker's own stand-in API and made-up key, never your real ones."""
    env = {name: os.environ[name] for name in KEEP_SETTINGS if name in os.environ}
    env.update({"CK_API_BASE_URL": base_url, "CK_PRACTICE_KEY": key, "NO_PROXY": "127.0.0.1,localhost",
                "no_proxy": "127.0.0.1,localhost", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"})
    return env


def _run(root, args, stdin="", env=None):
    """Run Python in the copied folder. Return (exit code, output, error text)."""
    try:
        result = subprocess.run(
            [sys.executable, *args], input=stdin, cwd=root, capture_output=True, env=env,
            text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        raise AssertionError(
            f"Your code ran for more than {TIMEOUT} seconds. Is there a loop that never ends?") from None
    return result.returncode, result.stdout, result.stderr


def last_line(text):
    return (text.strip().splitlines() or ["(no error text)"])[-1]


def call(source, calls, env, by_ip=None, report_text=None):
    """Call functions in lab6_tools.py, like [("lookup_ip", ["203.0.113.5"], {})]. Return a list of results:
    {"value", "printed", "waits", "timeouts"} for each call."""
    plan = {"calls": [list(c) for c in calls]}
    with tempfile.TemporaryDirectory() as temp:
        root = project(temp, source, by_ip, report_text)
        code, out, err = _run(root, ["-c", LOCAL_ONLY + DRIVER, str(Path("weeks") / "week6" / "lab6_tools.py")],
                              json.dumps(plan), env)
        if report_text is None and by_ip is not None:
            now = json.loads((root / "out" / "failed_logins.json").read_text(encoding="utf-8"))
            if now != by_ip:
                raise AssertionError("read_failed_logins changed out/failed_logins.json. A look tool only reads.")
    if code != 0 or not out.strip():
        raise AssertionError(f"lab6_tools.py stopped the checker with an error: {last_line(err)}")
    report = json.loads(out)
    if report["load_error"]:
        raise AssertionError(f"lab6_tools.py stopped with an error when it loaded: {report['load_error']}. The agent "
                             "can't use a file that doesn't load. Run python weeks/week6/test_lab6_tools.py to see it.")
    key = env.get("CK_PRACTICE_KEY")
    if key and (key in out or key in err):
        raise AssertionError("lab6_tools.py showed the practice key in a result, a spec or what it printed. "
                             "Never print a key, and never put one in a result, a detail or a spec.")
    results = []
    for result in report["results"]:
        if "missing" in result:
            if result["load_error"]:
                raise AssertionError(f"lab6_tools.py stopped with an error before {result['missing']}() was "
                                     f"made: {result['load_error']}")
            raise AssertionError(f"Can't find the function {result['missing']}() in lab6_tools.py. "
                                 "Keep the def lines the starter gives.")
        if "error" in result:
            raise AssertionError(f"{result['name']}() stopped with an error: {result['error']}. It was given: "
                                 f"{result['arg']}. A tool never crashes: give back an error dict instead.")
        result["all_printed"] = report.get("all_printed", "")  # everything printed, from loading the file on
        results.append(result)
    return results


def is_error(value, word=None):
    return isinstance(value, dict) and "error" in value and (word is None or value["error"] == word)


def run_tests(source, tests):
    """Run test_lab6_tools.py next to a copy of the tools. Return (passed?, how many ran, last line)."""
    with tempfile.TemporaryDirectory() as temp:
        root = project(temp, source)
        (root / "weeks" / "week6" / "test_lab6_tools.py").write_text(tests, encoding="utf-8")
        key = f"checker-key-{random.randint(10 ** 8, 10 ** 9)}"  # made up; your tests set their own
        env = child_env("http://127.0.0.1:9", key)
        code, out, err = _run(root, ["-c", LOCAL_ONLY + TEST_RUNNER, str(Path("weeks") / "week6" / "test_lab6_tools.py")],
                              env=env)
    text = out + err
    if key in text:
        raise AssertionError("Your tests, or the tools they ran, showed the practice key in what they printed. "
                             "Never print a key, not even in a test.")
    ran = re.search(r"^Ran (\d+) tests?", text, re.MULTILINE)
    status = last_line(text)
    return code == 0 and ran is not None and status.startswith("OK"), int(ran.group(1)) if ran else None, status


# Goal 4: broken versions of your tools. Each one is added to the end of a copy of your lab6_tools.py,
# so it wraps your own code. Your tests should fail on each one.
MUTANTS = [
    ("lookup_ip gives back None for an IP the API doesn't know (404), not an error dict",
     "Add a test that looks up an IP the stand-in API doesn't know, and checks for \"not_found\".",
     '''
_checker_lookup_ip = lookup_ip


def lookup_ip(ip):
    result = _checker_lookup_ip(ip)
    if isinstance(result, dict) and result.get("error") == "not_found":
        return None
    return result
'''),
    ("lookup_ip calls a wrong key (403) \"not_found\"",
     "Add a test that sets a wrong key in os.environ, and checks for \"not_allowed\".",
     '''
_checker_lookup_ip = lookup_ip


def lookup_ip(ip):
    result = _checker_lookup_ip(ip)
    if isinstance(result, dict) and result.get("error") == "not_allowed":
        return {"error": "not_found"}
    return result
'''),
    ("lookup_ip asks the API about text that isn't an IP",
     "Add a test that gives lookup_ip something like \"../admin\", and checks for \"not_an_ip\".",
     '''
import ipaddress as _checker_ipaddress

_checker_lookup_ip = lookup_ip


def lookup_ip(ip):
    try:
        _checker_ipaddress.ip_address(str(ip).strip())
    except ValueError:
        return {"error": "not_found"}
    return _checker_lookup_ip(ip)
'''),
    ("lookup_ip gives up on the first 429 (busy) and never asks again",
     "Add a test that looks up BUSY_ONCE, and checks that the answer comes back after a wait.",
     '''
import requests.adapters as _checker_adapters

_checker_lookup_ip = lookup_ip


def lookup_ip(ip):
    real_send = _checker_adapters.HTTPAdapter.send
    busy = []

    def send(self, request, **kwargs):
        if busy:
            return busy[0]
        response = real_send(self, request, **kwargs)
        if response.status_code == 429:
            busy.append(response)
        return response

    _checker_adapters.HTTPAdapter.send = send
    try:
        return _checker_lookup_ip(ip)
    finally:
        _checker_adapters.HTTPAdapter.send = real_send
'''),
    ("read_failed_logins uses > (more than) where the rule says min_count or more (>=)",
     "Add a test with an IP that has exactly min_count failed logins.",
     '''
_checker_read_failed_logins = read_failed_logins


def read_failed_logins(min_count=20):
    try:
        return _checker_read_failed_logins(int(min_count) + 1)
    except (TypeError, ValueError):
        return _checker_read_failed_logins(min_count)
'''),
]


# ---------- Goal 5: the data the brain works with ----------

FAILED = re.compile(r"Failed password for (?:invalid user )?\S+ from (\S+) port")


def failed_by_ip():
    """Failed logins per IP in data/logs/auth.log, counted the Lab 3 way."""
    counts = {}
    with open(AUTH_LOG, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = FAILED.search(line)
            if m:
                counts[m.group(1)] = counts.get(m.group(1), 0) + 1
    return counts


def ips_in(text):
    """Every IPv4 address written in the text, in order."""
    found = []
    for m in re.finditer(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d])", text):
        try:
            found.append(str(ipaddress.ip_address(m.group(0))))
        except ValueError:
            pass
    return found


def what_final_says_about(final, ip, ips):
    """The sentences of a final report about one IP: the one that names it, and the ones after it,
    up to the next sentence that names another IP. Also the IPs named in those same sentences."""
    about, together, mine = [], set(), False
    sentences = []
    for line in final.splitlines():  # each line is its own sentence, with any bullet ("- ", "* ", "1. ") left off
        line = re.sub(r"^\s*(?:[-*\u2022]|\d+[.)])\s+", "", line)
        sentences += re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", line)
    for sentence in sentences:
        named = [x for x in ips if re.search(rf"(?<![\d.]){re.escape(x)}(?![\d])", sentence)]
        if named:
            mine = ip in named
            if mine:
                together.update(named)
        if mine:
            about.append(sentence)
    return " ".join(about), together


NEGATIVE = re.compile(r"\bnot\b|n't\b|\bnever\b|\bno\b(?!\s+(?:doubt|question)\b)|\bneither\b|\bnor\b"
                      r"|\banything\s+but\b|\bfar\s+from\b|\bhardly\b|\bwithout\b|\black")


def says_plainly(text, word):
    """True if the text uses the word at least once with no "not", "isn't" or "never" earlier in the same part of
    the sentence (the part since the last comma, colon, semicolon or full stop)."""
    text = text.lower().replace("\u2019", "'").replace("\u2018", "'")
    for m in re.finditer(rf"\b{re.escape(word)}\b", text):
        clause = re.split(r"[,;:.!?()]", text[:m.start()])[-1]
        if not NEGATIVE.search(clause):
            return True
    return False


def not_json(word):
    """Python reads NaN and Infinity, but they aren't JSON, so a decisions file with them isn't valid."""
    raise ValueError(f"{word} isn't a JSON value")


class Lab6Goals(unittest.TestCase):
    """The 5 goals from the Lab 6 page, in the same order."""

    def setUp(self):
        if not TOOLS_FILE.exists():
            self.fail(f"Can't find {TOOLS_FILE}. Keep the lab6_tools.py the starter gives, in weeks/week6.")
        self.source = TOOLS_FILE.read_text(encoding="utf-8")
        self.r = rng()
        self.key = f"checker-key-{self.r.randint(10 ** 8, 10 ** 9)}"  # made up on each run; not a real key
        CheckerApi.KEY, CheckerApi.PLANS, CheckerApi.ASKED = self.key, {}, []
        self.api = LocalServer(("127.0.0.1", 0), CheckerApi)
        threading.Thread(target=self.api.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(self.api.server_close)
        self.addCleanup(self.api.shutdown)
        self.env = child_env(f"http://127.0.0.1:{self.api.server_port}", self.key)

    def asked(self, ip):
        return [key for path, key in CheckerApi.ASKED if path == f"/v1/ip/{ip}.json"]

    # ---------- Goal 1 ----------
    def test_goal_1_lookup_ip_asks_the_practice_api(self):
        ips = random_ips(self.r, 3)
        answers = {ip: random_intel(self.r, ip) for ip in ips}
        for ip in ips:
            CheckerApi.PLANS[f"/v1/ip/{ip}.json"] = [json_reply(answers[ip])]
        bad = ["../../admin", f"{ips[0]}/../../x", "drop table", "", "203.0.113"]
        calls = [("lookup_ip", [ip], {}) for ip in ips] + [("lookup_ip", [b], {}) for b in bad]
        calls.append(("lookup_ip", [ips[0]], {"CK_PRACTICE_KEY": None}))
        results = call(self.source, calls, self.env)
        for ip, result in zip(ips, results):
            got = result["value"]
            if got == {"error": "not_built_yet"}:
                self.fail("lookup_ip isn't built yet. Start with Step 1 on the Lab 6 page.")
            paths = sorted({path for path, _ in CheckerApi.ASKED})
            if not self.asked(ip):
                self.fail(f"lookup_ip({ip!r}) never asked the stand-in API for /v1/ip/{ip}.json. It asked for: "
                          f"{paths or 'nothing'}. Use the address in CK_API_BASE_URL, then /v1/ip/<ip>.json.")
            if any(key != self.key for key in self.asked(ip)):
                self.fail("The stand-in API didn't get the right key. Read it from CK_PRACTICE_KEY with "
                          "os.environ, and send it in the X-CK-Practice-Key header. Never type a key into code.")
            self.assertEqual(got, answers[ip],
                             f"lookup_ip({ip!r}) should give back the API's JSON as a dict: {answers[ip]!r}. "
                             f"It gave back: {str(got)[:160]}")
            if not result["timeouts"]:
                self.fail("lookup_ip asked the API, but not with requests.get. Use requests.get(url, headers=..., "
                          "timeout=TIMEOUT), as the Lab 6 page shows.")
            self.assertTrue(all(isinstance(t, (int, float)) and 0 < t <= 60 for t in result["timeouts"]),
                            "Each requests.get needs a timeout, like timeout=TIMEOUT. With no timeout, a slow API "
                            f"can keep your agent waiting forever. The timeouts it used: {result['timeouts']}")
        for text, result in zip(bad, results[len(ips):]):
            self.assertTrue(is_error(result["value"], "not_an_ip"),
                            f"lookup_ip({text!r}) should give back {{\"error\": \"not_an_ip\", ...}} and never ask the "
                            f"API. It gave back: {str(result['value'])[:120]}. Check the input first with "
                            "ipaddress.ip_address().")
        self.assertEqual(len(CheckerApi.ASKED), len(ips),
                         "Text that isn't an IP must never reach the URL. The API was asked for: "
                         f"{[path for path, _ in CheckerApi.ASKED][len(ips):]}")
        self.assertTrue(is_error(results[-1]["value"]),
                        "With no CK_PRACTICE_KEY set, lookup_ip should give back an error dict. Keep the given "
                        f"setting check at the top of lookup_ip. It gave back: {str(results[-1]['value'])[:120]}")

    # ---------- Goal 2 ----------
    def test_goal_2_lookup_ip_handles_every_answer(self):
        unknown, denied, busy_once, busy, no_header, broken, not_json_ip = random_ips(self.r, 7)
        wait, wait2 = self.r.randint(2, 9), self.r.randint(2, 9)
        body = random_intel(self.r, busy_once)
        body2 = random_intel(self.r, no_header)
        plans = {
            denied: [json_reply({"error": "forbidden"}, 403)],
            busy_once: [json_reply({"error": "rate_limited"}, 429, {"Retry-After": str(wait)}), json_reply(body)],
            busy: [json_reply({"error": "rate_limited"}, 429, {"Retry-After": str(wait2)})],
            no_header: [json_reply({"error": "rate_limited"}, 429), json_reply(body2)],
            broken: [json_reply({"error": "server"}, 500)],
            not_json_ip: [(200, b"<html><body>Oops</body></html>", {"Content-Type": "text/html"})],
        }
        for ip, plan in plans.items():
            CheckerApi.PLANS[f"/v1/ip/{ip}.json"] = plan
        dead = f"http://127.0.0.1:{dead_port()}"
        order = [unknown, denied, busy_once, busy, no_header, broken, not_json_ip]
        calls = [("lookup_ip", [ip], {}) for ip in order]
        calls.append(("lookup_ip", [unknown], {"CK_API_BASE_URL": dead}))
        got = dict(zip(order + ["network"], call(self.source, calls, self.env)))
        value = got[unknown]["value"]
        if value is None:
            self.fail("For an IP the API doesn't know (404), lookup_ip gave back None. Give back "
                      "{\"error\": \"not_found\", ...}, so the brain can read what happened.")
        self.assertTrue(is_error(value, "not_found"),
                        f"For an IP the API doesn't know (404), lookup_ip should give back {{\"error\": \"not_found\", "
                        f"...}}. It gave back: {str(value)[:120]}")
        self.assertEqual(len(self.asked(unknown)), 1, "After a 404, don't ask again: the answer won't change.")
        self.assertTrue(is_error(got[denied]["value"], "not_allowed"),
                        "When the API says 403 (a missing or wrong key), lookup_ip should give back "
                        f"{{\"error\": \"not_allowed\", ...}}. It gave back: {str(got[denied]['value'])[:120]}")
        self.assertEqual(len(self.asked(denied)), 1, "After a 403, don't ask again. Fix the key in .env instead.")
        once = got[busy_once]
        if len(self.asked(busy_once)) == 1:
            self.fail("The API said 429 (busy) once, and lookup_ip gave up. Wait the seconds in Retry-After, "
                      f"then ask again, up to {TRIES} times in all. It gave back: {str(once['value'])[:120]}")
        self.assertEqual(once["value"], body, "After one 429, the second ask worked. lookup_ip should give back "
                                              f"that answer. It gave back: {str(once['value'])[:120]}")
        self.assertEqual(once["waits"], [wait],
                         f"The 429 said Retry-After: {wait}. lookup_ip should wait that long once with time.sleep "
                         f"before it asks again. It waited: {once['waits'] or 'not at all'}")
        self.assertEqual(len(self.asked(busy)), TRIES,
                         f"The API said 429 every time. lookup_ip should ask {TRIES} times in all, then stop. "
                         f"It asked {len(self.asked(busy))} times. Is there a loop that never ends, or no loop?")
        self.assertTrue(is_error(got[busy]["value"], "rate_limited"),
                        f"After {TRIES} answers of 429, lookup_ip should give back {{\"error\": \"rate_limited\", "
                        f"...}}. It gave back: {str(got[busy]['value'])[:120]}")
        self.assertEqual(got[busy]["waits"], [wait2] * (TRIES - 1),
                         f"Between its {TRIES} asks, lookup_ip should wait {wait2} seconds (the Retry-After value), "
                         f"{TRIES - 1} times. Don't wait after the last ask: no ask comes next. It waited: "
                         f"{got[busy]['waits'] or 'not at all'}")
        self.assertEqual((got[no_header]["value"], got[no_header]["waits"]), (body2, [10]),
                         "A 429 with no Retry-After header: wait 10 seconds, then ask again. lookup_ip gave back "
                         f"{str(got[no_header]['value'])[:80]} and waited {got[no_header]['waits'] or 'not at all'}.")
        for ip, what, word in [(broken, "a 500 (the server had a problem)", "http_500"),
                               (not_json_ip, "a 200 whose body isn't JSON", "bad_json")]:
            self.assertTrue(is_error(got[ip]["value"], word),
                            f"For {what}, lookup_ip should give back {{\"error\": \"{word}\", ...}}, so the brain "
                            f"knows what went wrong. It gave back: {str(got[ip]['value'])[:120]}")
        self.assertTrue(is_error(got["network"]["value"], "network"),
                        "When the API can't be reached, requests.get raises an error. Catch "
                        "requests.RequestException and give back {\"error\": \"network\", ...}. It gave back: "
                        f"{str(got['network']['value'])[:120]}")

    # ---------- Goal 3 ----------
    def test_goal_3_read_failed_logins_reads_your_analyzer(self):
        r = self.r
        limit = r.choice(GOAL_3_LIMITS)
        by_ip = {ip: r.randint(1, 300) for ip in random_ips(r, r.randint(20, 35))}
        ips = list(by_ip)
        for ip, n in zip(ips[:6], [limit, limit, limit - 1, LIMIT, LIMIT, LIMIT - 1]):
            by_ip[ip] = n  # some exactly at each limit, and some one under
        keys = list(by_ip)
        r.shuffle(keys)
        by_ip = {ip: by_ip[ip] for ip in keys}
        try:
            results = call(self.source, [("read_failed_logins", [limit], {}), ("read_failed_logins", [str(limit)], {}),
                                         ("read_failed_logins", [], {}), ("read_failed_logins", ["lots"], {})],
                           self.env, by_ip=by_ip)
        except AssertionError as problem:
            if "TypeError" in str(problem) and "str" in str(problem):
                self.fail(f"{problem} A model may send the number as text, like \"20\". Turn it into a number "
                          "with int() first.")
            raise
        for (value, at), what in zip([(results[0]["value"], limit), (results[1]["value"], limit),
                                      (results[2]["value"], LIMIT)],
                                     [f"min_count {limit}", f"min_count {str(limit)!r} (text)", "no min_count"]):
            if value == {"error": "not_built_yet"}:
                self.fail("read_failed_logins isn't built yet. Start with Step 3 on the Lab 6 page.")
            want = [(ip, n) for ip, n in by_ip.items() if n >= at]
            hint = ""
            if "text" in what and value != results[0]["value"]:
                hint = " A model may send the number as text, like \"20\". Turn it into a number with int() first."
            elif "no min_count" in what:
                hint = " With no min_count, use the default, 20."
            self.assertTrue(isinstance(value, list) and all(isinstance(x, dict) and {"ip", "fails"} <= set(x)
                                                            for x in value),
                            f"With {what}, read_failed_logins should give back a list like [{{\"ip\": ..., \"fails\": "
                            f"...}}, ...]. It gave back: {str(value)[:160]}.{hint}")
            got = [(x["ip"], x["fails"]) for x in value]
            missed = sorted(set(want) - set(got))
            if missed and all(n == at for _, n in missed):
                self.fail(f"With {what}, it left out the IPs with exactly {at} failed logins. The rule is "
                          f"min_count or more: use >=, not >.{hint}")
            self.assertEqual(sorted(got), sorted(want),
                             f"The checker made a random report with {len(by_ip)} IPs. With {what}, "
                             f"read_failed_logins should give back the {len(want)} IPs with {at} or more fails. It "
                             f"gave back {len(got)}. Some values may be typed in instead of read from the file.{hint}")
            self.assertEqual([n for _, n in got], sorted((n for _, n in got), reverse=True),
                             "Put the most fails first: sort the list by \"fails\", biggest first (reverse=True).")
        self.assertTrue(is_error(results[3]["value"]),
                        "With min_count \"lots\", int() raises ValueError. Catch it and give back an error dict, "
                        f"like {{\"error\": \"bad_arguments\", ...}}. It gave back: {str(results[3]['value'])[:120]}")
        missing = call(self.source, [("read_failed_logins", [limit], {})], self.env)[0]["value"]
        self.assertTrue(is_error(missing, "file_not_found"),
                        "With no out/failed_logins.json, read_failed_logins should give back {\"error\": "
                        f"\"file_not_found\", ...}} that says to run the analyzer. It gave back: {str(missing)[:120]}")
        broken = call(self.source, [("read_failed_logins", [limit], {})], self.env,
                      report_text='{"203.0.113.45": 240,')[0]["value"]
        self.assertTrue(is_error(broken, "bad_json"),
                        "When out/failed_logins.json isn't valid JSON, read_failed_logins should give back "
                        f"{{\"error\": \"bad_json\", ...}}. It gave back: {str(broken)[:120]}")

    # ---------- Goal 4 ----------
    def test_goal_4_your_tests_catch_5_broken_tools(self):
        if not TESTS.exists():
            self.fail(f"Can't find {TESTS}. Keep the test file from the starter in weeks/week6.")
        tests = TESTS.read_text(encoding="utf-8")
        passed, ran, status = run_tests(self.source, tests)
        if ran is None:
            self.fail(f"Your tests didn't run: {status}. Run python weeks/week6/test_lab6_tools.py to see why.")
        self.assertTrue(passed, f"Your tests don't all pass on your lab6_tools.py yet ({status}). Run python "
                                "weeks/week6/test_lab6_tools.py. Fix the tool, or the test if the test is wrong.")
        missed = []
        for mistake, hint, code in MUTANTS:
            broken = self.source.rstrip("\n") + "\n\n\n# Added by check_goals.py: a broken version\n" + code
            still_passed, _, _ = run_tests(broken, tests)
            if still_passed:
                missed.append(f"A version where {mistake}. {hint}")
        if missed:
            self.fail(f"Your tests caught {len(MUTANTS) - len(missed)} of the {len(MUTANTS)} broken versions. "
                      "Every one of your tests still passed on these:\n  - " + "\n  - ".join(missed))

    # ---------- Goal 5 ----------
    def test_goal_5_the_brain_can_use_your_tools(self):
        info = call(self.source, [("$tools", [], {})], self.env)[0]["value"]
        tools, specs = info["tools"], info["specs"]
        self.assertEqual(sorted(tools or {}), ["lookup_ip", "read_failed_logins"],
                         "Keep the given TOOLS dict: read_failed_logins and lookup_ip.")
        for name, same in info["same"].items():
            self.assertTrue(same, f"TOOLS[{name!r}] should be the {name} function itself, the one the checker "
                                  "tests. The agent calls the tools through TOOLS. Keep the given TOOLS line.")
        self.assertTrue(isinstance(specs, list) and all(isinstance(s, dict) for s in specs),
                        "TOOL_SPECS should be a list with one tool_spec(...) for each tool.")
        names = [(s.get("function") or {}).get("name") for s in specs]
        self.assertEqual(sorted(n for n in names if n), sorted(tools),
                         f"TOOL_SPECS should describe each tool once: read_failed_logins and lookup_ip. It describes: "
                         f"{names or 'nothing yet'}. Use tool_spec(...) for each one (Step 4).")
        self.assertEqual(len(names), len(set(names)), f"TOOL_SPECS describes a tool twice: {names}")
        for spec in specs:
            function = spec.get("function") or {}
            name = function.get("name")
            params = function.get("parameters") or {}
            self.assertEqual(spec.get("type"), "function",
                             f"The spec for {name} needs \"type\": \"function\" at the top. Use tool_spec(...).")
            self.assertEqual(params.get("type"), "object",
                             f"The spec for {name} needs \"type\": \"object\" in its parameters. Use tool_spec(...).")
            props, required = params.get("properties") or {}, params.get("required") or []
            have = {p for p, _ in tools[name]}
            must = {p for p, has_default in tools[name] if not has_default}
            self.assertEqual(set(props), have,
                             f"The spec for {name} lists the arguments {sorted(props)}, but the function takes "
                             f"{sorted(have)}. The names must match, or a model sends args the tool can't take.")
            self.assertEqual(set(required), must,
                             f"The spec for {name} says {sorted(required)} are required. The function needs "
                             f"{sorted(must) or 'none of them'}: an argument with a default isn't required.")
            want = {"ip": ("string",), "min_count": ("integer", "number")}
            for arg, kinds in want.items():
                if arg in props:
                    self.assertIn((props[arg] or {}).get("type"), kinds,
                                  f"In the spec for {name}, {arg} should have \"type\": \"{kinds[0]}\".")
            description = function.get("description")
            self.assertTrue(isinstance(description, str) and len(description.split()) >= 5,
                            f"The spec for {name} needs a description: a full sentence that says what the tool "
                            "does. A model picks its tools by these words.")
        self.check_decisions()

    def check_decisions(self):
        if not DECISIONS.exists():
            self.fail(f"Can't find {DECISIONS}. Keep the my_decisions.json the starter gives, and fill it in (Part E).")
        try:
            data = json.loads(DECISIONS.read_text(encoding="utf-8"), parse_constant=not_json)
        except ValueError as error:
            self.fail(f"my_decisions.json isn't valid JSON yet: {error}. Check for a missing comma or quote. "
                      "Compare it with example_decisions.json.")
        decisions = data.get("decisions") if isinstance(data, dict) else data
        self.assertTrue(isinstance(decisions, list) and all(isinstance(d, dict) for d in decisions),
                        "my_decisions.json should be in the same shape as example_decisions.json: "
                        "{\"about\": ..., \"decisions\": [ {...}, {...} ]}.")
        first = decisions[0] if decisions else {}
        self.assertTrue(first.get("tool") == "read_failed_logins" and isinstance(first.get("args", {}), dict)
                        and str(first.get("args", {}).get("min_count", LIMIT)) == str(LIMIT),
                        "Step 1 of my_decisions.json should look first: read_failed_logins with "
                        f"{{\"min_count\": {LIMIT}}}. Dana asked about every IP with {LIMIT} or more fails.")
        counts = failed_by_ip()
        intel = json.loads(INTEL.read_text(encoding="utf-8"))
        flagged = sorted(ip for ip, n in counts.items() if n >= LIMIT)
        seen, looked, ticketed = [], [], set()
        for number, decision in enumerate(decisions, start=1):
            if "final" in decision:
                break
            name, args = decision.get("tool"), decision.get("args", {})
            self.assertIn(name, TOOL_ARGS, f"Step {number} asks for {name!r}. This agent has 3 tools: "
                                           "read_failed_logins, lookup_ip and open_ticket.")
            self.assertTrue(isinstance(args, dict) and set(args) <= TOOL_ARGS[name] and NEEDED[name] <= set(args),
                            f"Step {number} gives {name} the args {args!r}. {name} takes {sorted(TOOL_ARGS[name])}, "
                            f"and needs {sorted(NEEDED[name]) or 'none of them'}.")
            why = decision.get("why")
            self.assertTrue(isinstance(why, str) and len(why.split()) >= 3,
                            f"Step {number} has no \"why\" yet, or only a word or two. Say why the brain picks this "
                            "step, so Dana can follow its thinking.")
            if name == "read_failed_logins":
                try:
                    at = int(args.get("min_count", LIMIT))
                except (TypeError, ValueError):
                    at = None
                seen += [ip for ip, n in counts.items() if at is not None and n >= at and ip not in seen]
            elif name == "lookup_ip":
                self.assertIn(args["ip"], seen, f"Step {number} looks up {args['ip']!r}, but no earlier "
                                                "read_failed_logins step gave it back. A brain acts only on what "
                                                "it has looked at.")
                self.assertIn(args["ip"], flagged, f"Step {number} looks up {args['ip']!r}, which isn't on Dana's list "
                                                   f"of IPs with {LIMIT} or more failed logins. Look up only those.")
                if args["ip"] not in looked:
                    looked.append(args["ip"])
            else:
                text = f"{args.get('title', '')} {args.get('details', '')}"
                named = sorted(set(ips_in(text)))
                self.assertTrue(named, f"Step {number} opens a ticket, but its title and details don't name an IP. "
                                       f"Name the IP it's for. It looked up: {looked or 'nothing yet'}")
                strangers = [ip for ip in named if ip not in looked]
                self.assertFalse(strangers, f"Step {number} opens a ticket that names {strangers}, but no earlier "
                                            f"lookup_ip step looked that up. It looked up: {looked or 'nothing yet'}")
                self.assertIn(args.get("severity", "medium"), LEVELS,
                              f"Step {number}: a ticket's severity should be low, medium or high. "
                              f"It's {args.get('severity')!r}.")
                self.assertEqual(len(named), 1,
                                 f"Step {number} opens one ticket for {len(named)} IPs: {named}. Dana asked for a "
                                 "ticket for each one, so each ticket names only its own IP.")
                ticketed.update(named)
        else:
            self.fail("my_decisions.json never says it's done. End it with a {\"final\": ...} decision: the report "
                      "for Dana.")
        self.assertLessEqual(number - 1, MAX_STEPS,
                             f"my_decisions.json has {number - 1} tool steps before its final. The agent stops after "
                             f"{MAX_STEPS}, so it never gets there.")
        missed = [ip for ip in flagged if ip not in looked]
        self.assertFalse(missed, f"Dana asked about every IP with {LIMIT} or more failed logins. Your brain never "
                                 f"looked up: {missed}")
        bad = [ip for ip in looked if intel.get(ip, {}).get("reputation") == "malicious" and ip not in ticketed]
        self.assertFalse(bad, f"The practice API calls these IPs malicious, but no ticket names them: {bad}. Dana "
                              "asked for a ticket for each one.")
        final = decisions[number - 1]["final"]
        self.assertIsInstance(final, str, "The final report should be text in quotes: {\"final\": \"...\"}. "
                                          f"Yours is {type(final).__name__}.")
        left_out = [ip for ip in looked if not re.search(rf"(?<![\d.]){re.escape(ip)}(?![\d])", final)]
        self.assertFalse(left_out, f"The final report should name every IP the brain looked up. It doesn't name: "
                                   f"{left_out}")
        for ip in looked:
            word = intel.get(ip, {}).get("reputation", "not found")
            about, together = what_final_says_about(final, ip, looked)
            mixed = sorted(x for x in together if intel.get(x, {}).get("reputation", "not found") != word)
            self.assertFalse(mixed, f"The final report names {ip} in the same sentence as {mixed}, but the API rates "
                                    "them differently. So a reader can't tell which word goes with which IP. Give "
                                    "each IP its own sentence, or group only IPs the API rates the same.")
            self.assertTrue(says_plainly(about, word),
                            f"The final report names {ip}, but doesn't say what the API said about it. The practice "
                            f"API calls it {word!r}. Say that, and what you did. About {ip} it says: {about[:160]!r}")


def show_output():
    """Print how your own tests do, so you can see them before the goals."""
    print("Your own tests (python weeks/week6/test_lab6_tools.py):")
    try:
        if not TESTS.exists():
            print("    Can't find weeks/week6/test_lab6_tools.py yet.")
        else:
            _, ran, status = run_tests(TOOLS_FILE.read_text(encoding="utf-8"), TESTS.read_text(encoding="utf-8"))
            print(f"    Ran {ran} tests: {status}" if ran is not None else f"    They didn't run: {status}")
    except (OSError, AssertionError) as problem:
        print("   ", problem)
    print(flush=True)


if __name__ == "__main__":
    show_output()
    unittest.main(verbosity=2)
