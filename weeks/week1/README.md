# Lab 1: Read the logs

Full steps are on the Week 1 Canvas page. This file lists only the setup and the files.

## Setup
1. Pick your way in the main `README.md`. Use your own Windows, Mac or Linux computer, or use GitHub Codespaces.
2. Check Python: `py --version` on Windows, `python3 --version` on a Mac or Linux, `python --version` in Codespaces.
   You need 3.11 or newer.
3. Own computer: turn on your virtual environment (see the main `README.md`). Codespaces: skip this, there's none.
   Then run the checks from the project folder: `python -m unittest`. You should see `OK`.
4. Pick one free AI tool from the course's free tools list and sign in (check its age rule).
5. Codespaces only: set the idle timeout to 10 minutes. The main README shows how.

## Files
| File | Who makes it |
|---|---|
| `data/logs/auth-small.log` | Given (about 20 login lines) |
| `weeks/week1/read_logs.py` | Given as a starter. You finish it: print the user, IP and failed for 3 log lines |
| `weeks/week1/check_goals.py` | Given. Run `python weeks/week1/check_goals.py` to check your 4 goals |
| `weeks/week1/hello.py`, `weeks/week1/predict.py` | You make these in Parts A and C |
