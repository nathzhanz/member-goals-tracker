import pandas as pd

from pdp_pgs.broadcast import build_broadcast

REPORT = pd.DataFrame(
    [
        ["EWA", "Budi", 1, 2, "Incomplete", "PGS Q3", ""],
        ["EWA", "Siti", 2, 2, "Complete", "", ""],
        ["MKT", "Andi", 0, 2, "Missing", "PDP Aug; PGS Areas", ""],
    ],
    columns=["team", "member", "filled", "total", "status", "missing_fields", "layout_warnings"],
)


def test_lists_only_members_who_are_not_complete():
    msg = build_broadcast(REPORT, "EWA", "Jumat")
    assert "Budi" in msg and "Siti" not in msg


def test_each_listed_member_shows_missing_fields():
    assert "Budi: PGS Q3" in build_broadcast(REPORT, "EWA", "Jumat")


def test_message_contains_team_and_deadline():
    msg = build_broadcast(REPORT, "MKT", "Jumat, 18 Desember 2026")
    assert "MKT" in msg and "Jumat, 18 Desember 2026" in msg


def test_all_complete_returns_thank_you_without_names():
    done = REPORT[REPORT.status == "Complete"]
    msg = build_broadcast(done, "EWA", "Jumat")
    assert "Terima kasih" in msg and "Siti" not in msg


def test_only_includes_requested_team():
    assert "Andi" not in build_broadcast(REPORT, "EWA", "Jumat")


def test_five_smart_items_of_a_quarter_are_collapsed():
    from pdp_pgs.broadcast import compact_fields
    full = "; ".join(f"PGS Q3 {x}" for x in ["Specific", "Measurable", "Achievable", "Relevant", "Time-bounded"])
    assert compact_fields(f"PGS Areas; {full}; PDP Aug") == "PGS Areas; PGS Q3 (SMART); PDP Aug"
    assert compact_fields("PGS Q4 Specific; PDP Nov") == "PGS Q4 Specific; PDP Nov"
