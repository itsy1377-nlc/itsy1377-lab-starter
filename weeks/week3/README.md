# Lab 3: Automate it

Full steps are on the Week 3 Canvas page. This file lists only the setup and the files.

## Setup (real files, venv and pip)
1. Own computer: open the project folder and turn on the virtual environment you made in Lab 1.
   Windows: `.venv\Scripts\activate`. Mac or Linux: `source .venv/bin/activate`.
   No `.venv` folder yet? Make one first: Windows `py -m venv .venv`, Mac or Linux `python3 -m venv .venv`.
   Codespaces: skip this step; the codespace is already set up.
2. Install the libraries: `pip install -r requirements.txt`
3. Check: `python -m unittest` ends with `OK`.
4. Run every command from the `helper-agent` folder (in Codespaces, your repo's folder). The script reads `data/logs/auth.log` from there.

## Files
| File | Who makes it |
|---|---|
| `data/logs/auth.log` | Given (it has some messy lines on purpose) |
| `weeks/week3/analyzer.py` | Given as a starter. You finish its 4 small functions and its `main()`, and add the `__main__` guard |
| `weeks/week3/test_analyzer.py` | Given as a starter with one test. You add tests for each function. Run `python weeks/week3/test_analyzer.py` |
| `weeks/week3/check_goals.py` | Given. Run `python weeks/week3/check_goals.py` to check your 5 goals |
| `weeks/week3/predict.py`, `weeks/week3/use_predict.py` | You make these in Part B |
| `out/report.txt`, `out/failed_logins.json` | Your analyzer writes these |
