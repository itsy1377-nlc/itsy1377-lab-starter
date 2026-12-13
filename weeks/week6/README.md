# Lab 6: Give it tools

Full steps are on the Week 6 Canvas page. This file lists only the setup and the files.

## Setup (keys go in .env, never in code)
1. Pick your own AI model. The course gives you none. See `docs/PROVIDERS.md`.
2. Own computer: copy `.env.example` to `.env` and fill in your values.
   Codespaces: add each one as a Codespaces secret, then restart the codespace (see the main README).
3. Add the practice API address and key from the Week 6 Canvas page (`CK_API_BASE_URL`, `CK_PRACTICE_KEY`).
4. Check your settings (keys are hidden): `python run_agent.py --check`
5. Run with your model: `python run_agent.py --brain real`
6. The stand-in brain must still work, because grading uses it: `python run_agent.py` and `python -m unittest`

## Files
| File | Who makes it |
|---|---|
| `.env` | You (never hand it in, never upload it) |
| `ckagent/brains.py` | Given: `OpenAICompatBrain` talks to your model |
| `ckagent/tools.py` | Given: `lookup_ip` and `get_asset` call the practice API |
| `docs/PROVIDERS.md` | Given: settings for each service |
| `weeks/week6/my_decisions.json` | You: stand-in decisions that use the real tools |
