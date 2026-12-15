import pytest
from openpyxl import Workbook
from openpyxl.utils import column_index_from_string as ci, get_column_letter

from pdp_pgs.aiesec import load_aiesec_workbook
from pdp_pgs.config import Config
from pdp_pgs.rules import NOT_APPLICABLE

CFG = Config(deadline_text="d", source="aiesec")
LEFT, RIGHT = "CY", "DD"
DONE = {"Aug": "DQ", "Sep": "ED", "Oct": "EQ", "Nov": "FD"}


CSHIFT = 0  # column shift applied by build_member (set per test via the cshift option)


def put(ws, addr, value):
    ws[addr] = value


def shift_addr(addr, cshift):
    from openpyxl.utils.cell import coordinate_from_string
    col, row = coordinate_from_string(addr)
    return f"{get_column_letter(ci(col) + cshift)}{row}"


def build_member(ws, name, shift=0, fill=True, drop_label=None, boxes=None, cshift=0):
    """Fill one member sheet like the AIESEC template (2nd semester).

    shift moves the PGS rows down; cshift moves the whole sheet right by that many columns.
    """
    def sput(addr, value):
        ws[shift_addr(addr, cshift)] = value

    if cshift:
        ws["D3"] = "Name:"
        ws["E3"] = name
    else:
        ws["D3"] = name
    v = (lambda s: s) if fill else (lambda s: None)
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
        sput(f"CZ{7 + shift + i}", v(f"area{i}"))
    for i in range(1, 6):
        sput(f"CZ{13 + shift + i}", v(f"exp{i}"))
        sput(f"DE{13 + shift + i}", v(f"tl{i}"))
    sput(f"CY{22 + shift}", v("lead goal"))
    sput(f"DD{22 + shift}", v("personal goal"))
    for start, q in ((29, "q3"), (36, "q4")):
        for i, item in enumerate(["Specific", "Measurable", "Achievable", "Relevant", "Time-bounded"], 1):
            sput(f"{LEFT}{start + shift + i}", item)
            sput(f"DA{start + shift + i}", v(f"{q} {item}"))
    boxes = boxes if boxes is not None else {m: [True, True] for m in DONE}
    for month, vals in boxes.items():
        for i, b in enumerate(vals):
            sput(f"{DONE[month]}{7 + i}", b)


def make_book(tmp_path, members, filename="[EWA] Personal Development Plan_.xlsx", **kw):
    wb = Workbook()
    wb.active.title = "+ team dashboard"
    for name, opts in members:
        ws = wb.create_sheet(name[:25] or "x")
        build_member(ws, name, **{**kw, **opts})
    wb.create_sheet("+PERSONALITY TESTS will be hidd")
    tmpl = wb.create_sheet("Name 1")
    tmpl["D3"] = "[Name 1]"
    path = tmp_path / filename
    wb.save(path)
    return path


def test_reads_member_names_and_team_from_file_name(tmp_path):
    p = make_book(tmp_path, [("Budi", {}), ("Siti", {})])
    df, cols = load_aiesec_workbook(p, CFG)
    assert df.member.tolist() == ["Budi", "Siti"]
    assert set(df.team) == {"EWA"}


def test_skips_dashboard_personality_and_unfilled_template_sheets(tmp_path):
    p = make_book(tmp_path, [("Budi", {})])
    df, _ = load_aiesec_workbook(p, CFG)
    assert len(df) == 1


def test_pgs_fields_read_by_label_even_if_rows_shift(tmp_path):
    p = make_book(tmp_path, [("Budi", {"shift": 2})])
    row = load_aiesec_workbook(p, CFG)[0].iloc[0]
    assert row["PGS Areas"] == "area1 | area2 | area3 | area4"
    assert row["PGS Expectation TL"].startswith("tl1")
    assert row["PGS Goals leadership"] == "lead goal"
    assert row["PGS Goals personal"] == "personal goal"
    assert row["layout_warnings"] == ""


def test_smart_answers_read_per_quarter(tmp_path):
    p = make_book(tmp_path, [("Budi", {})])
    row = load_aiesec_workbook(p, CFG)[0].iloc[0]
    assert row["PGS Q3 Specific"] == "q3 Specific"
    assert row["PGS Q4 Time-bounded"] == "q4 Time-bounded"


def test_pdp_month_done_only_when_all_checkboxes_true(tmp_path):
    boxes = {"Aug": [True, True], "Sep": [True, False], "Oct": [False, False], "Nov": [True, True]}
    p = make_book(tmp_path, [("Budi", {"boxes": boxes})])
    row = load_aiesec_workbook(p, CFG)[0].iloc[0]
    assert [row[f"PDP {m}"] for m in ("Aug", "Sep", "Oct", "Nov")] == ["Done", "", "", "Done"]


def test_pdp_month_without_checkbox_rows_is_not_applicable(tmp_path):
    p = make_book(tmp_path, [("Budi", {"boxes": {"Aug": [True, True]}})])
    row = load_aiesec_workbook(p, CFG)[0].iloc[0]
    assert row["PDP Sep"] == NOT_APPLICABLE


def test_only_due_months_become_columns(tmp_path):
    p = make_book(tmp_path, [("Budi", {})])
    cfg = Config(deadline_text="d", source="aiesec", pdp_due_months=["Aug", "Sep"])
    df, cols = load_aiesec_workbook(p, cfg)
    assert [c for c in cols if c.startswith("PDP")] == ["PDP Aug", "PDP Sep"]
    assert "PDP Oct" not in df.columns


def test_unfilled_member_has_empty_fields(tmp_path):
    p = make_book(tmp_path, [("Budi", {"fill": False})])
    row = load_aiesec_workbook(p, CFG)[0].iloc[0]
    assert row["PGS Areas"] == "" and row["PGS Q3 Specific"] == ""


def test_missing_label_adds_layout_warning_and_skips_field(tmp_path):
    p = make_book(tmp_path, [("Budi", {"drop_label": "For your leadership"})])
    row = load_aiesec_workbook(p, CFG)[0].iloc[0]
    assert "For your leadership" in row["layout_warnings"]
    assert row["PGS Goals leadership"] == NOT_APPLICABLE


def test_file_without_team_prefix_uses_file_stem(tmp_path):
    p = make_book(tmp_path, [("Budi", {})], filename="Rekap PDP.xlsx")
    assert load_aiesec_workbook(p, CFG)[0].iloc[0].team == "Rekap PDP"


def test_unreadable_file_is_sheet_error(tmp_path):
    from pdp_pgs.rules import SheetError
    bad = tmp_path / "[X] bad.xlsx"
    bad.write_text("not a workbook")
    with pytest.raises(SheetError):
        load_aiesec_workbook(bad, CFG)


def test_sheet_inserted_one_column_to_the_right_is_still_read(tmp_path):
    p = make_book(tmp_path, [("Budi", {"cshift": 1})])
    row = load_aiesec_workbook(p, CFG)[0].iloc[0]
    assert row["member"] == "Budi"
    assert row["PGS Areas"].startswith("area1")
    assert row["PGS Q4 Specific"] == "q4 Specific"
    assert row["PDP Aug"] == "Done"
    assert row["layout_warnings"] == ""
