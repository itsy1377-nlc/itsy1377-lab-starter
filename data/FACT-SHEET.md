# Copper Kettle Dental: Fact Sheet

> **FICTIONAL.** Copper Kettle Dental is a made-up dental office for the ITSY-1377 course.
> Every person, computer, address and log line here is fake.
> **All data is fake. Never use real data** (not from work, school, or your own accounts).

## The office
- A small dental office in a made-up town. Time zone: Central (America/Chicago).
- About 30 staff work here. The biggest groups:
  - 3 dentists, 6 hygienists and 7 dental assistants
  - 5 front desk and 3 billing
- One of each of these:
  - office manager
  - sterilization tech
  - treatment coordinator
  - supply coordinator
- Plus IT.
- Hours: Mon-Thu 7:30 AM-5:30 PM, Fri 7:30 AM-2:00 PM, Sat 8:00 AM-noon. Closed Sunday.
- This data covers IT systems and staff accounts only. **There are no patient records in it.**

## People you'll meet
| Name | Job | Username |
|---|---|---|
| Dana Kowalski | **IT lead** (the whole IT team, full time) | `dkowalski` |
| Marcus Lee | **IT helper**, part time (Tue and Thu afternoons) | `mlee` |
| Dr. Elena Marsh | Dentist and practice owner | `emarsh` |
| Joanna Whitfield | Office manager | `jwhitfield` |

Usernames are first initial + last name. Staff email is `username@ckdental.test`.

## Systems (from `assets/assets.json`)
| Host | IP | What it does | Importance |
|---|---|---|---|
| `fw01.ckd.test` | 10.20.0.1 | Firewall and internet router | high |
| `vpn01.ckd.test` | 10.20.0.5 | VPN and SSH gateway for remote staff (internet-facing) | high |
| `dc01.ckd.test` | 10.20.0.10 | Directory and sign-in server (staff accounts) | high |
| `files01.ckd.test` | 10.20.0.15 | File server (office documents) | high |
| `pms01.ckd.test` | 10.20.0.20 | Practice management server (schedule and billing app) | high |
| `mon01.ckd.test` | 10.20.0.25 | Monitoring server (uptime checks) | low |
| `web01.ckd.test` | 10.20.0.30 | Public website (internet-facing) | medium |
| `portal01.ckd.test` | 10.20.0.31 | Online booking portal (internet-facing) | high |
| `mailgw01.ckd.test` | 10.20.0.35 | Email filter gateway | medium |
| `backup01.ckd.test` | 10.20.0.40 | Backup server | high |
| `xray01.ckd.test` | 10.20.0.50 | Dental imaging workstation | medium |
| `print01.ckd.test` | 10.20.0.60 | Front office printer and scanner | low |
| `phone01.ckd.test` | 10.20.0.70 | Office phone system | medium |
| `wifi01.ckd.test` | 10.20.0.80 | Wi-Fi controller (staff and guest Wi-Fi) | low |
| `fd-pc01.ckd.test` | 10.20.0.101 | Front desk PC 1 | medium |
| `fd-pc02.ckd.test` | 10.20.0.102 | Front desk PC 2 | medium |
| `fd-pc03.ckd.test` | 10.20.0.103 | Front desk PC 3 | medium |
| `itadmin01.ckd.test` | 10.20.0.120 | IT lead's admin laptop | high |
| `itlaptop02.ckd.test` | 10.20.0.121 | IT helper's laptop | medium |

## The IT lead's request
> "We're drowning in alerts. Can you build us an AI agent that handles them?
> Ideally before our audit next month." (Dana Kowalski, IT lead)

## The alert pile
- All tools together send about **120 alerts a day**. Dana and Marcus clear about **100 a day**.
- The security queue (`alerts/alerts.json`) got **294 alerts in 14 days** (about 21 a day).
  The team closed about 14 a day, oldest first. **102 were still open** on March 15.

## Data rules
- **All data is fake. Never use real data.** Do not paste real logs, names or passwords into a lab or an AI tool.
- Outside IPs come only from example ranges (192.0.2.x, 198.51.100.x, 203.0.113.x). Office IPs are 10.20.0.x.
- Web and email names end in `.test` or are `example.com`, `example.net`, `example.org`. Never click them.
- Dates: March 2-15, 2026. Clocks jump ahead one hour on Sunday, March 8 (daylight saving time).
