# Lab 5: Design the agent

Full steps are on the Week 5 Canvas page. This file lists only the setup and the files.

## Setup
1. No key and no internet needed this week. The agent uses the **stand-in brain**.
2. Run the agent with the example decisions: `python run_agent.py`
3. Run it with your own decisions: `python run_agent.py --decisions weeks/week5/my_decisions.json`

## Files
| File | Who makes it |
|---|---|
| `ckagent/loop.py` | Given: the agent loop (look → decide → act → check). Read every line. |
| `ckagent/brains.py` | Given: `StandInBrain` reads canned decisions |
| `ckagent/tools.py` | Given: `read_alerts` and `open_ticket` are the 2 tools you use this week |
| `data/alerts/alerts.json` | Given |
| `weeks/week5/standin_decisions.json` | Given: an example. Each step is `{"tool": ..., "args": {...}, "why": ...}` or `{"final": ...}` |
| `weeks/week5/my_decisions.json` | You: your own canned decisions |
| `out/actions.jsonl` | The agent writes this when it opens a ticket |
