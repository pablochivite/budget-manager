"""Changing the list of transactions: add and undo. Data in, data out: no files."""

import pandas as pd

from budget_manager.models import Transaction
from budget_manager.validation import make_transaction


def from_table(valid: pd.DataFrame) -> list[Transaction]:
    """Turn the valid rows of a file into transactions."""
    return [make_transaction(row) for row in valid.to_dict("records")]


def next_id(transactions: list[Transaction]) -> str:
    """T001, T002, ... one more than the highest id so far."""
    numbers = [int(t.id[1:]) for t in transactions if t.id[1:].isdecimal()]
    return f"T{max(numbers, default=0) + 1:03d}"


def add(
    transactions: list[Transaction],
    amount: str,
    kind: str,
    category: str,
    day: str,
    currency: str = "EUR",
) -> list[Transaction]:
    """Return a new list with the new transaction at the end. Raises ValueError if invalid."""
    row = {
        "id": next_id(transactions),
        "date": day,
        "kind": kind,
        "category": category,
        "amount": amount,
        "currency": currency,
    }
    return [*transactions, make_transaction(row)]


def undo_last(transactions: list[Transaction]) -> tuple[list[Transaction], Transaction]:
    """Remove the last transaction. Raises ValueError when there is nothing to undo."""
    if not transactions:
        raise ValueError("nothing to undo: there are no transactions")
    return transactions[:-1], transactions[-1]
