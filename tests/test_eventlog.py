from datetime import datetime

import pandas as pd

from pdp_pgs.eventlog import EVENT_COLUMNS, append_events

T1, T2, T3 = datetime(2026, 12, 1, 9), datetime(2026, 12, 2, 9), datetime(2026, 12, 3, 9)


def rep(*rows):
    return pd.DataFrame(rows, columns=["team", "member", "status"])


def acts(path, case_id):
    df = pd.read_csv(path)
    return df[df.case_id == case_id].activity.tolist()


def test_first_run_complete_member_only_checked(tmp_path):
    log = tmp_path / "l.csv"
    append_events(rep(("EWA", "Budi", "Complete")), log, T1)
    assert acts(log, "EWA|Budi") == ["Checked"]


def test_first_run_incomplete_member_gets_checked_flagged_reminder(tmp_path):
    log = tmp_path / "l.csv"
    append_events(rep(("EWA", "Budi", "Incomplete")), log, T1)
    assert acts(log, "EWA|Budi") == ["Checked", "Flagged", "Reminder drafted"]


def test_second_run_still_incomplete_adds_checked_and_reminder_not_flagged_again(tmp_path):
    log = tmp_path / "l.csv"
    append_events(rep(("EWA", "Budi", "Missing")), log, T1)
    append_events(rep(("EWA", "Budi", "Missing")), log, T2)
    assert acts(log, "EWA|Budi") == [
        "Checked", "Flagged", "Reminder drafted", "Checked", "Reminder drafted",
    ]


def test_member_who_completes_gets_submitted_once(tmp_path):
    log = tmp_path / "l.csv"
    append_events(rep(("EWA", "Budi", "Missing")), log, T1)
    append_events(rep(("EWA", "Budi", "Complete")), log, T2)
    append_events(rep(("EWA", "Budi", "Complete")), log, T3)
    assert acts(log, "EWA|Budi")[-3:] == ["Checked", "Submitted", "Checked"]
    assert acts(log, "EWA|Budi").count("Submitted") == 1


def test_same_name_in_two_teams_are_separate_cases(tmp_path):
    log = tmp_path / "l.csv"
    append_events(rep(("EWA", "Budi", "Missing"), ("MKT", "Budi", "Complete")), log, T1)
    assert acts(log, "EWA|Budi") == ["Checked", "Flagged", "Reminder drafted"]
    assert acts(log, "MKT|Budi") == ["Checked"]


def test_header_written_once_and_utf8_names_survive(tmp_path):
    log = tmp_path / "l.csv"
    append_events(rep(("EWA", "Nikmah Núr", "Complete")), log, T1)
    append_events(rep(("EWA", "Nikmah Núr", "Complete")), log, T2)
    text = log.read_text(encoding="utf-8")
    assert text.count("case_id") == 1
    assert "Núr" in text
    assert list(pd.read_csv(log).columns) == EVENT_COLUMNS


def test_returns_count_of_appended_events(tmp_path):
    assert append_events(rep(("EWA", "A", "Complete"), ("EWA", "B", "Missing")), tmp_path / "l.csv", T1) == 4


def test_events_of_one_member_have_increasing_timestamps(tmp_path):
    log = tmp_path / "l.csv"
    append_events(rep(("EWA", "Budi", "Missing")), log, T1)
    ts = pd.to_datetime(pd.read_csv(log).timestamp)
    assert ts.is_monotonic_increasing and ts.nunique() == 3


def test_empty_report_writes_nothing(tmp_path):
    log = tmp_path / "l.csv"
    assert append_events(rep(), log, T1) == 0
    assert not log.exists()
