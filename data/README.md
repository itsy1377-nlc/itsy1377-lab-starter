# Data: Copper Kettle Dental fake data pack

> Copper Kettle Dental is a made-up company. All data here is fake.

This folder is an exact copy of the course data pack (seed 1377). Don't edit these files:
everyone in the course uses the same data, and the labs and answer checks count on it.
`MANIFEST.json` lists every file with its size and SHA-256 fingerprint.

| Path | Used in |
|---|---|
| `FACT-SHEET.md` | All weeks: the office, its staff and systems |
| `logs/auth-small.log` | Lab 1 |
| `logs/auth.log` | Labs 2–3, capstone |
| `logs/auth-v2.log` | Lab 4 (the log format changed) |
| `logs/auth-injection.log` | Lab 7 (prompt-injection practice) |
| `alerts/alerts.json` | Labs 5–7, capstone (`read_alerts` reads this) |
| `directory/users.csv`, `directory/staff-roster.csv` | Access-review mission |
| `assets/assets.json` | Patch mission, and `get_asset` in the practice API |
| `scans/vuln-scan.json` | Patch mission |
| `email/reported/*.eml` | Phishing mission (never open the links) |
| `intel/ip-intel.json` | What `lookup_ip` in the practice API answers from |

**Heads-up:** the logs use short host names (`web01`), but alerts, assets and the API use full ones
(`web01.ckd.test`). Your code has to match one to the other.

If a file is missing or looks changed, ask in the course Q&A forum. Don't make your own.

<!-- Course builders: this folder is filled by `python labs/sync-data.py` from data-pack/out/.
     Run `python labs/sync-data.py --check` to prove the copy hasn't drifted. -->
