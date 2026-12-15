# Lab 7: Lock it down

Full steps are on the Week 7 Canvas page. This file lists only the setup and the files.
Copper Kettle Dental is a made-up company. All data is fake. Nothing here touches a real system.

## Setup
1. Turn on your virtual environment, as in Lab 3. Run every command from the `helper-agent` folder.
2. You need no key and no internet for Parts A to E. The guards and their tests run on your own computer.
3. Part E only: a real AI model, if you have one from Lab 6 (the 3 `LLM_` settings in `.env`). It's optional.

## Files
| File | Who makes it |
|---|---|
| `weeks/week7/lab7_guards.py` | Given as a starter, with every guard off. You and AI build the 5 guards. It stands alone: don't import `ckagent` in it |
| `weeks/week7/test_lab7_guards.py` | Given with 3 tests and helpers. You add a test for each guard in Part C |
| `weeks/week7/lab7_agent.py` | Given: runs the course's agent loop with your guards plugged in, and a `read_login_log` tool |
| `weeks/week7/example_decisions.json` | Given: the example run on the Lab 7 page |
| `weeks/week7/fooled_decisions.json` | Given: a brain that obeys the orders hidden in the log. Your guards must stop it |
| `weeks/week7/check_goals.py` | Given. It runs your guards with a made-up staff list, so it needs no key |
| `weeks/week7/secret_scan.py` | Given: looks for keys in your files (Part D) |
| `weeks/week7/pack_capstone.py` | Given: packs your capstone into one .zip for the build check, after it looks for keys |
| `weeks/week7/lab7-notes.md` | Given: the parts of your Lab 7 notes, as plain text. The Word template has the same parts |
| `weeks/week7/my_attack.log`, `my_attack.json` | You make these in Part E. Don't hand them in: paste what they show into your notes |
| `data/logs/auth-injection.log` | Given: portal01's login log, with orders to an AI typed into the user-name field |
| `data/directory/users.csv` | Given: the office's staff accounts. `check_target` reads it |
| `out/agent-log.jsonl` | Your `log_step` writes this: one line per step |
| `out/actions.jsonl` | An action tool writes this with `--live` |
| `STOP` | You make it to stop the agent. Don't hand it in |
