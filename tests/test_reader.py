from pathlib import Path

import pytest
from openpyxl import Workbook

from text_to_mp3.reader import InputError, Row, read_rows

HEADER = ["No", "Name", "Information"]


def make_xlsx(path: Path, *rows: list) -> Path:
    workbook = Workbook()
    for row in rows:
        workbook.active.append(row)
    workbook.save(path)
    return path


def test_reads_xlsx(tmp_path):
    path = make_xlsx(tmp_path / "a.xlsx", HEADER, [1.0, " Gujarat ", "नमस्ते"])
    assert read_rows(path) == [Row(2, "1", "Gujarat", "नमस्ते")]


def test_reads_csv_saved_by_excel(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("No,Name,Information\n1,Gujarat,नमस्ते\n", encoding="utf-8-sig")
    assert read_rows(path) == [Row(2, "1", "Gujarat", "नमस्ते")]


def test_columns_can_be_in_any_order_and_case(tmp_path):
    path = make_xlsx(
        tmp_path / "a.xlsx", ["INFORMATION", "Extra", "no", "name"], ["hi", "x", 7, "A"]
    )
    assert read_rows(path) == [Row(2, "7", "A", "hi")]


def test_blank_rows_are_ignored_but_keep_line_numbers(tmp_path):
    path = make_xlsx(tmp_path / "a.xlsx", HEADER, [1, "A", "x"], [None, None, None], [2, "B", "y"])
    assert [row.line for row in read_rows(path)] == [2, 4]


def test_short_csv_row(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("No,Name,Information\n1,A\n", encoding="utf-8")
    assert read_rows(path) == [Row(2, "1", "A", "")]


def test_missing_column(tmp_path):
    path = make_xlsx(tmp_path / "a.xlsx", ["No", "Name"], [1, "A"])
    with pytest.raises(InputError, match="Information"):
        read_rows(path)


@pytest.mark.parametrize("name", ["missing.xlsx", "notes.txt"])
def test_unusable_path(tmp_path, name):
    with pytest.raises(InputError):
        read_rows(tmp_path / name)


def test_damaged_file(tmp_path):
    path = tmp_path / "bad.xlsx"
    path.write_bytes(b"not a spreadsheet")
    with pytest.raises(InputError, match="could not read"):
        read_rows(path)


def test_sample_file_is_valid():
    sample = Path(__file__).parent.parent / "examples" / "sample.xlsx"
    assert len(read_rows(sample)) == 1
