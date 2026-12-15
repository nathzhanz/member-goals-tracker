# PDP/PGS Checker Automation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A runnable Python CLI that checks members' PDP/PGS completeness from an exported team sheet, drafts the Indonesian reminder broadcast, logs every step as a process-mining event log, and mines that log.

**Architecture:** Small package `pdp_pgs` with one module per responsibility (config, loader, rules, broadcast, eventlog, mining, cli). Pure functions on pandas DataFrames, so every piece is unit-testable offline. The CLI wires them: `check` produces report + broadcast + appends events; `mine` reads the log and writes a process map and timing stats.

**Tech Stack:** Python 3.11+, pandas, openpyxl, PyYAML, pm4py, pytest.

**Spec:** `docs/superpowers/specs/2026-12-15-pdp-pgs-automation-design.md` (see its "Update: input is the AIESEC PDP workbook" section; it supersedes the flat-sheet assumption in Tasks 1 and 2 below)

## Global Constraints

- Python 3.11+; dependencies only in `requirements.txt` (pandas, openpyxl, pyyaml, pm4py, pytest).
- Package name `pdp_pgs`, source in `src/pdp_pgs/`, tests in `tests/`, run as `python -m pdp_pgs`.
- Broadcast and CLI user-facing text in Indonesian; code, comments, docs headings in English.
- The tool never sends anything (no WhatsApp, email, network calls). Text output only.
- No real member data in the repo: `data/real/` and `out/` are git-ignored; committed sample data uses fake names only and is labeled sample.
- Flat-mode column names come from config. AIESEC-mode labels (`What are areas you want to develop in AIESEC?` etc.) are constants in `aiesec.py`, located by label text, never by fixed cell address.
- Case id in the event log is `"{team}|{member}"`.
- Event activity names (exact): `Checked`, `Flagged`, `Reminder drafted`, `Submitted`.
- Statuses (exact): `Complete`, `Incomplete`, `Missing`.

## Review Focus

- Blank or whitespace-only rows at the bottom of a sheet are skipped, not reported as members.
- Cells holding placeholders ("-", "N/A", "belum", any case, extra spaces) count as not filled.
- A configured column that is not in the sheet fails with a message naming that column, not a bare KeyError.
- Two members with the same name in different teams stay separate cases in the event log.
- Running `check` twice in a row, or `mine` on an empty or one-case log, gives a clear result or message and never corrupts the log or crashes with a traceback.

---

### Task 1: Scaffold, config loader, and git

**Files:**
- Create: `requirements.txt`, `.gitignore`, `config.example.yaml`, `src/pdp_pgs/__init__.py`, `src/pdp_pgs/config.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Produces: `class ConfigError(Exception)`; `@dataclass(frozen=True) class Config` with fields `source: str` (`"flat"` or `"aiesec"`, default `"flat"`), `name_column: str`, `team_column: str | None`, `check_columns: list[str]`, `placeholders: list[str]`, `deadline_text: str`, `pdp_due_months: list[str]` (default `["Aug", "Sep", "Oct", "Nov"]`); `load_config(path: str | Path) -> Config`. `deadline_text` is always required; `name_column` and `check_columns` are required only when `source` is `flat`. Default placeholders also include `nn`, `ddd`, `gg` (the AIESEC template's sample answers).

- [ ] **Step 1: Write failing tests** in `tests/test_config.py`: `test_load_config_reads_all_fields` (writes a temp YAML, asserts each field), `test_load_config_defaults_placeholders` (omitted `placeholders` gives `["-", "n/a", "na", "belum", "tbd"]`, `team_column` omitted gives `None`), `test_load_config_missing_required_key_names_the_key` (no `check_columns` raises `ConfigError` whose message contains `check_columns`), `test_load_config_empty_check_columns_rejected`.
- [ ] **Step 2: Run** `pytest tests/test_config.py -v`. Expected: FAIL (module not found).
- [ ] **Step 3: Implement** `config.py` per the Interfaces block using `yaml.safe_load`. Required keys: `name_column`, `check_columns`, `deadline_text`. Create `requirements.txt`, `.gitignore` (`data/real/`, `out/`, `__pycache__/`, `.venv/`), `config.example.yaml` (name_column `Nama`, team_column `Tim`, check_columns `["PDP Q3", "PGS Q3", "PDP Q4", "PGS Q4"]`, deadline_text `"Jumat, 18 Desember 2026"`), and an empty-docstring `__init__.py`. Run `git init` in the project root.
- [ ] **Step 4: Run** `pip install -r requirements.txt --break-system-packages && pytest tests/test_config.py -v`. Expected: PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "scaffold project and config loader"`.

