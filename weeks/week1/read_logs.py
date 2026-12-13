# Lab 1: Read the logs
# Copper Kettle Dental is a made-up company. These log lines are fake.

# Set up: three lines copied from data/logs/auth-small.log
line1 = "Mar  4 01:12:36 web01 sshd[8916]: Failed password for root from 203.0.113.45 port 56977 ssh2"
line2 = "Mar  4 20:43:44 vpn01 sshd[44836]: Accepted password for emarsh from 198.51.100.61 port 35264 ssh2"
line3 = "Mar  5 22:01:59 vpn01 sshd[19010]: Failed password for kmori from 192.0.2.77 port 39100 ssh2"

# Convert: split line 1 into a list of words
words1 = line1.split()
user1 = words1[8]

# Report
print(f"user={user1}")
