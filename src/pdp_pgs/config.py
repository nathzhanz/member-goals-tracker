"""Configuration loading for the PDP/PGS checker."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

DEFAULT_PLACEHOLDERS = ["-", "n/a", "na", "belum", "tbd", "nn", "ddd", "gg"]
DEFAULT_DUE_MONTHS = ["Aug", "Sep", "Oct", "Nov"]


class ConfigError(Exception):
    """Raised when the config file is missing or invalid."""


@dataclass(frozen=True)
class Config:
    deadline_text: str
    source: str = "flat"
    name_column: str = ""
    team_column: str | None = None
    check_columns: list[str] = field(default_factory=list)
    placeholders: list[str] = field(default_factory=lambda: list(DEFAULT_PLACEHOLDERS))
    pdp_due_months: list[str] = field(default_factory=lambda: list(DEFAULT_DUE_MONTHS))


def load_config(path: str | Path) -> Config:
    path = Path(path)
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        raise ConfigError(f"File config tidak ditemukan: {path}") from None
    except yaml.YAMLError as exc:
        raise ConfigError(f"Config tidak valid: {exc}") from None
    if not isinstance(raw, dict):
        raise ConfigError("Config harus berupa pasangan key: value")

    source = raw.get("source", "flat")
    if source not in ("flat", "aiesec"):
        raise ConfigError(f"source harus 'flat' atau 'aiesec', bukan {source!r}")

    required = ["deadline_text"]
    if source == "flat":
        required += ["name_column", "check_columns"]
    for key in required:
        if key not in raw:
            raise ConfigError(f"Key wajib tidak ada di config: {key}")

    check_columns = list(raw.get("check_columns", []))
    if source == "flat" and not check_columns:
        raise ConfigError("check_columns tidak boleh kosong")

    return Config(
        deadline_text=str(raw["deadline_text"]),
        source=source,
        name_column=str(raw.get("name_column", "")),
        team_column=raw.get("team_column"),
        check_columns=check_columns,
        placeholders=list(raw.get("placeholders", DEFAULT_PLACEHOLDERS)),
        pdp_due_months=list(raw.get("pdp_due_months", DEFAULT_DUE_MONTHS)),
    )
