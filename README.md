# Member Goals Tracker (PDP/PGS Checker)

A small automation I built for a process I run by hand as Director of HR at GDGoC: every
semester, check each member's **PDP** (Personal Development Plan) and **PGS** (Personal Goals
Setting), find who has not filled them in, and send an urgent reminder.

The tool does the whole loop except sending the message:

1. **Read** the team workbooks (AIESEC's PDP template: one `.xlsx` per team, one sheet per member).
2. **Check** every member against the rules (PGS answers filled in, PDP "Done?" boxes ticked).
3. **Report** a status per member: `Complete`, `Incomplete` or `Missing`, with the exact missing fields.
4. **Draft** the reminder broadcast per team, in Indonesian (text only, nothing is sent).
5. **Log** each step as an event (`Checked`, `Flagged`, `Reminder drafted`, `Submitted`).
6. **Mine** that event log with [pm4py](https://pm4py.fit.fraunhofer.de/): process map, variants,
   and the average time from "flagged" to "submitted".

## Quick start

```bash
pip install -r requirements.txt
pip install -e .                      # makes `python -m pdp_pgs` work from anywhere

# 1. Try it on the fake sample data (no real member data in this repo)
python scripts/make_sample_data.py
python -m pdp_pgs check --input "data/sample/[DEMO] Personal Development Plan_.xlsx" \
    --config config.example.yaml --out-dir out/demo
python -m pdp_pgs mine --log data/sample/sample_event_log.csv --out-dir out/demo_mining

# 2. Run on your own files: put the workbooks in data/real/ (git-ignored)
python -m pdp_pgs check --input data/real --config config.example.yaml
python -m pdp_pgs mine            # after at least two runs
```

`check` writes to `out/`: `report.csv`, one `broadcast_<TEAM>.txt` per team, and appends to
`out/event_log.csv`. `mine` writes `out/edges.csv` and `out/process_map.md` (a Mermaid diagram
that renders on GitHub).

| Command | What it does |
|---|---|
| `check --input FILE_OR_DIR... --config FILE` | Check, report, draft broadcast, append events |
| `check ... --no-log` | Same, but do not touch the event log |
| `check ... --run-time "2026-12-15 09:00"` | Pretend the check ran at that time (simulation, tests) |
| `mine --log FILE --out-dir DIR` | Process mining on the event log |

Config (`config.example.yaml`): `source` (`aiesec` or `flat`), `deadline_text` (printed in the
broadcast), `pdp_due_months` (which months must be ticked, default Aug–Nov), `placeholders`
(answers that count as "not filled"). There is also a flat mode for plain `.csv`/`.xlsx` tables,
see `data/sample/sample_config_flat.yaml`.

## How it maps to an RPA flow

| Step in this tool | Equivalent RPA activity (UiPath / Power Automate style) |
|---|---|
| Read workbook, loop over member sheets | Read Range / For Each Worksheet |
| Rule check per member | Business rule / decision node |
| Draft broadcast text | Compose text / template |
| Append event row | Write to log (audit trail) |
| Process mining over the log | Process analytics on the audit trail |

## What this is not

- It is **Python automation, not UiPath or Power Platform.** The table above is a mapping, not a claim.
- It **never sends** WhatsApp/email; it drafts the text and a human sends it.
- The sample data and the sample event log are **fake and simulated**. A real process map only
  comes from real runs of `check` over time.
- Real member data stays out of git: `data/real/` and `out/` are in `.gitignore`.
- `pm4py` is AGPL-3.0; keep that in mind before reusing this repo commercially.

## Docs

- [Process flow](docs/process-flow.md): manual vs automated, event definitions
- [Technical design](docs/technical-design.md): modules, data contracts, errors, how to extend
- [UAT checklist](docs/uat-checklist.md): 13 scenarios to test the tool yourself
- `docs/superpowers/`: the design and implementation plan this was built from

## Tests

```bash
pytest -q
```