### Task 2: Sheet loader and completeness rules

**Files:**
- Create: `src/pdp_pgs/loader.py`, `src/pdp_pgs/rules.py`
- Test: `tests/test_loader.py`, `tests/test_rules.py`

**Interfaces:**
- Consumes: `Config` from Task 1.
- Produces: `load_sheet(path: str | Path, sheet_name: str | int = 0) -> pd.DataFrame` (all cells as `str`, empty cells as `""`, supports `.csv` and `.xlsx`, raises `SheetError` for other extensions); `class SheetError(Exception)` (in `rules.py`, imported by `loader.py`); `check_members(df: pd.DataFrame, config: Config, default_team: str = "Tim") -> pd.DataFrame` with columns `team`, `member`, `filled` (int), `total` (int), `status`, `missing_fields` (str, `"; "`-joined, empty when Complete).

- [ ] **Step 1: Write failing tests.** `test_loader.py`: `test_load_csv_keeps_everything_as_text`, `test_load_xlsx_reads_named_sheet`, `test_load_rejects_unknown_extension`. `test_rules.py`: `test_all_filled_is_complete`, `test_some_filled_is_incomplete_and_lists_missing_fields`, `test_none_filled_is_missing`, `test_placeholders_count_as_not_filled` (values `" - "`, `"N/A"`, `"Belum"` → not filled), `test_blank_rows_are_skipped` (Review Focus 1), `test_missing_column_names_the_column` (Review Focus 3: `SheetError` message contains the column name), `test_team_falls_back_to_default_when_no_team_column`, `test_not_applicable_cells_are_not_counted`, `test_layout_warnings_column_is_passed_through`.
- [ ] **Step 2: Run** `pytest tests/test_loader.py tests/test_rules.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** both modules. A cell is filled when `value.strip().lower()` is non-empty and not in the lowercased `placeholders`. A row is a member only if `name_column` is non-blank after stripping. A check cell equal to `"(n/a)"` is skipped for that member (not counted in `total`); if every check is skipped the status is `Complete`. A `layout_warnings` column, when present in the input, is passed through to the report. Status: `Complete` if filled == total, `Missing` if filled == 0, else `Incomplete`. Validate that `name_column`, `team_column` (if set) and every `check_columns` entry exist before checking, raising `SheetError(f"Kolom '{col}' tidak ditemukan di sheet")`.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "add sheet loader and completeness rules"`.

### Task 2b: AIESEC workbook parser

**Files:**
- Create: `src/pdp_pgs/aiesec.py`
- Test: `tests/test_aiesec.py` (builds tiny fake workbooks with openpyxl in a pytest fixture, using the real label texts and column letters of semester 2: label columns `CY` and `DD`, SMART answers in `DA`, month Done? columns `DQ`, `ED`, `EQ`, `FD`, `FQ`, `GD`)

**Interfaces:**
- Consumes: `Config`, `SheetError`.
- Produces: `NOT_APPLICABLE = "(n/a)"`; `load_aiesec_workbook(path: str | Path, config: Config) -> tuple[pd.DataFrame, list[str]]` returning a flat frame with columns `team`, `member`, `layout_warnings`, then the PGS columns `PGS Areas`, `PGS Expectation experience`, `PGS Expectation TL`, `PGS Goals leadership`, `PGS Goals personal`, `PGS Q3 Specific` … `PGS Q4 Time-bounded` (10 SMART columns), then `PDP <Month>` for each month in `config.pdp_due_months`; and the list of check columns (PGS columns plus PDP columns) in that order. PDP cell is `"Done"` when the month has at least one checkbox row and all are `True`, `""` when any is `False`, `NOT_APPLICABLE` when the month has no checkbox rows.

Rules: skip sheets whose title starts with `+`; skip sheets whose cell `D3` is blank or looks like `[Name n]`; member name is `D3` stripped; team is the `[XXX]` prefix of the file name (file stem if none); locate every field by label text in the label columns (search rows 1 to 70) and read answers relative to the label: areas rows +1..+4 in col+1; expectations rows +1..+5 in col+1; goals at row +1 same col; SMART label row +1..+5 answer in col+2; checkbox rows start at row 7 in each month's Done? column and continue while the cell is a bool. A missing or duplicated label adds a note to `layout_warnings` and leaves that field `""`. Text from several cells is joined with `" | "`.

