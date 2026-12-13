# Lab 3: Automate it
# Copper Kettle Dental is a made-up company. These log lines are fake.
#
# Run it from your helper-agent folder:  python weeks/week3/analyzer.py
# Run your own tests:                    python weeks/week3/test_analyzer.py
# Check your goals:                      python weeks/week3/check_goals.py
import json
import os

# Set up
LOG_FILE = "data/logs/auth.log"
REPORT_FILE = "out/report.txt"
JSON_FILE = "out/failed_logins.json"
LIMIT = 20  # FLAG any IP with this many failed logins or more


# Convert
def parse_line(line):
    """Return (ip, user) for a failed login line, or None for any other line."""
    # TODO Step 1: return None if the line doesn't contain "Failed password".
    # TODO Step 1: split the line into parts. Fewer than 6 parts, or no "from" and "port"
    #              in their places, gives None.
    # TODO Step 1: try int() on the port. A port that isn't a number gives None.
    # TODO Step 1: return (ip, user), counting from the end of the parts.
    return None


def load_events(path):
    """Return a list of (ip, user) for each failed login in the file at path."""
    events = []
    # TODO Step 2: open the file at path, with encoding="utf-8". Call parse_line on each line,
    #              and keep each result that isn't None.
    return events


def failed_by_ip(events):
    """Return a dict: each IP and how many failed logins came from it."""
    counts = {}
    # TODO Step 3: loop over the events. Add 1 to each IP's count (the counting pattern).
    return counts


def format_report(counts, limit):
    """Return the report text: one line per key, most fails first, then the total."""
    lines = []
    for name in sorted(counts, key=counts.get, reverse=True):
        # TODO Step 4: add a line like "203.0.113.45: 240", with " FLAG" at the end
        #              if the count is limit or more.
        pass
    # TODO Step 4: add the Total line.
    return "\n".join(lines)


# Run
def main():
    """Read the log, count the failed logins, and save the report and the JSON file."""
    # TODO Step 5: if LOG_FILE isn't there, print a short message that names it, then return.
    #              Use try and except FileNotFoundError, so there's no traceback.
    events = load_events(LOG_FILE)
    by_ip = failed_by_ip(events)
    report = format_report(by_ip, LIMIT)
    os.makedirs("out", exist_ok=True)  # Given: make the out folder if it isn't there yet
    # TODO Step 5: write report to REPORT_FILE, with "\n" at the end.
    #              Open it with mode "w" and encoding="utf-8".
    # TODO Step 5: save by_ip to JSON_FILE with json.dump(by_ip, f, indent=2).
    # TODO Step 5: print a line that says where you saved the 2 files.
    print(f"Found {len(events)} failed logins from {len(by_ip)} IPs.")


# TODO Step 6: put this call behind the __main__ guard, so importing this file doesn't run it.
main()
