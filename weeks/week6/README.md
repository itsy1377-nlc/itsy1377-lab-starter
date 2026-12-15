# Lab 6: Give it tools

Full steps are on the Week 6 Canvas page. This file lists only the setup and the files.

## Setup (keys go in .env, never in code)
1. Turn on your virtual environment, as in Lab 3. Run every command from the `helper-agent` folder.
2. Own computer: copy `.env.example` to a new file named `.env`.
   Windows: `copy .env.example .env`. Mac or Linux: `cp .env.example .env`.
   Check that git ignores it (all computers): `git check-ignore -v .env`
   Codespaces: add each setting as a Codespaces secret instead, then restart the codespace (see the main README).
3. Put in the practice API address and this term's practice key (`CK_API_BASE_URL`, `CK_PRACTICE_KEY`).
   Your instructor posts both in a Week 6 Canvas announcement. Never type them into a `.py` file.
4. Check your settings (keys are hidden): `python run_agent.py --check`
5. Run your Lab 4 analyzer once, so `out/failed_logins.json` is there: `python weeks/week4/analyzer.py`
   No working analyzer? `python unlock.py` saves the course's Lab 3 copy (the password is on the Lab 3 answer page).
6. Part F only: pick your own AI model and fill in the 3 `LLM_` settings. The course gives you none.
   See `docs/PROVIDERS.md`. No model works for you? See "No real model" below.

## Run it
- Your tests (no key, no internet): `python weeks/week6/test_lab6_tools.py`
- The agent with the stand-in brain: `python weeks/week6/lab6_agent.py`
- The example on the Lab 6 page: `python weeks/week6/lab6_agent.py --decisions weeks/week6/example_decisions.json`
- The agent with your own model: `python weeks/week6/lab6_agent.py --brain real`
- Your goals (no key, no internet): `python weeks/week6/check_goals.py`

The stand-in brain must keep working: grading uses it, with no key.

## No real model (Part F, last resort)
First, write the Part F answers for a run with no real model, as the Lab 6 page says. They can still earn full
points. Then, to see your agent and tools run the whole real path, use the fake model. It's a fake AI model on
your own computer (127.0.0.1). It isn't a real AI: it picks tools by fixed rules. It needs no account, no
internet and no install, and it costs nothing. Its run doesn't count as a real model's run, and it doesn't
replace your written answers.
1. Terminal 1: `python weeks/week6/fake_model.py`. It prints "FAKE MODEL" and 3 settings.
2. In `.env`, set the 3 `LLM_` settings it printed: `LLM_BASE_URL=http://127.0.0.1:8765/v1`,
   `LLM_API_KEY=made-up-key` (any made-up text, never a real key) and `LLM_MODEL=fake-model`.
   Codespaces: a secret wins over `.env`. If you have `LLM_` secrets, start the Terminal 2 command with the
   3 settings: `LLM_BASE_URL=http://127.0.0.1:8765/v1 LLM_API_KEY=made-up-key LLM_MODEL=fake-model python ...`
3. Terminal 2: `python weeks/week6/lab6_agent.py --brain real`. Its report starts "FAKE MODEL".
4. Stop the fake model with Ctrl+C. Put your own model's settings back when you have one.

**Your capstone (Week 8).** The steps are the same. In Terminal 2, run your mission's own command with
`--brain real`, like `python run_agent.py --brain real`. With no `read_failed_logins` tool, the fake model calls
your read tools by fixed rules, then writes a report. A read tool's name starts with a word like `read`, `get` or
`list`, with no action word like `lock` or `send`. Its description ends with "Read only." Add those 2 words to
the end of each read tool's description. The fake model never calls any other tool. Your Part 5 says you used
the fake model.

## Files
| File | Who makes it |
|---|---|
| `.env` | You. Never hand it in, never upload it, never paste it into AI |
| `weeks/week6/lab6_tools.py` | Given as a starter. You and AI build `read_failed_logins`, `lookup_ip` and `TOOL_SPECS`. It stands alone: don't import `ckagent` in it |
| `weeks/week6/test_lab6_tools.py` | Given with 3 tests and a stand-in practice API on your own computer. You add tests in Part D |
| `weeks/week6/lab6_agent.py` | Given: runs the course's agent loop with your 2 tools and the course's `open_ticket` |
| `weeks/week6/example_decisions.json` | Given: the example run on the Lab 6 page |
| `weeks/week6/my_decisions.json` | Given as a starter. You write Dana's job as stand-in decisions in Part E |
| `weeks/week6/check_goals.py` | Given. It starts its own stand-in API, so it needs no key |
| `weeks/week6/lab6-notes.md` | Given: the parts of your Lab 6 notes, as plain text. The Word template has the same parts |
| `ckagent/brains.py` | Given: `OpenAICompatBrain` talks to your model in Part F |
| `weeks/week6/fake_model.py` | Given: a fake AI model for testing, on your own computer. A last resort for Part F and the capstone demo. Not a real AI |
| `docs/PROVIDERS.md` | Given: settings for each AI service |
| `out/failed_logins.json` | Your Lab 4 analyzer writes this |
| `out/actions.jsonl` | The agent writes this when it opens a ticket |

## Hand it in
Upload 4 files to the Lab 6 assignment: your notes as a .docx file, `lab6_tools.py`,
`test_lab6_tools.py` and `my_decisions.json`. Never upload `.env`.
