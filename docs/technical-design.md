# Technical design

## Modules (`src/pdp_pgs/`)

| Module | Responsibility |
|---|---|
| `config.py` | Load and validate the YAML config (`Config`, `ConfigError`) |
| `aiesec.py` | Parse AIESEC PDP workbooks into a flat member table (`load_aiesec_workbook`) |
| `loader.py` | Load a flat `.csv`/`.xlsx` table as text (`load_sheet`) |
| `rules.py` | Completeness rules and the report table (`check_members`, `SheetError`) |
| `broadcast.py` | Draft the Indonesian reminder text (`build_broadcast`) |
| `eventlog.py` | Append-only event log (`append_events`) |
| `mining.py` | pm4py process mining and Mermaid output (`mine_log`, `MiningError`) |
| `cli.py` | `check` and `mine` commands; maps errors to exit code 2 |
| `sample.py` | Builds fake AIESEC-style workbooks for tests and demos |

All logic is pure functions over pandas DataFrames, so every piece is unit-tested offline.

## Reading the AIESEC workbook

- Sheets starting with `+` (dashboard, personality tests) and sheets whose name cell is empty or
  a template placeholder like `[Name 1]` are skipped.
- Fields are found **by label text** in the label columns (searching rows 1–70), then read
  relative to the label. Fixed cell addresses break because layouts differ by a row or two
  between members.
- Some sheets are inserted one column to the right; the shift is detected from the
  "Q3 AIESEC Goals" label and applied to every column, including the PDP "Done?" columns.
- When the name cell holds the label `Name:`, the name is read from the next cell.
- PGS fields: areas to develop, expectation about experience, expectation towards team leader,
  goals for leadership, goals for personal skill, and Specific/Measurable/Achievable/Relevant/
  Time-bounded for Q3 and Q4. A multi-cell field counts as filled when at least one cell holds
  text that is not a placeholder.
- PDP: for each due month, the checkbox rows start at row 7 of that month's "Done?" column and
  continue while the cell is a boolean. The month is `Done` only if all are `True`.
- A missing or duplicated label, or a month without checkbox rows, becomes `(n/a)`: skipped in
  the check and reported in `layout_warnings`.

## Data contracts

Report (`report.csv`): `team, member, filled, total, status, missing_fields, layout_warnings`.

Event log (`event_log.csv`): `case_id, activity, timestamp, team, member`, UTF-8, header written
once, existing rows never rewritten. A case is "open" when its latest activity is `Flagged` or
`Reminder drafted`.

Mining output: `edges.csv` (`source, target, count`, the directly-follows graph) and
`process_map.md` (Mermaid `flowchart LR`). No Graphviz dependency.

## Error handling

`ConfigError`, `SheetError` and `MiningError` are caught in `cli.main`: the message goes to
stderr, no traceback, exit code 2. Messages are in Indonesian and name the offending file,
column or label.

## Privacy

Real workbooks hold member data. `data/real/` and `out/` are git-ignored; committed samples use
invented names. The tool makes no network calls.

## Extending

- **Google Sheets API instead of exported files:** replace the loader; `check_members` only needs
  a DataFrame.
- **Semester 1 layout:** the label columns and month columns are constants at the top of
  `aiesec.py`.
- **Sending the broadcast:** deliberately out of scope; add it as a separate, confirmed step.
