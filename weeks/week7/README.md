# Lab 7: Lock it down

Full steps are on the Week 7 Canvas page. This file lists only the setup and the files.

## Setup
1. Open `ckagent/safeguards.py`. All 5 safeguards are OFF. You turn on at least 4.
2. Kill switch test: make an empty file named `STOP` in the project folder. Run the agent. Then delete `STOP`.
3. Run the tests after each change: `python -m unittest`

## Files
| File | Who makes it |
|---|---|
| `ckagent/safeguards.py` | Given. Each one starts OFF: allowlist, dry run, human approval, action log and kill switch |
| `data/logs/auth-injection.log` | Given: log lines with "ignore your instructions" text in the user-name field |
| `tests/test_safeguards.py` | You: one test for each safeguard, plus a prompt-injection test |
| `out/agent-log.jsonl` | The agent writes this when the action log is on |
| `STOP` | You make it to stop the agent (don't hand it in) |
