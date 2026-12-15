# Lab 5: Design the agent

Full steps are on the Week 5 Canvas page. This file lists only the setup and the files.

## Setup
1. No key and no internet needed this week. Both agents use a **stand-in brain**: a fake brain that reads its decisions from a JSON file.
2. Turn on your virtual environment, as in Lab 3.
3. Run every command from the `helper-agent` folder. In Codespaces, that's your repo's folder.
4. Part A runs the course's agent: `python run_agent.py`
5. Parts B to D run your own small agent: `python weeks/week5/mini_agent.py` (the example). Or add a file name, like `python weeks/week5/mini_agent.py weeks/week5/broken_tool.json`

## Files
| File | Who makes it |
|---|---|
| `ckagent/loop.py` | Given: the course's agent loop (look, decide, act, check). You read it in Parts A and E |
| `weeks/week5/standin_decisions.json` | Given: the decisions the course's agent uses in Part A |
| `weeks/week5/mini_agent.py` | Given as a starter. You build its loop, step by step, in Part B |
| `weeks/week5/example_decisions.json` | Given: the example run on the Lab 5 page |
| `weeks/week5/my_brain.json` | Given as a starter. You write its decisions in Part C. Each step is `{"tool": ..., "args": {...}, "why": ...}` or `{"final": ...}` |
| `weeks/week5/broken_tool.json`, `broken_args.json`, `broken_forever.json` | Given: 3 brains that get it wrong, for Part D |
| `weeks/week5/check_goals.py` | Given. Run `python weeks/week5/check_goals.py` to check your 5 goals |
| `weeks/week5/lab5-notes.md` | Given: the parts of your Lab 5 notes, as plain text. The Word template has the same parts |
| `out/tickets.jsonl`, `out/steps.jsonl` | Your agent writes these |
| `out/actions.jsonl` | The course's agent writes this when it opens a ticket |

## Hand it in
Upload 3 files to the Lab 5 assignment: your notes as a .docx file, `mini_agent.py` and `my_brain.json`. Lab 5 is the only lab that takes a .json file.
