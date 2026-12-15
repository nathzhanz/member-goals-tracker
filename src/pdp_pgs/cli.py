"""Command line interface: `check` and `mine`."""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from .aiesec import load_aiesec_workbook
from .broadcast import build_broadcast
from .config import Config, ConfigError, load_config
from .eventlog import append_events
from .loader import load_sheet
from .mining import MiningError, mine_log
from .rules import SheetError, check_members

SKIP_NAME_HINTS = ("template", "copy!")


def _expand_inputs(inputs: list[str]) -> list[Path]:
    files: list[Path] = []
    for item in inputs:
        p = Path(item)
        if p.is_dir():
            files += sorted(
                f
                for f in p.glob("*.xlsx")
                if not f.name.startswith("~$") and not any(h in f.name.lower() for h in SKIP_NAME_HINTS)
            )
        elif p.exists():
            files.append(p)
        else:
            raise SheetError(f"File atau folder tidak ditemukan: {p}")
    if not files:
        raise SheetError("Tidak ada file .xlsx yang bisa dibaca di input")
    return files


def _report_for(path: Path, config: Config, sheet: str | None, team: str | None) -> pd.DataFrame:
    if config.source == "aiesec":
        df, columns = load_aiesec_workbook(path, config)
        return check_members(df, config, check_columns=columns)
    df = load_sheet(path, sheet_name=sheet if sheet is not None else 0)
    return check_members(df, config, default_team=team or path.stem)


def _safe(name: str) -> str:
    return re.sub(r"[^\w.-]+", "_", name).strip("_") or "tim"


def run_check(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    files = _expand_inputs(args.input)
    report = pd.concat(
        [_report_for(f, config, args.sheet, args.team) for f in files], ignore_index=True
    )
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    report.to_csv(out / "report.csv", index=False, encoding="utf-8")
    for team in report["team"].unique():
        text = build_broadcast(report, team, config.deadline_text)
        (out / f"broadcast_{_safe(team)}.txt").write_text(text, encoding="utf-8")

    events = 0
    if not args.no_log:
        run_time = datetime.strptime(args.run_time, "%Y-%m-%d %H:%M") if args.run_time else datetime.now()
        log = Path(args.log) if args.log else out / "event_log.csv"
        events = append_events(report, log, run_time)

    print(f"Selesai mengecek {len(report)} member dari {report['team'].nunique()} tim.")
    for team, grp in report.groupby("team", sort=False):
        counts = grp["status"].value_counts().to_dict()
        print(f"  {team}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    flagged = report[report["layout_warnings"] != ""]
    for r in flagged.itertuples():
        print(f"  ⚠ Cek manual {r.team} / {r.member}: {r.layout_warnings}")
    print(f"Laporan dan broadcast ditulis ke {out}/")
    if not args.no_log:
        print(f"{events} event ditambahkan ke log.")
    return 0


def run_mine(args: argparse.Namespace) -> int:
    result = mine_log(args.log, args.out_dir)
    print(f"Case: {result['cases']}")
    print("Varian proses (jalur : jumlah case):")
    for path, n in result["variants"]:
        print(f"  {n:>3} : {' -> '.join(path)}")
    avg = result["avg_hours_flagged_to_submitted"]
    print(
        "Rata-rata waktu dari 'Flagged' ke 'Submitted': "
        + (f"{avg:.1f} jam" if avg is not None else "belum ada yang selesai")
    )
    print("File: " + ", ".join(result["files"]))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pdp_pgs", description="Pengecek PDP/PGS member")
    sub = parser.add_subparsers(dest="command", required=True)

    c = sub.add_parser("check", help="cek kelengkapan PDP/PGS, buat broadcast dan catat event")
    c.add_argument("--input", nargs="+", required=True, help="file .xlsx/.csv atau folder")
    c.add_argument("--config", required=True)
    c.add_argument("--sheet", help="nama sheet (mode flat)")
    c.add_argument("--team", help="nama tim jika sheet tidak punya kolom tim (mode flat)")
    c.add_argument("--out-dir", default="out")
    c.add_argument("--log", help="path event log (default: <out-dir>/event_log.csv)")
    c.add_argument("--no-log", action="store_true", help="jangan catat event")
    c.add_argument("--run-time", help="waktu pengecekan 'YYYY-MM-DD HH:MM' (untuk simulasi/tes)")
    c.set_defaults(func=run_check)

    m = sub.add_parser("mine", help="process mining dari event log")
    m.add_argument("--log", default="out/event_log.csv")
    m.add_argument("--out-dir", default="out")
    m.set_defaults(func=run_mine)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ConfigError, SheetError, MiningError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:  # e.g. bad --run-time
        print(f"Error: {exc}", file=sys.stderr)
        return 2
