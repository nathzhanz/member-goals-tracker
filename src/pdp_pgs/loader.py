"""Load a flat team sheet (.csv or .xlsx) as text."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .rules import SheetError


def load_sheet(path: str | Path, sheet_name: str | int = 0) -> pd.DataFrame:
    path = Path(path)
    suffix = path.suffix.lower()
    try:
        if suffix == ".csv":
            df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
        elif suffix in (".xlsx", ".xlsm"):
            df = pd.read_excel(path, sheet_name=sheet_name, dtype=str, keep_default_na=False)
        else:
            raise SheetError(f"Format file tidak didukung: {suffix or path.name} (pakai .csv atau .xlsx)")
    except FileNotFoundError:
        raise SheetError(f"File tidak ditemukan: {path}") from None
    except ValueError as exc:  # e.g. missing sheet name
        raise SheetError(f"Gagal membaca {path.name}: {exc}") from None
    return df.fillna("")
