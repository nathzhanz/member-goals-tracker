# UAT checklist

Run from the project root after `pip install -r requirements.txt && pip install -e .`.
Use the fake sample (`python scripts/make_sample_data.py`) or a **copy** of a real workbook in
`data/real/`. Mark the last column Pass or Fail.

Shorthand: `CHECK` = `python -m pdp_pgs check --input <file> --config config.example.yaml --out-dir out/uat`

| ID | Scenario | Steps | Expected result | Pass/Fail |
|---|---|---|---|---|
| UAT-01 | Everyone complete | Run CHECK on a workbook where every member is filled | Every member `Complete`; broadcast says thanks and lists no names | |
| UAT-02 | One member missing everything | Clear all PGS cells and untick all PDP boxes on one member sheet, run CHECK | That member is `Missing`; appears in the broadcast with every missing field | |
| UAT-03 | One member partly done | Clear only the Q4 SMART answers of one member | `Incomplete`; broadcast lists `PGS Q4 (SMART)` once, not five lines | |
| UAT-04 | Placeholder answer | Replace all "areas to develop" answers of one member with `-` | That member is flagged for `PGS Areas` | |
| UAT-05 | PDP box not ticked | Untick one "Done?" box in a due month (e.g. Oct) | Flagged for `PDP Oct`; other months unaffected | |
| UAT-06 | Month not due | Untick a box in Dec (not in `pdp_due_months`) | Member stays `Complete` | |
| UAT-07 | Sheet with unusual layout | Rename the "For your leadership" label on one sheet | Member is checked on everything else and listed under `Cek manual` in the console and `layout_warnings` | |
| UAT-08 | Wrong config / column | In flat mode, put a column name that is not in the sheet | Exit code 2, message names the column, no traceback | |
| UAT-09 | Run twice | Run CHECK twice with the incomplete member from UAT-02, then open `out/event_log.csv` | One `Flagged` for that member, two `Checked`, two `Reminder drafted` | |
| UAT-10 | Member completes between runs | After UAT-09, fill in that member's cells, run CHECK again | New `Submitted` event for that member, none repeated on a further run | |
| UAT-11 | Mining with too little data | Run `mine` on a log with one case or an empty file | Exit code 2 and a clear message ("minimal 2 case"), no crash | |
| UAT-12 | Mining after several runs | Run `mine` on a log with at least two cases and a `Submitted` | Variants listed, average hours shown, `process_map.md` renders as a diagram | |
| UAT-13 | Template and dashboard sheets | Run CHECK on a team workbook | No `team dashboard`, `PERSONALITY TESTS` or `[Name n]` sheet appears as a member | |

Automated tests cover the same rules: `pytest -q`.