- [ ] **Step 1: Write failing tests:** `test_reads_member_names_and_team_from_file_name`, `test_skips_dashboard_personality_and_unfilled_template_sheets`, `test_pgs_fields_read_by_label_even_if_rows_shift` (builds one member with every row shifted down by 2), `test_smart_answers_read_per_quarter`, `test_pdp_month_done_only_when_all_checkboxes_true`, `test_pdp_month_without_checkbox_rows_is_not_applicable`, `test_only_due_months_become_columns`, `test_missing_label_adds_layout_warning_and_empty_field`, `test_file_without_team_prefix_uses_file_stem`.
- [ ] **Step 2: Run** `pytest tests/test_aiesec.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** per the rules above with `openpyxl.load_workbook(path, data_only=False)`; raise `SheetError` for unreadable files.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "add AIESEC workbook parser"`.

### Task 3: Broadcast text

**Files:**
- Create: `src/pdp_pgs/broadcast.py`
- Test: `tests/test_broadcast.py`

**Interfaces:**
- Consumes: the report DataFrame from `check_members`.
- Produces: `build_broadcast(report: pd.DataFrame, team: str, deadline_text: str) -> str`.

- [ ] **Step 1: Write failing tests:** `test_lists_only_members_who_are_not_complete`, `test_each_listed_member_shows_missing_fields`, `test_message_contains_team_and_deadline`, `test_all_complete_returns_thank_you_without_names`, `test_only_includes_requested_team`.
- [ ] **Step 2: Run** `pytest tests/test_broadcast.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `build_broadcast`. Indonesian, friendly-but-urgent tone matching an HR broadcast: greeting, one line per incomplete member (`- Nama: PDP Q3; PGS Q3`), deadline line, closing. When nobody is incomplete, a short thank-you.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "add broadcast text builder"`.

### Task 4: Event log

**Files:**
- Create: `src/pdp_pgs/eventlog.py`
- Test: `tests/test_eventlog.py`

**Interfaces:**
- Consumes: the report DataFrame.
- Produces: `EVENT_COLUMNS = ["case_id", "activity", "timestamp", "team", "member"]`; `append_events(report: pd.DataFrame, log_path: str | Path, run_time: datetime) -> int` (returns events appended; creates the file with header if absent; UTF-8; never rewrites existing rows).

Rules for what gets appended, per member: always `Checked`. If status is not `Complete` and the case is not already open: `Flagged`. If status is not `Complete`: `Reminder drafted`. If status is `Complete` and the case is open: `Submitted`. A case is open when its latest activity in the log is `Flagged` or `Reminder drafted`. Events from one run share the same `run_time` but keep this order.

- [ ] **Step 1: Write failing tests:** `test_first_run_complete_member_only_checked`, `test_first_run_incomplete_member_gets_checked_flagged_reminder`, `test_second_run_still_incomplete_adds_checked_and_reminder_not_flagged_again`, `test_member_who_completes_gets_submitted_once` (third run adds nothing beyond `Checked`), `test_same_name_in_two_teams_are_separate_cases` (Review Focus 4), `test_header_written_once_and_utf8_names_survive` (Review Focus 5), `test_returns_count_of_appended_events`.
- [ ] **Step 2: Run** `pytest tests/test_eventlog.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `append_events` with pandas: read existing log (if any) to find open cases via each case's last row, build the new rows, append with `mode="a"` and `header` only when creating. Timestamps in ISO format `YYYY-MM-DD HH:MM:SS`.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "add process-mining event log"`.

### Task 5: Process mining

**Files:**
- Create: `src/pdp_pgs/mining.py`
- Test: `tests/test_mining.py`

**Interfaces:**
- Consumes: the CSV written by `append_events`.
- Produces: `class MiningError(Exception)`; `mine_log(log_path: str | Path, out_dir: str | Path) -> dict` returning `{"cases": int, "variants": list[tuple[tuple[str, ...], int]], "avg_hours_flagged_to_submitted": float | None, "files": list[str]}`. Writes `edges.csv` (`source,target,count`) and `process_map.md` (a Mermaid `flowchart LR` of the directly-follows graph with counts on edges) into `out_dir`.

