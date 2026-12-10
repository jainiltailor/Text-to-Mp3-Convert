"""Read rows from an Excel or CSV file."""

import csv
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from openpyxl import load_workbook

REQUIRED_COLUMNS = ("No", "Name", "Information")


class InputError(Exception):
    """The input file cannot be used."""


@dataclass(frozen=True)
class Row:
    line: int  # row number in the file, for error messages
    number: str
    name: str
    text: str


def read_rows(path: Path) -> list[Row]:
    """Return every non-blank row of an .xlsx or .csv file."""
    readers = {".xlsx": _read_xlsx, ".csv": _read_csv}
    reader = readers.get(path.suffix.lower())
    if reader is None:
        raise InputError(f"unsupported file type '{path.suffix}' (use .xlsx or .csv)")
    if not path.is_file():
        raise InputError(f"file not found: {path}")

    try:
        table = list(reader(path))
    except Exception as exc:  # a damaged file can raise almost anything
        raise InputError(f"could not read {path}: {exc}") from exc
    return _parse(table)


def _read_xlsx(path: Path) -> Iterator[Iterable[object]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        yield from workbook.worksheets[0].iter_rows(values_only=True)
    finally:
        workbook.close()


def _read_csv(path: Path) -> Iterator[Iterable[object]]:
    # utf-8-sig also accepts the marker Excel adds to the start of CSV files.
    with path.open(newline="", encoding="utf-8-sig") as file:
        yield from csv.reader(file)


def _parse(table: list[Iterable[object]]) -> list[Row]:
    if not table:
        raise InputError("the file is empty")

    header = [_clean(cell).lower() for cell in table[0]]
    missing = [name for name in REQUIRED_COLUMNS if name.lower() not in header]
    if missing:
        raise InputError(f"missing column(s): {', '.join(missing)}")
    positions = [header.index(name.lower()) for name in REQUIRED_COLUMNS]

    rows = []
    for line, cells in enumerate(table[1:], start=2):
        values = [_clean(cell) for cell in cells]
        values += [""] * (len(header) - len(values))  # short rows
        number, name, text = (values[i] for i in positions)
        if number or name or text:
            rows.append(Row(line, number, name, text))
    return rows


def _clean(cell: object) -> str:
    if cell is None:
        return ""
    if isinstance(cell, float) and cell.is_integer():
        cell = int(cell)  # Excel stores whole numbers as 1.0
    return str(cell).strip()
