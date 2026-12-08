"""Reading and writing CSV files. No rules about transactions and no printing here."""

import csv
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from budget_manager.models import FIELDS, Transaction
from budget_manager.validation import split_rows

MAX_COLUMNS = 20


def read_table(path: Path) -> pd.DataFrame:
    """Read the file as text, changing nothing. The index is the row number in the file.

    The header is read as a normal row and there are spare columns. With its default
    settings read_csv shifts every column when the first row has one value too many.
    """
    if not path.exists():
        raise FileNotFoundError(f"file not found: {path}")
    try:
        raw = pd.read_csv(
            path,
            sep=",",
            encoding="utf-8-sig",  # UTF-8, with or without the mark Excel adds
            header=None,
            names=range(MAX_COLUMNS),
            dtype=str,  # keep 007 as 007; validation decides what is a number
            keep_default_na=False,  # keep the text "NA" as text
            skip_blank_lines=False,  # so the row numbers match the file
        ).fillna("")
    except UnicodeDecodeError:
        raise ValueError(f"{path} is not UTF-8 text; save it as 'CSV UTF-8'") from None
    except pd.errors.ParserError as error:
        raise ValueError(f"{path} is not a readable CSV file: {error}") from None

    if raw.empty:
        raise ValueError(f"{path} is empty: it needs a header row ({','.join(FIELDS)})")

    raw.index = raw.index + 1
    header = without_trailing_blanks(raw.iloc[0])  # drop the spare columns
    check_columns(path, header)

    body = raw.iloc[1:]
    table = body[[header.index(field) for field in FIELDS]].set_axis(list(FIELDS), axis=1)
    table["extra"] = ["".join(values) for values in body.iloc[:, len(header) :].to_numpy()]
    return table[body.ne("").any(axis=1)]  # drop lines that are completely blank


def without_trailing_blanks(names) -> list[str]:
    names = list(names)
    while names and not names[-1]:
        names.pop()
    return names


def check_columns(path: Path, header: list[str]) -> None:
    """The six columns must exist, once each. Other columns are allowed and ignored."""
    missing = [field for field in FIELDS if field not in header]
    if missing:
        raise ValueError(
            f"{path} has missing columns: {', '.join(missing)} (found: {', '.join(header)})"
        )
    repeated = [field for field in FIELDS if header.count(field) > 1]
    if repeated:
        raise ValueError(f"{path} has repeated columns: {', '.join(repeated)}")


def load(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read a file and return its valid rows and its invalid rows, both still as text."""
    return split_rows(read_table(path))


def save(path: Path, transactions: list[Transaction]) -> None:
    """Write all transactions. A temporary file first, so a crash never leaves half a file."""
    if path.exists():
        with open(path, newline="", encoding="utf-8-sig") as f:
            header = without_trailing_blanks(next(csv.reader(f), []))
        extra = [name or "(no name)" for name in header if name not in FIELDS]
        if extra:
            raise ValueError(
                f"{path} has extra columns: {', '.join(extra)}; saving would lose them"
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with open(temporary, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for t in transactions:
            row = asdict(t)
            row["amount"] = f"{t.amount:.2f}"  # always two decimals in the file
            writer.writerow(row)
    temporary.replace(path)


def write_reports(source: Path, out_dir: Path, reports: dict[str, pd.DataFrame]) -> list[Path]:
    """Write each report as <name>.csv. Never overwrites source, the transaction file."""
    targets = {out_dir / f"{name}.csv": table for name, table in reports.items()}
    for target in targets:
        if target.exists() and target.samefile(source):
            raise ValueError(
                f"{target} would overwrite the transaction file; use another --out-dir"
            )
    out_dir.mkdir(parents=True, exist_ok=True)
    for target, table in targets.items():
        table.to_csv(target, index=False, float_format="%.2f", na_rep="N/A", encoding="utf-8")
    return list(targets)
