from pathlib import Path

import pandas as pd

from pdp_pgs.cli import main
from pdp_pgs.sample import make_workbook

CONFIG = 'source: aiesec\ndeadline_text: "Jumat"\n'


def setup(tmp_path, members=None):
    members = members or [
        ("Aurora", {}),
        ("Bima", {"blank": {"q4"}}),
        ("Citra", {"fill": False, "boxes": {"Aug": [False], "Sep": [False], "Oct": [False], "Nov": [False]}}),
    ]
    book = make_workbook(tmp_path / "[DEMO] Personal Development Plan_.xlsx", members)
    cfg = tmp_path / "c.yaml"
    cfg.write_text(CONFIG, encoding="utf-8")
    return book, cfg


def run(tmp_path, book, cfg, *extra, out="out"):
    return main(["check", "--input", str(book), "--config", str(cfg), "--out-dir", str(tmp_path / out), *extra])


def test_check_writes_report_and_broadcast_and_log(tmp_path):
    book, cfg = setup(tmp_path)
    assert run(tmp_path, book, cfg, "--run-time", "2026-12-15 09:00") == 0
    out = tmp_path / "out"
    rep = pd.read_csv(out / "report.csv")
    assert dict(zip(rep.member, rep.status)) == {"Aurora": "Complete", "Bima": "Incomplete", "Citra": "Missing"}
    text = (out / "broadcast_DEMO.txt").read_text(encoding="utf-8")
    assert "Bima" in text and "Citra" in text and "Aurora" not in text
    log = pd.read_csv(out / "event_log.csv")
    assert set(log.activity) == {"Checked", "Flagged", "Reminder drafted"}


def test_check_twice_does_not_duplicate_flagged(tmp_path):
    book, cfg = setup(tmp_path)
    run(tmp_path, book, cfg, "--run-time", "2026-12-15 09:00")
    run(tmp_path, book, cfg, "--run-time", "2026-12-16 09:00")
    log = pd.read_csv(tmp_path / "out" / "event_log.csv")
    assert (log.activity == "Flagged").sum() == 2  # Bima and Citra, once each
    assert log.columns.tolist().count("case_id") == 1


def test_no_log_flag_skips_event_log(tmp_path):
    book, cfg = setup(tmp_path)
    assert run(tmp_path, book, cfg, "--no-log") == 0
    assert not (tmp_path / "out" / "event_log.csv").exists()


def test_check_with_bad_column_returns_2_and_names_column(tmp_path, capsys):
    csv = tmp_path / "a.csv"
    csv.write_text("Nama,PDP\nBudi,ok\n", encoding="utf-8")
    cfg = tmp_path / "flat.yaml"
    cfg.write_text('name_column: Nama\ncheck_columns: [PDP, PGS]\ndeadline_text: d\n', encoding="utf-8")
    assert main(["check", "--input", str(csv), "--config", str(cfg), "--out-dir", str(tmp_path / "o")]) == 2
    err = capsys.readouterr().err
    assert "PGS" in err and "Traceback" not in err


def test_member_completing_between_runs_gets_submitted(tmp_path):
    book, cfg = setup(tmp_path)
    run(tmp_path, book, cfg, "--run-time", "2026-12-15 09:00")
    fixed = make_workbook(tmp_path / "[DEMO] Personal Development Plan_.xlsx", [("Aurora", {}), ("Bima", {}), ("Citra", {})])
    run(tmp_path, fixed, cfg, "--run-time", "2026-12-17 09:00")
    log = pd.read_csv(tmp_path / "out" / "event_log.csv")
    assert log[log.activity == "Submitted"].member.tolist() == ["Bima", "Citra"]


def test_mine_on_log_from_two_runs_writes_map(tmp_path, capsys):
    book, cfg = setup(tmp_path)
    run(tmp_path, book, cfg, "--run-time", "2026-12-15 09:00")
    fixed = make_workbook(tmp_path / "[DEMO] Personal Development Plan_.xlsx", [("Aurora", {}), ("Bima", {}), ("Citra", {})])
    run(tmp_path, fixed, cfg, "--run-time", "2026-12-17 09:00")
    assert main(["mine", "--log", str(tmp_path / "out" / "event_log.csv"), "--out-dir", str(tmp_path / "m")]) == 0
    assert (tmp_path / "m" / "process_map.md").exists()
    assert "48.0 jam" in capsys.readouterr().out


def test_mine_empty_log_returns_2(tmp_path):
    log = tmp_path / "e.csv"
    log.write_text("", encoding="utf-8")
    assert main(["mine", "--log", str(log), "--out-dir", str(tmp_path / "m")]) == 2


def test_layout_warning_is_printed_for_manual_check(tmp_path, capsys):
    book, cfg = setup(tmp_path, [("Aurora", {"drop_label": "For your leadership"})])
    run(tmp_path, book, cfg, "--no-log")
    assert "Cek manual" in capsys.readouterr().out


def test_directory_input_skips_template_files(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    make_workbook(d / "[A] Personal Development Plan_.xlsx", [("Aurora", {})])
    make_workbook(d / "[COPY!] Personal Development Plan _ Template.xlsx", [("Zzz", {})])
    cfg = tmp_path / "c.yaml"
    cfg.write_text(CONFIG, encoding="utf-8")
    assert main(["check", "--input", str(d), "--config", str(cfg), "--out-dir", str(tmp_path / "o"), "--no-log"]) == 0
    assert pd.read_csv(tmp_path / "o" / "report.csv").member.tolist() == ["Aurora"]


def test_flat_csv_mode_uses_file_stem_when_no_team_column(tmp_path):
    csv = tmp_path / "EWA.csv"
    csv.write_text("Nama,PDP\nBudi,ok\n", encoding="utf-8")
    cfg = tmp_path / "f.yaml"
    cfg.write_text('name_column: Nama\ncheck_columns: [PDP]\ndeadline_text: d\n', encoding="utf-8")
    assert main(["check", "--input", str(csv), "--config", str(cfg), "--out-dir", str(tmp_path / "o"), "--no-log"]) == 0
    assert pd.read_csv(tmp_path / "o" / "report.csv").team.tolist() == ["EWA"]
