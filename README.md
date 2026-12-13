# ITSY-1377 Lab Starter: Copper Kettle Dental

> **Copper Kettle Dental is a made-up company. Every name, IP address, log and alert in this repo is fake.**

This repo is your lab workspace for the whole course. In it you build a **security helper agent**
for the Copper Kettle Dental IT team, one piece each week.

## Pick your way

Use any computer you like. Every way uses the same files and earns the same points, and you can switch at any time.

```
  Your own computer                         In your web browser
  ─────────────────                         ───────────────────
  Windows   Mac   Linux                     GitHub Codespaces
  (Python 3.11+, VS Code)                   (anyone, any time; also Chromebooks
                                             and locked work laptops)
```

### Your own computer: Windows, Mac or Linux

1. Install Python 3.11 or newer. Check it in a terminal:

   | Windows | Mac | Linux |
   |---|---|---|
   | `py --version` | `python3 --version` | `python3 --version` |

   Linux: Ubuntu 24.04 or newer works. Ubuntu 22.04 is too old, so use Codespaces.
   On Ubuntu or Debian, also run `sudo apt install python3-venv python3-pip`.
2. Get this repo onto your computer. Download the zip from Canvas and unzip it.
3. Open the folder in your editor (VS Code is a good choice). Windows: set VS Code's terminal to
   **Command Prompt** (Command Palette, `Terminal: Select Default Profile`).
4. Open a terminal inside the folder. Make a **virtual environment**: a private box for this project's libraries.
   Then turn it on and install what the labs need:

   | | Make it (once) | Turn it on (each time) |
   |---|---|---|
   | Windows (Command Prompt) | `py -m venv .venv` | `.venv\Scripts\activate` |
   | Mac | `python3 -m venv .venv` | `source .venv/bin/activate` |
   | Linux | `python3 -m venv .venv` | `source .venv/bin/activate` |

   ```
   pip install -r requirements.txt
   ```
5. Check that it works: `python -m unittest`. You should see `OK` at the end.

### GitHub Codespaces

A codespace is a computer in the cloud that you use in your browser. It comes ready to go.

1. Make a free GitHub account if you don't have one, and sign in.
2. On the course's starter repo page (https://github.com/itsy1377-nlc/itsy1377-lab-starter), click
   **Use this template**, then **Open in a codespace**.
3. Wait a minute or two. Python and `requests` install by themselves.
4. Check that it works. In the terminal at the bottom, type `python -m unittest`. You should see `OK`.
5. Save your codespace to a repo of your own, so your work is kept. In VS Code, click **Source Control**
   in the Activity Bar. Click **Publish Branch**, then pick **Publish to GitHub private repository**.
   If you skip this, GitHub deletes a codespace you leave unused for a few weeks, and your work goes with it.
6. Save your work after each session. In **Source Control**, click **+** next to **Changes**.
   Type a short note. Click the arrow on **Commit**. Pick **Commit & Push**.

#### Save your free hours: stop your codespace

GitHub gives free accounts **120 core-hours a month**. On the smallest machine (2 cores), that is
about **60 hours**. A codespace keeps using hours while it runs, even if you walk away.

- **When you're done, stop it.** In the codespace, click **Codespaces** in the bottom-left corner,
  then **Stop Current Codespace**. Or go to https://github.com/codespaces, click **...** next to your
  codespace, and pick **Stop codespace**.
- **Make it stop by itself sooner.** This can't be set in the repo; it's a setting on your account.
  Go to GitHub **Settings → Codespaces → Default idle timeout** and set it to **10 minutes**.
  (The default is 30. You can pick from 5 to 240.)
- **Use the 2-core machine.** It's the default. Bigger machines use your hours 2 to 4 times faster.
- **Delete codespaces you no longer use.** Stopped codespaces still use storage (15 GB a month is free).
  Your work is safe if you commit and push it first.

## Your AI model: the course gives you none

**The course gives you no AI model and no API key.** From Week 6 on, you pick your own:
a free online service, a model on your own computer (Ollama), or a paid one you already have.

For a list of free ones, open the **Free AI tools** page in Canvas. It's in the Week 1 module.
For the settings each one needs, see [docs/PROVIDERS.md](docs/PROVIDERS.md).

Until Week 6, and **always for grading**, the agent uses the **stand-in brain**. It's a fake brain
that reads canned decisions from a file. It needs no key and no internet. Your instructor grades your
agent with it, so **never** hand in your key.

## Put your key in a safe place

Your key is like a password. **Never** put it in code, in a chat, or in a file you hand in.

**On your own computer: use a `.env` file.**
1. Copy `.env.example` to a new file named `.env` (same folder).
2. Fill in your own values. One per line, like `LLM_MODEL=your-model-name`.
3. `.env` is listed in `.gitignore`, so git won't upload it.

**In Codespaces: use a Codespaces secret.**
1. Go to GitHub **Settings → Codespaces → Secrets → New secret**.
2. Name it, for example `LLM_API_KEY`, and paste the key as the value.
3. Under **Repository access**, pick your lab repo.
4. Stop and restart your codespace. The secret then shows up as a setting the agent can read.

Check your settings with `python run_agent.py --check`. It hides your keys and shows only the last 4 characters.

## Run the agent

```
python run_agent.py                        # stand-in brain: no key, no internet
python run_agent.py --brain real           # your own AI model (Week 6 on)
python run_agent.py --check                # show your settings, keys hidden
python -m unittest                         # run the tests
```

## What's in here

| Path | What it is | <!-- spelled-out on purpose -->
|---|---|
| `ckagent/` | The agent: `loop.py` (look → decide → act → check), `brains.py`, `tools.py`, `safeguards.py`, `env.py` |
| `run_agent.py` | Starts the agent |
| `unlock.py`, `locked/` | A locked copy of the Lab 3 answer, for starting Lab 4. The password is on the Lab 3 answer page in Canvas. |
| `weeks/` | One folder per lab, with setup steps and the files for that week. Full steps are in Canvas. |
| `data/` | Fake data for Copper Kettle Dental: logs, alerts and user lists |
| `docs/PROVIDERS.md` | Settings for Groq, OpenRouter, Gemini and Ollama |
| `tests/` | Tests that run with no key and no internet |
| `out/` | Files the agent writes, like `actions.jsonl` (made when you run it) |
| `.env.example` | A sample settings file with fake values |

The agent's "action" tools (`open_ticket`, `lock_account`, `notify_staff`) never touch a real system.
They only add a line to `out/actions.jsonl`, so you can see what the agent would have done.
