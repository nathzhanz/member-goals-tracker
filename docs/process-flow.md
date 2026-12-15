# Process flow

## As-is (manual)

```mermaid
flowchart TD
    A[Open each team workbook] --> B[Open each member sheet]
    B --> C{PGS filled and<br/>PDP boxes ticked?}
    C -- yes --> D[Next member]
    C -- no --> E[Note who and what is missing]
    D --> B
    E --> F[Write the broadcast by hand]
    F --> G[Send to members]
    G --> H[Come back later and check again]
```

Pain points: 8 workbooks, about 70 member sheets, layouts that drift between sheets; easy to
miss someone, and no record of how long people take to respond.

## To-be (automated)

```mermaid
flowchart TD
    A[check: read workbooks] --> B[Parse each member sheet by label]
    B --> C[Apply rules per member]
    C --> D[report.csv]
    C --> E[Draft broadcast per team]
    C --> F[Append events to event_log.csv]
    E --> G[Human reviews and sends]
    F --> H[mine: process map, variants, timing]
```

The human steps that stay human: reviewing the draft, sending it, and checking the sheets the
tool flags with "Cek manual".

## Status definitions

| Status | Meaning |
|---|---|
| Complete | Every applicable check is filled (PGS) or done (PDP) |
| Incomplete | Some checks filled, some not |
| Missing | Nothing filled |

A check the tool cannot read (label not found, or a month with no checklist rows) is skipped for
that member and listed under "Cek manual" instead of counting as missing.

## Event log

One row per event: `case_id` (`TEAM|Member name`), `activity`, `timestamp`, `team`, `member`.

| Activity | Written when |
|---|---|
| Checked | Every run, for every member |
| Flagged | First run in which the member is not Complete |
| Reminder drafted | Every run in which the member is not Complete |
| Submitted | The member is Complete after having been flagged |

Events of one member in one run are spaced one second apart so their order is unambiguous.
