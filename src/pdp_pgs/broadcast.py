"""Draft the reminder broadcast (text only, nothing is sent)."""
from __future__ import annotations

import pandas as pd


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
        lines.append(f"- {r.member}: {r.missing_fields}")
    lines += [
        "",
        "Kalau ada kendala saat mengisi, langsung kabari HR ya. Terima kasih! 🙏",
    ]
    return "\n".join(lines)
