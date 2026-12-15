# Lab 4: your tests for the new feature. Write them BEFORE you accept the AI's code.
# Copper Kettle Dental is a made-up company. These log lines are fake.
#
# Run them from your helper-agent folder:  python weeks/week4/test_analyzer.py
#
# This file says "import analyzer", not "from analyzer import ...". That way a function
# that isn't written yet makes only its own tests fail, and the other tests still run.
import unittest

import analyzer

# 2 lines from data/logs/auth-v2.log: a failed login, and a login that worked.
FAIL = "2026-03-12T23:10:20-05:00 host=vpn01 svc=sshd event=auth_failure user=tbanks src=203.0.113.99 port=52111"
WIN = ("2026-03-12T23:23:41-05:00 host=vpn01 svc=sshd event=auth_success user=tbanks src=203.0.113.99 port=58205 "
       "method=password")


class TestNewFormat(unittest.TestCase):
    """Each test calls one function on a value you know the answer for, and checks what comes back."""

    def test_parse_line_reads_a_failed_login(self):
        self.assertEqual(analyzer.parse_line(FAIL), ("203.0.113.99", "tbanks"))

    def test_find_break_ins_finds_a_login_after_failed_logins(self):
        lines = [FAIL, FAIL, FAIL, WIN]
        want = [{"ip": "203.0.113.99", "user": "tbanks", "fails": 3}]
        self.assertEqual(analyzer.find_break_ins(lines, 2), want)

    # TODO Part C: add your own tests here, before you ask the AI for any code.
    #              Give each rule on the Lab 4 page at least one test:
    #              - parse_line gives back None for an invalid_user line, and for a broken line.
    #              - find_break_ins counts exactly the limit as a break-in (>=).
    #              - It counts only the failed logins that come before the login that worked.
    #              - It counts by IP, not by user.
    #              Each test's name starts with test_ and says what it checks.


if __name__ == "__main__":
    unittest.main(verbosity=2)
