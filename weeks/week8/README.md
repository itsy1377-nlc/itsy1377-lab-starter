# Week 8: Ship your capstone

> Copper Kettle Dental is made up. Every name, IP address, log and alert in this course is fake.

Full steps are on the Week 8 Canvas page, "Capstone final package: Ship it". This file lists only the
setup and the files.

## Before you pack it
1. Turn on your virtual environment, as in Lab 3. Run every command from the `helper-agent` folder.
2. Run your tests: `python -m unittest`
   They must pass with no key and no internet, because graders run them with no `.env` file.
3. Run your agent with the stand-in brain and your own decisions file. Graders run it this way, with no key.
   `python run_agent.py --brain standin --decisions decisions/my_mission.json`
   (Use your own file name. Your README says which one.)
4. Replace the starter's `README.md` with your own. Start from `weeks/week8/README-TEMPLATE.md`.

## Pack it
Make the zip with the same script as the Week 7 build check: `python weeks/week7/pack_capstone.py`

On Windows, the command is the same in Command Prompt. In Codespaces, run it in the terminal. Then right-click
`capstone.zip` in the Explorer and pick **Download**.

It makes `capstone.zip` in your project folder. It leaves out `.env` and its copies, your virtual environment,
`.git`, `out/`, `STOP`, cache files, other zip files and videos. It packs nothing if a file holds a key, if the
project has a link, or if the files add up to more than 25 MB. It never prints the key. It can't catch every
key, so look over your files too.

## Files
| File | Who makes it |
|---|---|
| `weeks/week7/pack_capstone.py` | Given (from Week 7): checks for keys, then makes `capstone.zip` |
| `weeks/week8/README-TEMPLATE.md` | Given: the parts your own README needs. Copy it over the starter's `README.md` |
| `README.md` | You: your capstone's README, made from the template |
| `capstone.zip` | `pack_capstone.py` makes it. Upload it, then delete it if you like |

## Hand it in
In Canvas, upload 3 files to the capstone's final package:

1. Your package document, as a .docx file.
2. `capstone.zip`.
3. Your demo video, as an .mp4 or .mov file.

Never upload `.env`.
