"""Draft the reminder broadcast (text only, nothing is sent)."""
from __future__ import annotations

import pandas as pd


SMART = ["Specific", "Measurable", "Achievable", "Relevant", "Time-bounded"]


def compact_fields(missing_fields: str) -> str:
    """Collapse the five SMART items of a quarter into one entry for readability."""
    fields = [f for f in missing_fields.split("; ") if f]
    for quarter in ("Q3", "Q4"):
        items = [f"PGS {quarter} {x}" for x in SMART]
        if all(i in fields for i in items):
            first = fields.index(items[0])
            fields = [f for f in fields if f not in items]
            fields.insert(min(first, len(fields)), f"PGS {quarter} (SMART)")
    return "; ".join(fields)


def build_broadcast(report: pd.DataFrame, team: str, deadline_text: str) -> str:
    rows = report[(report["team"] == team) & (report["status"] != "Complete")]
    if rows.empty:
        return (
            f"Halo tim {team}! 👋\n\n"
            "Terima kasih, PDP dan PGS kalian sudah lengkap semua. Pertahankan ya! 🙌"
        )
    lines = [
        f"Halo tim {team}! 👋",
        "",
        "Ini pengingat penting: PDP dan PGS kalian masih ada yang belum lengkap.",
        "Mohon dilengkapi paling lambat "
        f"{deadline_text}.",
        "",
    ]
    for r in rows.itertuples():
        lines.append(f"- {r.member}: {compact_fields(r.missing_fields)}")
    lines += [
        "",
        "Kalau ada kendala saat mengisi, langsung kabari HR ya. Terima kasih! 🙏",
    ]
    return "\n".join(lines)
