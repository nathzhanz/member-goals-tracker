"""Create FAKE sample data: a demo AIESEC-style workbook and a 4-day simulated event log.

Run from the project root:  python scripts/make_sample_data.py
Everything here is invented (names, answers, dates). The sample log is for demos only.
"""
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pdp_pgs.cli import main  # noqa: E402
from pdp_pgs.sample import make_workbook  # noqa: E402

SAMPLE = ROOT / "data" / "sample"
BOOK = SAMPLE / "[DEMO] Personal Development Plan_.xlsx"
ALL_DONE = {m: [True, True] for m in ("Aug", "Sep", "Oct", "Nov")}


def day_members(day: int):
    """Who is still incomplete on each simulated day (0 = first check)."""
    pending = {
        "Aurora Demo": {},
        "Bima Demo": {"blank": {"q4"}} if day < 2 else {},
        "Citra Demo": {"fill": False, "boxes": {m: [False] for m in ALL_DONE}} if day < 3 else {},
        "Dimas Demo": {"boxes": {**ALL_DONE, "Nov": [True, False]}} if day < 1 else {},
        "Eka Demo": {"blank": {"areas", "exp"}} if day < 3 else {},
        "Fajar Demo": {"placeholder": {"lead", "personal"}} if day < 2 else {},
        "Gita Demo": {},
        "Hana Demo": {"blank": {"q3", "q4"}, "boxes": {**ALL_DONE, "Oct": [False, False]}},  # never finishes
    }
    return list(pending.items())


def main_script() -> None:
    SAMPLE.mkdir(parents=True, exist_ok=True)
    config = ROOT / "config.example.yaml"
    log = SAMPLE / "sample_event_log.csv"
    log.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for day in range(4):
            make_workbook(BOOK, day_members(day))
            code = main(
                [
                    "check", "--input", str(BOOK), "--config", str(config),
                    "--out-dir", str(Path(tmp) / f"day{day}"), "--log", str(log),
                    "--run-time", f"2026-12-{15 + day:02d} 09:00",
                ]
            )
            if code != 0:
                raise SystemExit(code)
        shutil.copy(Path(tmp) / "day0" / "report.csv", SAMPLE / "sample_report_day0.csv")
        shutil.copy(Path(tmp) / "day0" / "broadcast_DEMO.txt", SAMPLE / "sample_broadcast_day0.txt")
    make_workbook(BOOK, day_members(0))  # leave the day-0 workbook as the demo input
    print(f"Sample siap di {SAMPLE}")


if __name__ == "__main__":
    main_script()
