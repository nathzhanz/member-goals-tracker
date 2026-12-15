# PDP/PGS Checker Automation: Design (short)

Date: 2026-12-15. Status: approved by Nathan in chat (process = cek PDP/PGS member GDGoC; output = repo GitHub + README only; input = AIESEC's PDP workbook, Native execution).

## Intent and why
Nathan (Director of HR, GDGoC) applies to Danone Indonesia's IT Data Automation & Process Mining Intern role (start 22 Dec 2026). The posting asks for automation, testing/UAT, documentation, and process mining. His portfolio lacks proof of that. He wants a REAL, runnable tool he can test himself, not a case study.

He already does this process by hand every semester: check each member's PDP and PGS in the team Google Sheets (EWA and MKT), find who has not filled, and send an urgent broadcast.

## What gets built
A Python command-line tool, `pdp-pgs-checker`:
1. **Read** a team sheet exported as .xlsx or .csv (no credentials needed to test).
2. **Check** each member against configurable rules (PDP filled, PGS filled, quarter Q3/Q4). Column names are set in a config file, because his real sheets are not in this repo.
3. **Report**: status table (CSV/xlsx) with Complete / Incomplete / Missing per member.
4. **Broadcast**: generates the Indonesian reminder text per team (text only, never sends anything).
5. **Event log**: every run appends events (case = member, activity, timestamp) to `event_log.csv`.
6. **Process mining**: a second command runs pm4py on the event log and outputs a process map and time-between-steps stats.

## Goals
- Works end to end on the included fake sample data, and on his real exports with only a config change.
- Unit tests (pytest) for the rules; a UAT checklist he can walk through.
- Docs in the format the posting names: process flow, technical design, UAT scenarios, README.

## Non-goals
- No sending of WhatsApp/email. No Google API login in v1.
- No claim of UiPath or Power Platform. The README says what it is: Python automation, with a note on how each step maps to an RPA flow.

## Anti-goals
- Real member names or data must never be committed. `data/` is git-ignored; the sample uses fake names.
- No process-mining claims from synthetic data. The demo log is labeled sample; real logs come only from his runs.

## Constraints
- Runs on Python 3.11+, installs from `requirements.txt`. Indonesian output text.
- Sheet layout unknown to me, so column mapping is config, not hard-coded.

## Approaches considered
- A. Python CLI on exported files (chosen). Fastest, testable offline, no credentials, easy to show in a repo.
- B. Google Sheets API + Apps Script. More "real" but needs his credentials and consent screens; slower, harder to test. Possible v2.
- C. Streamlit web app. Nice demo, but more surface area than the posting asks for. Possible v2.

## Left to the builder
Exact CLI flags, module layout, sample-data shape, and how the process map is drawn (calls made in the plan and marked there).

## Update: input is the AIESEC PDP workbook (Nathan supplied the files, same day)
Nathan's real files are AIESEC's template: one .xlsx per team (`[EWA] Personal Development Plan_.xlsx`), one sheet per member (name in cell D3), plus `+ team dashboard` and `+PERSONALITY TESTS` sheets that are not members. So the tool reads that workbook directly (config `source: aiesec`); a flat .csv/.xlsx mode stays for tests and other sheets.

- **PGS (2nd semester)** is free text found by its label, not by fixed cell, because layouts drift by a row or two between members: areas to develop, expectation about experience, expectation towards team leader, goals for leadership, goals for personal skill, and the SMART breakdown (Specific, Measurable, Achievable, Relevant, Time-bounded) for Q3 and for Q4.
- **PDP** is a monthly checklist of "Done?" checkboxes (Aug, Sep, Oct, Nov, Dec, Jan). A month counts as done when it has tasks and all are ticked. Only months listed in `pdp_due_months` are checked (default Aug to Nov as of 15 Dec 2026).
- Template sample answers (`NN`, `DDD`, `GG`) count as not filled.
- A member whose labels cannot be found gets a layout warning in the report instead of a crash (a few of Nathan's real sheets differ slightly).
- A month with no checklist rows is skipped for that member (not counted as missing).
- Team name comes from the `[EWA]`-style prefix in the file name.
- The real workbooks hold member data: they are never committed; `data/real/` is git-ignored and the repo's tests build tiny fake AIESEC-style workbooks with openpyxl.
