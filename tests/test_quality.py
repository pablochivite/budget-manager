"""Reading a CSV file and separating valid rows from invalid ones."""

from pathlib import Path

import pytest

from budget_manager import storage
from budget_manager.validation import check_amount, check_date

DATA = Path(__file__).parent.parent / "data"
HEADER = "id,date,kind,category,amount,currency\n"


def write(tmp_path, text: str) -> Path:
    path = tmp_path / "t.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_valid_sample_has_25_valid_rows():
    valid, invalid = storage.load(DATA / "sample_transactions.csv")
    assert (len(valid), len(invalid)) == (25, 0)


def test_invalid_sample_explains_every_bad_row():
    valid, invalid = storage.load(DATA / "sample_invalid.csv")
    assert list(valid["id"]) == ["T001", "T009"]
    expected = {
        3: "duplicate id 'T002' (rows 3, 4)",
        4: "duplicate id 'T002' (rows 3, 4)",
        5: "date must be a real day as YYYY-MM-DD, got '2026-09-31'",
        6: "amount must be > 0, got -12.00",
        7: "amount must be a number, got 'abc'",
        8: "category must be one of",
        9: "more values than columns",
        10: "id must not be empty",
        11: "kind must be one of",
    }
    assert list(invalid.index) == list(expected)
    for row, text in expected.items():
        assert text in invalid.loc[row, "reason"]


def test_a_row_with_two_problems_reports_both():
    _, invalid = storage.load(DATA / "sample_invalid.csv")
    assert "kind must be" in invalid.loc[11, "reason"]
    assert "currency must be" in invalid.loc[11, "reason"]


def test_duplicate_of_an_invalid_row_is_excluded_too(tmp_path):
    path = write(
        tmp_path,
        HEADER + "T001,2026-09-04,expense,food,10,EUR\nT001,bad,expense,food,20,EUR\n",
    )
    valid, invalid = storage.load(path)
    assert (len(valid), len(invalid)) == (0, 2)


def test_missing_columns_are_named(tmp_path):
    path = write(tmp_path, "id,date,category,amount\nT001,2026-09-04,food,10\n")
    with pytest.raises(ValueError, match="missing columns: kind, currency"):
        storage.load(path)


def test_repeated_column_is_rejected(tmp_path):
    path = write(tmp_path, "id,date,kind,category,amount,currency,amount\n")
    with pytest.raises(ValueError, match="repeated columns: amount"):
        storage.load(path)


def test_missing_file_has_a_clear_message(tmp_path):
    with pytest.raises(FileNotFoundError, match="file not found: .*nope.csv"):
        storage.load(tmp_path / "nope.csv")


def test_zero_byte_file_has_a_clear_message(tmp_path):
    with pytest.raises(ValueError, match="is empty"):
        storage.load(write(tmp_path, ""))


def test_header_only_file_gives_no_rows(tmp_path):
    valid, invalid = storage.load(write(tmp_path, HEADER))
    assert (len(valid), len(invalid)) == (0, 0)


def test_file_that_is_not_utf8_has_a_clear_message(tmp_path):
    path = tmp_path / "t.csv"
    path.write_bytes(HEADER.encode() + "T001,2026-09-04,expense,café,10,EUR\n".encode("latin-1"))
    with pytest.raises(ValueError, match="not UTF-8"):
        storage.load(path)


def test_short_row_is_reported_instead_of_crashing(tmp_path):
    _, invalid = storage.load(write(tmp_path, HEADER + "T001,2026-09-04,expense,food\n"))
    assert "amount must be a number, got ''" in invalid.loc[2, "reason"]


def test_blank_lines_are_ignored_but_row_numbers_stay_right(tmp_path):
    path = write(tmp_path, HEADER + "\nT001,bad,expense,food,10,EUR\n\n")
    _, invalid = storage.load(path)
    assert list(invalid.index) == [3]


def test_excel_byte_order_mark_and_id_called_NA_are_read_as_text(tmp_path):
    valid, _ = storage.load(write(tmp_path, "﻿" + HEADER + "NA,2026-09-04,expense,food,10,EUR\n"))
    assert list(valid["id"]) == ["NA"]


@pytest.mark.parametrize("text", ["20260904", "2026-W36-5", "04/09/2026", "2026-02-29", ""])
def test_only_real_yyyy_mm_dd_dates_are_accepted(text):
    with pytest.raises(ValueError, match="date must be"):
        check_date(text)


@pytest.mark.parametrize("text", ["1_000", "1e3", " 10"])
def test_amounts_python_would_reinterpret_are_rejected(text):
    with pytest.raises(ValueError, match="plain digits"):
        check_amount(text)


def test_save_refuses_to_drop_extra_columns(tmp_path):
    path = write(tmp_path, HEADER.strip() + ",notes\nT001,2026-09-04,expense,food,10,EUR,lunch\n")
    before = path.read_bytes()
    with pytest.raises(ValueError, match="extra columns: notes"):
        storage.save(path, [])
    assert path.read_bytes() == before


def test_unnamed_column_in_the_middle_does_not_shift_the_others(tmp_path):
    path = write(
        tmp_path, "id,,date,kind,category,amount,currency\nT001,x,2026-09-04,expense,food,10,EUR\n"
    )
    valid, _ = storage.load(path)
    assert valid.loc[2].to_dict()["date"] == "2026-09-04"


def test_save_refuses_to_drop_an_unnamed_column(tmp_path):
    path = write(tmp_path, "id,,date,kind,category,amount,currency\n")
    with pytest.raises(ValueError, match="extra columns"):
        storage.save(path, [])
