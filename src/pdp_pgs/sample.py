"""Build FAKE AIESEC-style workbooks for tests, demos and sample data.

Uses the real label texts and column letters of the 2nd-semester layout, with invented
names and answers only.
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.utils import column_index_from_string as ci
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import coordinate_from_string

LEFT, RIGHT = "CY", "DD"
DONE = {"Aug": "DQ", "Sep": "ED", "Oct": "EQ", "Nov": "FD", "Dec": "FQ", "Jan": "GD"}
SMART = ["Specific", "Measurable", "Achievable", "Relevant", "Time-bounded"]
# keys accepted by `blank` / `placeholder`
GROUPS = ["areas", "exp", "tl", "lead", "personal", "q3", "q4"]


def shift_addr(addr: str, cshift: int) -> str:
    col, row = coordinate_from_string(addr)
    return f"{get_column_letter(ci(col) + cshift)}{row}"


def build_member(
    ws,
    name: str,
    shift: int = 0,
    fill: bool = True,
    drop_label: str | None = None,
    boxes: dict[str, list[bool]] | None = None,
    cshift: int = 0,
    blank: set[str] | None = None,
    placeholder: set[str] | None = None,
) -> None:
    """Fill one member sheet like the template.

    shift moves the PGS rows down; cshift moves the whole sheet right by that many columns;
    blank/placeholder name PGS groups to leave empty or fill with '-'.
    """
    blank, placeholder = blank or set(), placeholder or set()

    def sput(addr, value):
        ws[shift_addr(addr, cshift)] = value

    if cshift:
        ws["D3"] = "Name:"
        ws["E3"] = name
    else:
        ws["D3"] = name

    def v(group, text):
        if not fill or group in blank:
            return None
        return "-" if group in placeholder else text

    labels = {
        (LEFT, 7 + shift): "What are areas you want to develop in AIESEC?",
        (LEFT, 13 + shift): "What are your expectation about your experience?",
        (RIGHT, 13 + shift): "What are your expectation towards your team leader?",
        (LEFT, 21 + shift): "For your leadership",
        (RIGHT, 21 + shift): "For your personal skill",
        (LEFT, 29 + shift): "Q3 AIESEC Goals",
        (LEFT, 36 + shift): "Q4 AIESEC Goals",
    }
    for (col, row), text in labels.items():
        if text != drop_label:
            sput(f"{col}{row}", text)
    for i in range(1, 5):
        sput(f"CZ{7 + shift + i}", v("areas", f"area{i}"))
    for i in range(1, 6):
        sput(f"CZ{13 + shift + i}", v("exp", f"exp{i}"))
        sput(f"DE{13 + shift + i}", v("tl", f"tl{i}"))
    sput(f"CY{22 + shift}", v("lead", "lead goal"))
    sput(f"DD{22 + shift}", v("personal", "personal goal"))
    for start, q in ((29, "q3"), (36, "q4")):
        for i, item in enumerate(SMART, 1):
            sput(f"{LEFT}{start + shift + i}", item)
            sput(f"DA{start + shift + i}", v(q, f"{q} {item}"))
    boxes = boxes if boxes is not None else {m: [True, True] for m in ("Aug", "Sep", "Oct", "Nov")}
    for month, vals in boxes.items():
        for i, b in enumerate(vals):
            sput(f"{DONE[month]}{7 + i}", b)


def make_workbook(path: str | Path, members: list[tuple[str, dict]]) -> Path:
    """Write a team workbook with the non-member sheets AIESEC's template also has."""
    wb = Workbook()
    wb.active.title = "+ team dashboard"
    for name, opts in members:
        ws = wb.create_sheet(name[:25] or "x")
        build_member(ws, name, **opts)
    wb.create_sheet("+PERSONALITY TESTS will be hidd")
    template = wb.create_sheet("Name 1")
    template["D3"] = "[Name 1]"
    path = Path(path)
    wb.save(path)
    return path
