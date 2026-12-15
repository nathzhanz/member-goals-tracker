"""Parser for AIESEC's Personal Development Plan workbook (2nd semester layout).

One workbook per team, one sheet per member. PGS answers are free text located by
their label (row positions drift between members); PDP is a monthly checklist of
"Done?" checkboxes.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string as col_index
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .config import Config
from .rules import NOT_APPLICABLE, SheetError

LEFT, RIGHT = "CY", "DD"  # label columns of the 2nd-semester PGS block
MONTH_DONE_COLUMN = {"Aug": "DQ", "Sep": "ED", "Oct": "EQ", "Nov": "FD", "Dec": "FQ", "Jan": "GD"}
SMART = ["Specific", "Measurable", "Achievable", "Relevant", "Time-bounded"]
SEARCH_ROWS = range(1, 71)
FIRST_CHECKBOX_ROW = 7

# (column name, label text, label column, rows below the label, answer column offset)
TEXT_FIELDS = [
    ("PGS Areas", "What are areas you want to develop in AIESEC?", LEFT, 4, 1),
    ("PGS Expectation experience", "What are your expectation about your experience?", LEFT, 5, 1),
    ("PGS Expectation TL", "What are your expectation towards your team leader?", RIGHT, 5, 1),
]
GOAL_FIELDS = [
    ("PGS Goals leadership", "For your leadership", LEFT),
    ("PGS Goals personal", "For your personal skill", RIGHT),
]
QUARTERS = ["Q3", "Q4"]


def _shifted(column: str, shift: int) -> str:
    return get_column_letter(col_index(column) + shift)


def _detect_shift(ws: Worksheet) -> int:
    """Some sheets are inserted one column to the right; find the shift from the Q3 label."""
    for shift in (0, 1, -1, 2, -2):
        if _find_label(ws, _shifted(LEFT, shift), "Q3 AIESEC Goals"):
            return shift
    return 0


def _member_name(ws: Worksheet) -> str:
    name = _text(ws, 3, col_index("D"))
    if name.endswith(":"):  # label "Name:" sits in D3, the name is in the next cell
        name = _text(ws, 3, col_index("E"))
    return name


def _find_label(ws: Worksheet, column: str, text: str) -> list[int]:
    return [r for r in SEARCH_ROWS if str(ws[f"{column}{r}"].value or "").strip() == text]


def _text(ws: Worksheet, row: int, col: int) -> str:
    v = ws.cell(row, col).value
    return "" if v is None else str(v).strip()


def _locate(ws: Worksheet, column: str, text: str, warnings: list[str]) -> int | None:
    rows = _find_label(ws, column, text)
    if len(rows) != 1:
        warnings.append(f"label '{text}' " + ("tidak ditemukan" if not rows else "muncul lebih dari sekali"))
        return None
    return rows[0]


def _read_member(ws: Worksheet, due_months: list[str]) -> tuple[dict[str, str], list[str]]:
    warnings: list[str] = []
    out: dict[str, str] = {}
    shift = _detect_shift(ws)
    left, right = _shifted(LEFT, shift), _shifted(RIGHT, shift)

    for name, text, column, below, offset in TEXT_FIELDS:
        column = left if column == LEFT else right
        row = _locate(ws, column, text, warnings)
        if row is None:
            out[name] = NOT_APPLICABLE  # unreadable layout: skip the check, keep the warning
            continue
        c = col_index(column) + offset
        cells = [_text(ws, row + i, c) for i in range(1, below + 1)]
        out[name] = " | ".join(x for x in cells if x)

    for name, text, column in GOAL_FIELDS:
        column = left if column == LEFT else right
        row = _locate(ws, column, text, warnings)
        out[name] = _text(ws, row + 1, col_index(column)) if row is not None else NOT_APPLICABLE

    for quarter in QUARTERS:
        row = _locate(ws, left, f"{quarter} AIESEC Goals", warnings)
        for i, item in enumerate(SMART, start=1):
            out[f"PGS {quarter} {item}"] = (
                _text(ws, row + i, col_index(left) + 2) if row is not None else NOT_APPLICABLE
            )

    for month in due_months:
        done_col = col_index(MONTH_DONE_COLUMN[month]) + shift
        boxes = []
        r = FIRST_CHECKBOX_ROW
        while isinstance(ws.cell(r, done_col).value, bool):
            boxes.append(ws.cell(r, done_col).value)
            r += 1
        out[f"PDP {month}"] = NOT_APPLICABLE if not boxes else ("Done" if all(boxes) else "")
    return out, warnings


def load_aiesec_workbook(path: str | Path, config: Config) -> tuple[pd.DataFrame, list[str]]:
    path = Path(path)
    unknown = [m for m in config.pdp_due_months if m not in MONTH_DONE_COLUMN]
    if unknown:
        raise SheetError(f"Bulan PDP tidak dikenal: {', '.join(unknown)}")
    try:
        wb = load_workbook(path, data_only=False)
    except FileNotFoundError:
        raise SheetError(f"File tidak ditemukan: {path}") from None
    except Exception as exc:  # corrupt or not an xlsx
        raise SheetError(f"Gagal membaca {path.name}: {exc}") from None

    match = re.match(r"^\[([^\]]+)\]", path.name)
    team = match.group(1).strip() if match else path.stem

    columns = [n for n, *_ in TEXT_FIELDS] + [n for n, *_ in GOAL_FIELDS]
    columns += [f"PGS {q} {item}" for q in QUARTERS for item in SMART]
    columns += [f"PDP {m}" for m in config.pdp_due_months]

    rows = []
    for ws in wb.worksheets:
        if ws.title.startswith("+"):
            continue
        name = _member_name(ws)
        if not name or re.fullmatch(r"\[.*\]", name):
            continue
        fields, warnings = _read_member(ws, config.pdp_due_months)
        rows.append({"team": team, "member": name, "layout_warnings": "; ".join(warnings), **fields})
    df = pd.DataFrame(rows, columns=["team", "member", "layout_warnings"] + columns)
    return df, columns
