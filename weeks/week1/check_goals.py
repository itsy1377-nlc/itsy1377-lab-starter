"""Check the 4 goals for Lab 1's read_logs.py.

Run it from your helper-agent folder:

    python weeks/week1/check_goals.py

Each goal prints "ok" or "FAIL" with a short reason. A FAIL is a "not yet":
fix one thing, save, and run this again. This file only reads your script.
It never changes it.
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "read_logs.py"

# The output the Lab 1 page shows, for the three starter lines.
EXPECTED = [
    "user=root ip=203.0.113.45 failed=True",
    "user=emarsh ip=198.51.100.61 failed=False",
    "user=kmori ip=192.0.2.77 failed=True",
]

# Goal 4 swaps all three lines for other lines from the log, then checks the output
# changes to match. Each swap flips "failed", so typed-in values can't pass.
SWAPS = {
    "line1": ("Mar  3 11:42:43 files01 sshd[58961]: Accepted password for dkowalski from 10.20.0.120 port 51849 ssh2",
              "user=dkowalski ip=10.20.0.120 failed=False"),
    "line2": ("Mar  5 22:03:40 vpn01 sshd[7149]: Failed password for jford from 192.0.2.77 port 57312 ssh2",
              "user=jford ip=192.0.2.77 failed=True"),
    "line3": ("Mar  4 01:30:40 files01 sshd[50071]: Accepted publickey for backup_svc from 10.20.0.40 port 52856 ssh2",
              "user=backup_svc ip=10.20.0.40 failed=False"),
}

LINE_SHAPE = re.compile(r"^user=\S+ ip=\S+ failed=(True|False)$")

# Small format slips in the labels don't count against you: "User=", extra spaces,
# "failed=true". The values themselves (user name, IP) must match exactly.
LOOSE_LINE = re.compile(
    r"^\s*user\s*=\s*(\S+)\s+ip\s*=\s*(\S+)(?:\s+failed\s*=\s*(true|false))?\s*$", re.IGNORECASE)


def tidy(line):
    """Rewrite a line's labels the standard way, keeping its values as they are."""
    match = LOOSE_LINE.match(line)
    if not match:
        return " ".join(line.split())
    user, ip, failed = match.groups()
    if failed is None:  # Step 2's line has no "failed" part yet
        return f"user={user} ip={ip}"
    return f"user={user} ip={ip} failed={failed.capitalize()}"


def assignment(name):
    """Matches a line like: line1 = "..." (at the start of a line)."""
    return re.compile(rf"^{name}\s*=.*$", re.MULTILINE)


def run(source):
    """Run a copy of the script's source text and return its output lines."""
    with tempfile.TemporaryDirectory() as temp:
        copy = Path(temp) / "read_logs.py"
        copy.write_text(source, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(copy)],
            capture_output=True, text=True, timeout=30,
        )
    if result.returncode != 0:
        last = (result.stderr.strip().splitlines() or ["(no error text)"])[-1]
        raise AssertionError(f"read_logs.py stopped with an error: {last}")
    return [line.rstrip() for line in result.stdout.splitlines() if line.strip()]


class Lab1Goals(unittest.TestCase):
    """The 4 goals from the Lab 1 page, in the same order."""

    def setUp(self):
        if not SCRIPT.exists():
            self.fail(f"Can't find {SCRIPT}. Is read_logs.py in weeks/week1?")
        self.source = SCRIPT.read_text(encoding="utf-8")

    def output(self):
        return [tidy(line) for line in run(self.source)]

    def test_goal_1_line_1_shows_its_user_and_ip(self):
        lines = self.output()
        self.assertTrue(lines, "Your script printed nothing.")
        self.assertTrue(
            lines[0] == "user=root ip=203.0.113.45" or lines[0].startswith("user=root ip=203.0.113.45 "),
            f"The first line should start with 'user=root ip=203.0.113.45'. It was: {lines[0]!r}",
        )

    def test_goal_2_every_line_shows_user_ip_and_failed(self):
        lines = self.output()
        self.assertEqual(
            len(lines), 3,
            f"There should be 3 output lines, one per log line. There were {len(lines)}.",
        )
        for number, (line, expected) in enumerate(zip(lines, EXPECTED), start=1):
            self.assertRegex(
                line, LINE_SHAPE,
                f"Output line {number} should look like 'user=... ip=... failed=True'. It was: {line!r}",
            )
            hint = " If you swapped line3 in Step 4, put the original back." if number == 3 else ""
            self.assertEqual(
                line, expected,
                f"Output line {number} should be {expected!r}. It was: {line!r}.{hint}",
            )

    def test_goal_3_an_accepted_line_says_failed_false(self):
        lines = self.output()
        self.assertGreaterEqual(len(lines), 2, "There is no second output line yet.")
        self.assertTrue(
            lines[1].endswith("failed=False"),
            f"Line 2 is an 'Accepted' login, so it should end in 'failed=False'. It was: {lines[1]!r}",
        )

    def test_goal_4_your_code_finds_the_values(self):
        swapped = self.source
        for name, (log_line, _) in SWAPS.items():
            pattern = assignment(name)
            self.assertTrue(
                pattern.search(swapped),
                f"Goal 4 needs the line that starts with '{name} =' in read_logs.py. Put it back.",
            )
            # Swap only the first one; any later change to the line still runs on the new text.
            swapped = pattern.sub(lambda _, v=log_line, n=name: f"{n} = {v!r}", swapped, count=1)
        lines = [tidy(line) for line in run(swapped)]
        want = [expected for _, expected in SWAPS.values()]
        self.assertEqual(
            lines, want,
            "The checker swapped all 3 lines for other lines from the log, but your output did not change to match. "
            "Some values are typed in instead of found by your code.",
        )


def show_output():
    """Print what read_logs.py prints, so you can compare it with the Lab 1 page."""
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