- [ ] **Step 1: Write failing tests** using a small hand-written log fixture: `test_counts_cases_and_variants`, `test_edges_csv_has_directly_follows_counts` (e.g. `Flagged → Reminder drafted` count), `test_average_hours_flagged_to_submitted` (fixture with a known 48 h gap asserts `48.0`), `test_none_average_when_nobody_submitted`, `test_mermaid_file_contains_each_activity`, `test_missing_file_raises_mining_error`, `test_empty_or_single_case_log_raises_mining_error_with_clear_message` (Review Focus 5).
- [ ] **Step 2: Run** `pytest tests/test_mining.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** with `pm4py.format_dataframe` and `pm4py.discover_dfg` for the graph, `pm4py.get_variants` for variants; compute the timing metric with pandas. No Graphviz dependency: only Mermaid and CSV output.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "add process mining over event log"`.

### Task 6: CLI, sample data, and end-to-end test

**Files:**
- Create: `src/pdp_pgs/cli.py`, `src/pdp_pgs/__main__.py`, `data/sample/sample_team.csv`, `data/sample/sample_config.yaml`, `scripts/make_sample_history.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: everything from Tasks 1–5.
- Produces: `main(argv: list[str] | None = None) -> int`. Commands:
  - `check --input FILE --config FILE [--sheet NAME] [--team NAME] [--out-dir DIR=out] [--log PATH=out/event_log.csv] [--no-log]` writes `report.csv` and `broadcast_<team>.txt` (one per team in the sheet) to `out-dir`, appends events unless `--no-log`, prints an Indonesian summary (counts per status).
  - `mine --log PATH --out-dir DIR`: runs `mine_log` and prints the metrics.
  - Returns `0` on success and `2` on `ConfigError`, `SheetError` or `MiningError`, printing the message to stderr with no traceback.

- [ ] **Step 1: Write failing tests** in `tests/test_cli.py` using `tmp_path` and the sample files: `test_check_writes_report_and_broadcast_and_log`, `test_check_twice_does_not_duplicate_flagged` (Review Focus 5), `test_no_log_flag_skips_event_log`, `test_check_with_bad_column_returns_2_and_names_column`, `test_mine_on_log_from_two_runs_writes_map`, `test_mine_empty_log_returns_2`.
- [ ] **Step 2: Run** `pytest tests/test_cli.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `cli.py` with `argparse` subcommands. `--input` accepts one or more files or a directory (all `.xlsx` whose name does not contain `Template` or `COPY`); with `source: aiesec` each file goes through `load_aiesec_workbook` and the frames are concatenated, otherwise through `load_sheet`; in AIESEC mode the check columns come from the parser, not the config. Layout warnings are printed in the summary and kept in `report.csv`. Then, plus `__main__.py` calling `sys.exit(main())`. Create `sample_team.csv` with about 12 **fake** members across two teams (`EWA`, `MKT`) and a mix of Complete, Incomplete, Missing and placeholder cells, and `sample_config.yaml` matching it. `make_sample_history.py` copies the sample sheet, fills in a few more cells per simulated day over 4 days, runs `main(["check", ...])` each day with a patched `run_time`, and writes a clearly labeled sample log to `data/sample/sample_event_log.csv`.
- [ ] **Step 4: Run** `pytest -v`. Expected: all tests PASS. Then run `python -m pdp_pgs check --input data/sample/sample_team.csv --config data/sample/sample_config.yaml` and confirm `out/report.csv` and `out/broadcast_*.txt` exist.
- [ ] **Step 5: Commit** `git add -A && git commit -m "add CLI, sample data and end-to-end tests"`.

### Task 7: Documentation for the portfolio

**Files:**
- Create: `README.md`, `docs/process-flow.md`, `docs/technical-design.md`, `docs/uat-checklist.md`

- [ ] **Step 1: Write `README.md`**: what it is and why (Nathan's real HR process), quick start (install, run on sample, run on his own export with `data/real/`), command reference, how each step maps to an RPA flow (read sheet → check rules → draft message → log events), and an honest "What this is not" (no UiPath, no auto-sending, sample data is fake).
- [ ] **Step 2: Write `docs/process-flow.md`**: as-is manual process vs. automated process as two Mermaid flowcharts, and the event-log activity definitions.
- [ ] **Step 3: Write `docs/technical-design.md`**: module responsibilities, data contracts (report columns, event log columns), error handling, how to extend (Sheets API as v2).
- [ ] **Step 4: Write `docs/uat-checklist.md`**: at least 8 scenarios as a table (ID, steps, expected result, pass/fail column), including: all complete, one missing, placeholder cell, wrong column name, blank trailing rows, run twice, member completes between runs, mining with too few runs.
- [ ] **Step 5: Run** `pytest -v` once more. Expected: all PASS. Commit `git add -A && git commit -m "add README, process flow, technical design and UAT checklist"`.
