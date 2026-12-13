# Lab 3: Automate it

Full steps are on the Week 3 Canvas page. This file lists only the setup and the files.

## Setup (real files, venv and pip)
1. Own computer: open the project folder. Make a virtual environment and turn it on:
   `python -m venv .venv`, then Mac `source .venv/bin/activate` or Windows `.venv\Scripts\activate`.
   Codespaces: skip this step; the codespace is already set up.
2. Install the libraries: `pip install -r requirements.txt`
3. Check: `python -m unittest` ends with `OK`.

## Files
| File | Who makes it |
|---|---|
| `data/logs/auth.log` | Given (it has some messy lines on purpose) |
| `weeks/week3/analyzer.py` | You: 4 small functions, plus a `__main__` guard |
| `weeks/week3/test_analyzer.py` | You: tests for each function |
| `out/report.txt`, `out/failed_logins.json` | Your analyzer writes these |
