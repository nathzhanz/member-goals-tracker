"""Process mining over the event log (pm4py): directly-follows graph, variants, timing."""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pm4py

from .eventlog import EVENT_COLUMNS


class MiningError(Exception):
    """Raised when the event log cannot be mined."""


def _node_id(name: str) -> str:
    return "n_" + re.sub(r"\W+", "_", name)


def _mermaid(edges: pd.DataFrame, activities: list[str]) -> str:
    lines = ["```mermaid", "flowchart LR"]
    for a in activities:
        lines.append(f'    {_node_id(a)}["{a}"]')
    for e in edges.itertuples():
        lines.append(f"    {_node_id(e.source)} -->|{e.count}| {_node_id(e.target)}")
    lines.append("```")
    return "\n".join(lines) + "\n"


def mine_log(log_path: str | Path, out_dir: str | Path) -> dict:
    path = Path(log_path)
    if not path.exists():
        raise MiningError(f"Event log tidak ditemukan: {path}. Jalankan 'check' dulu.")
    try:
        df = pd.read_csv(path, dtype=str, encoding="utf-8")
    except pd.errors.EmptyDataError:
        raise MiningError("Event log kosong. Jalankan 'check' dulu.") from None
    if list(df.columns) != EVENT_COLUMNS:
        raise MiningError(f"Kolom event log tidak sesuai, harus: {', '.join(EVENT_COLUMNS)}")
    cases = df["case_id"].nunique()
    if cases < 2:
        raise MiningError(
            f"Event log baru berisi {cases} case; butuh minimal 2 case untuk process mining. "
            "Jalankan 'check' pada data yang lebih banyak atau beberapa kali."
        )

    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    pm_df = pm4py.format_dataframe(
        df, case_id="case_id", activity_key="activity", timestamp_key="timestamp"
    )
    dfg, _, _ = pm4py.discover_dfg(pm_df)
    edges = pd.DataFrame(
        [(a, b, int(n)) for (a, b), n in dfg.items()], columns=["source", "target", "count"]
    ).sort_values(["count", "source", "target"], ascending=[False, True, True])
    variants = sorted(
        ((tuple(v), int(n)) for v, n in pm4py.get_variants(pm_df).items()),
        key=lambda x: (-x[1], x[0]),
    )

    flagged = df[df.activity == "Flagged"].groupby("case_id")["timestamp"].min()
    submitted = df[df.activity == "Submitted"].groupby("case_id")["timestamp"].min()
    both = pd.concat([flagged.rename("f"), submitted.rename("s")], axis=1).dropna()
    avg_hours = None
    if not both.empty:
        avg_hours = float(((both["s"] - both["f"]).dt.total_seconds() / 3600).mean())

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    edges_path, map_path = out / "edges.csv", out / "process_map.md"
    edges.to_csv(edges_path, index=False, encoding="utf-8")
    activities = sorted(set(edges["source"]) | set(edges["target"]) | set(df["activity"]))
    map_path.write_text(_mermaid(edges, activities), encoding="utf-8")
    return {
        "cases": int(cases),
        "variants": variants,
        "avg_hours_flagged_to_submitted": avg_hours,
        "files": [str(edges_path), str(map_path)],
    }
