import pandas as pd
import pytest

from pdp_pgs.mining import MiningError, mine_log

HEADER = "case_id,activity,timestamp,team,member\n"
ROWS = [
    ("EWA|A", "Checked", "2026-12-01 09:00:00"),
    ("EWA|A", "Flagged", "2026-12-01 09:00:01"),
    ("EWA|A", "Reminder drafted", "2026-12-01 09:00:02"),
    ("EWA|A", "Checked", "2026-12-03 09:00:00"),
    ("EWA|A", "Submitted", "2026-12-03 09:00:01"),
    ("EWA|B", "Checked", "2026-12-01 09:00:00"),
    ("EWA|C", "Checked", "2026-12-01 09:00:00"),
]


def write_log(tmp_path, rows=ROWS):
    p = tmp_path / "log.csv"
    p.write_text(
        HEADER + "".join(f"{c},{a},{t},{c.split('|')[0]},{c.split('|')[1]}\n" for c, a, t in rows),
        encoding="utf-8",
    )
    return p


def test_counts_cases_and_variants(tmp_path):
    r = mine_log(write_log(tmp_path), tmp_path / "out")
    assert r["cases"] == 3
    assert r["variants"][0] == (("Checked",), 2)
    assert len(r["variants"]) == 2


def test_edges_csv_has_directly_follows_counts(tmp_path):
    mine_log(write_log(tmp_path), tmp_path / "out")
    e = pd.read_csv(tmp_path / "out" / "edges.csv")
    row = e[(e.source == "Flagged") & (e.target == "Reminder drafted")]
    assert row["count"].tolist() == [1]


def test_average_hours_flagged_to_submitted(tmp_path):
    r = mine_log(write_log(tmp_path), tmp_path / "out")
    assert r["avg_hours_flagged_to_submitted"] == 48.0


def test_none_average_when_nobody_submitted(tmp_path):
    rows = [r for r in ROWS if r[1] != "Submitted"]
    assert mine_log(write_log(tmp_path, rows), tmp_path / "out")["avg_hours_flagged_to_submitted"] is None


def test_mermaid_file_contains_each_activity(tmp_path):
    mine_log(write_log(tmp_path), tmp_path / "out")
    text = (tmp_path / "out" / "process_map.md").read_text(encoding="utf-8")
    for a in ("Checked", "Flagged", "Reminder drafted", "Submitted"):
        assert a in text
    assert "flowchart LR" in text


def test_missing_file_raises_mining_error(tmp_path):
    with pytest.raises(MiningError):
        mine_log(tmp_path / "nope.csv", tmp_path / "out")


def test_empty_or_single_case_log_raises_mining_error_with_clear_message(tmp_path):
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    with pytest.raises(MiningError):
        mine_log(tmp_path / "empty.csv", tmp_path / "out")
    one = write_log(tmp_path, ROWS[:5])
    with pytest.raises(MiningError) as e:
        mine_log(one, tmp_path / "out")
    assert "minimal 2 case" in str(e.value)
