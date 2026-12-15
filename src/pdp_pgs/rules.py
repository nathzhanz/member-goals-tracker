"""Completeness rules: turn a flat member table into a status report."""
from __future__ import annotations

import pandas as pd

from .config import Config

NOT_APPLICABLE = "(n/a)"
REPORT_COLUMNS = ["team", "member", "filled", "total", "status", "missing_fields", "layout_warnings"]


class SheetError(Exception):
    """Raised when the input sheet cannot be read or does not match the config."""


def is_filled(value: object, placeholders: list[str]) -> bool:
    text = "" if value is None else str(value).strip().lower()
    return bool(text) and text not in {p.strip().lower() for p in placeholders}


def check_members(
    df: pd.DataFrame,
    config: Config,
    default_team: str = "Tim",
    check_columns: list[str] | None = None,
) -> pd.DataFrame:
    """Return one report row per member.

    `check_columns` overrides config.check_columns (the AIESEC parser builds its own).
    """
    columns = check_columns if check_columns is not None else config.check_columns
    name_column, team_column = config.name_column, config.team_column
    if config.source == "aiesec":  # the AIESEC parser always emits these two columns
        name_column, team_column = "member", "team"
    required = [name_column] + ([team_column] if team_column else []) + columns
    for col in required:
        if col not in df.columns:
            raise SheetError(f"Kolom '{col}' tidak ditemukan di sheet")

    rows = []
    for _, rec in df.iterrows():
        member = str(rec[name_column]).strip()
        if not member:
            continue
        team = str(rec[team_column]).strip() if team_column else default_team
        team = team or default_team
        applicable = [c for c in columns if str(rec[c]).strip() != NOT_APPLICABLE]
        missing = [c for c in applicable if not is_filled(rec[c], config.placeholders)]
        filled = len(applicable) - len(missing)
        total = len(applicable)
        if not missing:
            status = "Complete"
        elif filled == 0:
            status = "Missing"
        else:
            status = "Incomplete"
        warnings = str(rec["layout_warnings"]) if "layout_warnings" in df.columns else ""
        rows.append(
            {
                "team": team,
                "member": member,
                "filled": filled,
                "total": total,
                "status": status,
                "missing_fields": "; ".join(missing),
                "layout_warnings": warnings,
            }
        )
    return pd.DataFrame(rows, columns=REPORT_COLUMNS)
