import pandas as pd
import pytest

from pdp_pgs.config import Config
from pdp_pgs.rules import NOT_APPLICABLE, SheetError, check_members

CFG = Config(deadline_text="d", name_column="Nama", team_column="Tim", check_columns=["PDP", "PGS"])


def df(rows):
    return pd.DataFrame(rows, columns=["Nama", "Tim", "PDP", "PGS"])


def status_of(rows, cfg=CFG, **kw):
    return check_members(df(rows), cfg, **kw)


def test_all_filled_is_complete():
    r = status_of([["Budi", "EWA", "a", "b"]]).iloc[0]
    assert (r.status, r.filled, r.total, r.missing_fields) == ("Complete", 2, 2, "")


def test_some_filled_is_incomplete_and_lists_missing_fields():
    r = status_of([["Budi", "EWA", "a", ""]]).iloc[0]
    assert (r.status, r.filled, r.missing_fields) == ("Incomplete", 1, "PGS")


def test_none_filled_is_missing():
    r = status_of([["Budi", "EWA", "", ""]]).iloc[0]
    assert (r.status, r.missing_fields) == ("Missing", "PDP; PGS")


def test_placeholders_count_as_not_filled():
    r = status_of([["A", "EWA", " - ", "N/A"], ["B", "EWA", "Belum", "ok"]])
    assert r.status.tolist() == ["Missing", "Incomplete"]


def test_blank_rows_are_skipped():
    r = status_of([["Budi", "EWA", "a", "b"], ["", "", "", ""], ["  ", "EWA", "", ""]])
    assert r.member.tolist() == ["Budi"]


def test_missing_column_names_the_column():
    bad = pd.DataFrame({"Nama": ["x"], "Tim": ["EWA"], "PDP": ["a"]})
    with pytest.raises(SheetError) as e:
        check_members(bad, CFG)
    assert "PGS" in str(e.value)


def test_team_falls_back_to_default_when_no_team_column():
    cfg = Config(deadline_text="d", name_column="Nama", check_columns=["PDP"])
    r = check_members(pd.DataFrame({"Nama": ["Budi"], "PDP": ["a"]}), cfg, default_team="MKT")
    assert r.team.tolist() == ["MKT"]


def test_not_applicable_cells_are_not_counted():
    r = status_of([["Budi", "EWA", "a", NOT_APPLICABLE]]).iloc[0]
    assert (r.status, r.total) == ("Complete", 1)


def test_layout_warnings_column_is_passed_through():
    d = df([["Budi", "EWA", "a", "b"]])
    d["layout_warnings"] = ["label X tidak ditemukan"]
    assert check_members(d, CFG).iloc[0].layout_warnings == "label X tidak ditemukan"


def test_aiesec_source_uses_member_and_team_columns():
    cfg = Config(deadline_text="d", source="aiesec")
    d = pd.DataFrame({"team": ["EWA"], "member": ["Budi"], "PGS Areas": ["x"]})
    r = check_members(d, cfg, check_columns=["PGS Areas"])
    assert r.iloc[0].member == "Budi" and r.iloc[0].team == "EWA"
