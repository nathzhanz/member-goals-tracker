"""Append-only event log: one row per (member, activity, time) for process mining."""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

EVENT_COLUMNS = ["case_id", "activity", "timestamp", "team", "member"]
OPEN_ACTIVITIES = {"Flagged", "Reminder drafted"}
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def _open_cases(log_path: Path) -> set[str]:
    if not log_path.exists() or log_path.stat().st_size == 0:
        return set()
    existing = pd.read_csv(log_path, dtype=str, encoding="utf-8")
    if existing.empty:
        return set()
    last = existing.groupby("case_id").tail(1)
    return set(last.loc[last["activity"].isin(OPEN_ACTIVITIES), "case_id"])


def append_events(report: pd.DataFrame, log_path: str | Path, run_time: datetime) -> int:
    """Append this run's events and return how many were written.

    Per member: always `Checked`; if not Complete, `Flagged` (first time only) and
    `Reminder drafted`; if Complete after being open, `Submitted`. Events of one member
    in one run are spaced one second apart so their order is unambiguous.
    """
    path = Path(log_path)
    open_cases = _open_cases(path)
    rows = []
    for r in report.itertuples():
        case_id = f"{r.team}|{r.member}"
        activities = ["Checked"]
        if r.status != "Complete":
            if case_id not in open_cases:
                activities.append("Flagged")
            activities.append("Reminder drafted")
        elif case_id in open_cases:
            activities.append("Submitted")
        for i, activity in enumerate(activities):
            ts = (run_time + timedelta(seconds=i)).strftime(TIME_FORMAT)
            rows.append([case_id, activity, ts, r.team, r.member])
    if not rows:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.exists() and path.stat().st_size > 0
    pd.DataFrame(rows, columns=EVENT_COLUMNS).to_csv(
        path, mode="a", header=not new, index=False, encoding="utf-8"
    )
    return len(rows)
