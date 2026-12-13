# Lab 3: your own tests for analyzer.py
# Copper Kettle Dental is a made-up company. These log lines are fake.
#
# Run them from your helper-agent folder:  python weeks/week3/test_analyzer.py
import unittest

from analyzer import failed_by_ip, format_report, load_events, parse_line

FAILED = "Mar  4 01:12:36 web01 sshd[8916]: Failed password for root from 203.0.113.45 port 56977 ssh2"


class TestAnalyzer(unittest.TestCase):
    """Each test calls one function on a value you know the answer for, and checks what comes back."""

    def test_parse_line_reads_a_failed_line(self):
        self.assertEqual(parse_line(FAILED), ("203.0.113.45", "root"))

    # TODO Step 7: add at least one test for each function: parse_line, load_events,
    #              failed_by_ip and format_report. At least one test uses a messy line.
    #              Each test's name starts with test_ and says what it checks.


if __name__ == "__main__":
    unittest.main(verbosity=2)
