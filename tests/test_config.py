import pytest

from pdp_pgs.config import Config, ConfigError, load_config


def write(tmp_path, text):
    p = tmp_path / "c.yaml"
    p.write_text(text, encoding="utf-8")
    return p


FLAT = """
name_column: Nama
team_column: Tim
check_columns: ["PDP Q3", "PGS Q3"]
placeholders: ["-", "x"]
deadline_text: "Jumat, 18 Desember 2026"
"""


def test_load_config_reads_all_fields(tmp_path):
    c = load_config(write(tmp_path, FLAT))
    assert c.source == "flat"
    assert c.name_column == "Nama"
    assert c.team_column == "Tim"
    assert c.check_columns == ["PDP Q3", "PGS Q3"]
    assert c.placeholders == ["-", "x"]
    assert c.deadline_text == "Jumat, 18 Desember 2026"


def test_load_config_defaults(tmp_path):
    c = load_config(write(tmp_path, 'name_column: N\ncheck_columns: [A]\ndeadline_text: d\n'))
    assert c.team_column is None
    assert c.pdp_due_months == ["Aug", "Sep", "Oct", "Nov"]
    for p in ["-", "n/a", "na", "belum", "tbd", "nn", "ddd", "gg"]:
        assert p in c.placeholders


def test_aiesec_mode_needs_only_deadline(tmp_path):
    c = load_config(write(tmp_path, 'source: aiesec\ndeadline_text: d\n'))
    assert c.source == "aiesec"
    assert c.check_columns == []


def test_missing_required_key_names_the_key(tmp_path):
    with pytest.raises(ConfigError) as e:
        load_config(write(tmp_path, 'name_column: N\ndeadline_text: d\n'))
    assert "check_columns" in str(e.value)


def test_empty_check_columns_rejected(tmp_path):
    with pytest.raises(ConfigError):
        load_config(write(tmp_path, 'name_column: N\ncheck_columns: []\ndeadline_text: d\n'))


def test_unknown_source_rejected(tmp_path):
    with pytest.raises(ConfigError):
        load_config(write(tmp_path, 'source: foo\ndeadline_text: d\n'))


def test_missing_file_is_config_error(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "nope.yaml")
