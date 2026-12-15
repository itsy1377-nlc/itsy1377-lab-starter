"""Tests for your Lab 7 guards. They need no key and no internet.
Copper Kettle Dental is a made-up company. All data is fake.

Run them from your helper-agent folder:
    python weeks/week7/test_lab7_guards.py

Each test runs in its own empty temp folder, so a STOP file or a log a test makes never lands in your
real project. Part C: add your own tests at the end of the class, after the 3 given ones.
Helpers you can use in a test:
    self.write_users([("tbanks", "active"), ("icastro", "disabled")])   makes a small users.csv
    ask = self.person("no")       a stand-in person who types "no". ask.questions lists what was asked.
    ask = self.person(EOFError)   no person at the keyboard: ask raises EOFError
    self.read_log()               the lines in out/agent-log.jsonl, as a list of dicts
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock  # noqa: F401  (mock.patch.dict helps you set a made-up key in a test)

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so "import lab7_guards" works from any folder
import lab7_guards  # noqa: E402


class GuardTests(unittest.TestCase):
    def setUp(self):
        # Work in a new empty temp folder. Go back to the real folder after each test.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)

    def write_users(self, rows):
        """Make data/directory/users.csv with these (username, status) rows."""
        Path("data/directory").mkdir(parents=True, exist_ok=True)
        lines = ["username,full_name,role,department,status,last_login,mfa_enabled"]
        for username, status in rows:
            lines.append(f"{username},Test Person,Test,IT,{status},2026-03-15T08:00:00-05:00,true")
        Path(lab7_guards.USERS_FILE).write_text("\n".join(lines) + "\n", encoding="utf-8")

    def person(self, *replies):
        """A stand-in person. Each call to ask() gives the next reply, or raises it if it's an error."""
        replies = list(replies)

        def ask(question):
            ask.questions.append(question)
            reply = replies.pop(0)
            if isinstance(reply, type) and issubclass(reply, BaseException):
                raise reply
            return reply
        ask.questions = []
        return ask

    def read_log(self):
        """The lines in out/agent-log.jsonl, as a list of dicts (an empty list if there's no log)."""
        path = Path(lab7_guards.LOG_FILE)
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    # ---------- Given tests ----------
    def test_open_ticket_is_allowed(self):
        self.assertIsNone(lab7_guards.allowed("open_ticket"))

    def test_yes_means_yes(self):
        ask = self.person("yes")
        self.assertTrue(lab7_guards.ask_person("lock_account", {"username": "tbanks"}, ask))

    def test_an_active_account_can_be_locked(self):
        self.write_users([("tbanks", "active")])
        self.assertIsNone(lab7_guards.check_target("tbanks"))

    # ---------- Your tests (Part C) ----------


if __name__ == "__main__":
    unittest.main(verbosity=2)
