# Lab 4: AI pair-coder

Full steps are on the Week 4 Canvas page. This file lists only the setup and the files.

## Setup
1. Copy your Week 3 `analyzer.py` into `weeks/week4/`. Copy only that file. This folder already has its own `test_analyzer.py`.
   Is your Week 3 analyzer not done yet? You can start from the course's copy instead. Run `python unlock.py` and paste the password from the Lab 3 answer page. Part A on the Lab 4 page has the steps.
2. Open the AI tool you picked in Lab 1. Never paste passwords, keys or real data into it. Use only the fake data in this repo.
3. Turn on your virtual environment, as in Lab 3.
4. Run every command from the `helper-agent` folder. In Codespaces, that's your repo's folder.

## Files
| File | Who makes it |
|---|---|
| `data/logs/auth-v2.log` | Given (the same events as `auth.log`, in the new log format) |
| `weeks/week4/analyzer.py` | You copy it from Week 3. Then you and the AI add the new check |
| `weeks/week4/test_analyzer.py` | Given as a starter with 2 tests. You add tests **before** you accept the AI's code. Run `python weeks/week4/test_analyzer.py` |
| `weeks/week4/check_goals.py` | Given. Run `python weeks/week4/check_goals.py` to check your 5 goals |
| `weeks/week4/lab4-notes.md` | Given as a fill-in form: your brief, your rounds with the AI, what it got wrong, and the AI disclosure block |
| `out/report.txt`, `out/failed_logins.json`, `out/break_ins.json` | Your analyzer writes these |
