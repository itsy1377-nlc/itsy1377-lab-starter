# Lab 2: Find the patterns
# Copper Kettle Dental is a made-up company. These log lines are fake.
#
# Run it from your helper-agent folder:  python weeks/week2/count_failures.py
# Check your goals:                      python weeks/week2/check_goals.py

# Set up
LOG_FILE = "data/logs/auth.log"
LIMIT = 20  # flag any IP or user with MORE failed logins than this


def read_lines(path):
    """Given: return every line of the file as a list of strings. Week 3 explains files."""
    with open(path, encoding="utf-8") as log:
        return log.read().splitlines()


# Convert
def parse_failed(line):
    """Return (user, ip) for a failed-login line. Return None for any other line."""
    # TODO Step 1: if the line has no "Failed password" in it, return None.
    # TODO Step 1: split the line into words. Pick out the user and the IP, and return them.
    #              Watch out for "invalid user" lines and lines that are cut short.
    return None


def count_failures(lines):
    """Count failed logins per IP and per user. Return the 2 dicts: by_ip, by_user."""
    by_ip = {}
    by_user = {}
    # TODO Step 2: loop over the lines. For each failed login, add 1 to its IP's count
    #              and 1 to its user's count (the counting pattern).
    return by_ip, by_user


def over_limit(counts, limit):
    """Return a list of the keys whose count is more than limit."""
    flagged = []
    # TODO Step 3: loop over counts.items(). Keep each key whose count is more than limit.
    return flagged


# Report (given: you don't need to change this part)
lines = read_lines(LOG_FILE)
by_ip, by_user = count_failures(lines)
print(f"lines={len(lines)} failed={sum(by_ip.values())} ips={len(by_ip)} users={len(by_user)}")
for ip in over_limit(by_ip, LIMIT):
    print(f"FLAG ip={ip} failed={by_ip[ip]}")
for user in over_limit(by_user, LIMIT):
    print(f"FLAG user={user} failed={by_user[user]}")
