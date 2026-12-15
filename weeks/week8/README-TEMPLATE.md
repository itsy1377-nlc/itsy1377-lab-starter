# (Your agent's name): a helper for Copper Kettle Dental

> Copper Kettle Dental is a made-up dental office for a college course. Every name, IP address, log and alert
> in this project is fake.

## What it does
(2 or 3 sentences. Your mission, the data it reads, and what it gives the IT lead. Example: "It reads the
login log, finds password guessing, and writes a triage report for Dana. It never locks an account by itself.")

## Set it up
(The steps for a clean copy. Name the Python version you used.)

1. Make a virtual environment and turn it on (Mac or Linux: `python3 -m venv .venv`, then
   `source .venv/bin/activate`. Windows: `py -m venv .venv`, then `.venv\Scripts\activate`).
2. `pip install -r requirements.txt`

## Run it with no key (the stand-in brain)
(The exact command, and the decisions file it reads. Graders run it this way.)

`python run_agent.py --brain standin --decisions decisions/my_mission.json`

(Say what it writes and where, for example `out/triage-report.md`.)

## Run the tests
`python -m unittest`

(Say how many tests there are. They need no `.env` file and no internet.)

## Use a real AI model (optional)
(Name the 3 settings by name only: `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`. Say to copy `.env.example` to
`.env` and fill it in. Never put a real key in this file.)

## Safeguards
(One line each: the safeguard, its file and function, and its test.)

## Known limits
(At least 1 thing it can't do yet, and what could go wrong because of it.)

## AI disclosure
(The same 3 lines that end your package document.)

- Tools: which AI tool or tools you used, or "None" (then "None" on the next 2 lines too).
- How and on what: what you asked it to do, and for which part.
- How I checked it: what you did to make sure the output was right.
