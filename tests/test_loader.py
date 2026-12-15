import pandas as pd
import pytest

from pdp_pgs.loader import load_sheet
from pdp_pgs.rules import SheetError


def test_load_csv_keeps_everything_as_text(tmp_path):
    p = tmp_path / "a.csv"
    p.write_text("Nama,PDP\nBudi,007\nSiti,\n", encoding="utf-8")
    df = load_sheet(p)
    assert df["PDP"].tolist() == ["007", ""]


def test_load_xlsx_reads_named_sheet(tmp_path):
    p = tmp_path / "a.xlsx"
    with pd.ExcelWriter(p) as w:
        pd.DataFrame({"x": ["1"]}).to_excel(w, sheet_name="one", index=False)
        pd.DataFrame({"Nama": ["Budi"]}).to_excel(w, sheet_name="two", index=False)
    assert load_sheet(p, sheet_name="two")["Nama"].tolist() == ["Budi"]


def test_load_rejects_unknown_extension(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("x")
    with pytest.raises(SheetError):
        load_sheet(p)


def test_missing_file_is_sheet_error(tmp_path):
    with pytest.raises(SheetError):
        load_sheet(tmp_path / "nope.csv")
