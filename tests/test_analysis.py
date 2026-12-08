"""The pandas analysis. Expected numbers were added up by hand from the sample file."""

from pathlib import Path

import pandas as pd
import pytest

from budget_manager import analysis, storage

SAMPLE = Path(__file__).parent.parent / "data" / "sample_transactions.csv"


@pytest.fixture
def sample() -> pd.DataFrame:
    return analysis.prepare(storage.load(SAMPLE)[0])


def make(*rows: tuple) -> pd.DataFrame:
    """Rows of (date, kind, category, amount, currency), all as text."""
    table = pd.DataFrame(rows, columns=["date", "kind", "category", "amount", "currency"])
    table.insert(0, "id", [f"T{n:03d}" for n in range(1, len(rows) + 1)])
    return analysis.prepare(table)


def records(table: pd.DataFrame) -> list[tuple]:
    return list(table.itertuples(index=False, name=None))


def test_overview_keeps_currencies_apart(sample):
    result = analysis.overview(sample)
    assert list(result.columns) == ["currency", "transactions", "income", "expenses", "balance"]
    assert records(result) == [
        ("EUR", 22, 4580.0, 2650.0, 1930.0),
        ("GBP", 1, 50.0, 0.0, 50.0),
        ("USD", 2, 0.0, 80.0, -80.0),
    ]


def test_monthly_summary(sample):
    result = analysis.monthly_summary(sample)
    assert list(result.columns)[:2] == ["currency", "month"]
    assert records(result.astype({"month": str})) == [
        ("EUR", "2026-09", 8, 1500.0, 820.0, 680.0),
        ("EUR", "2026-10", 9, 1580.0, 1020.0, 560.0),
        ("EUR", "2026-11", 5, 1500.0, 810.0, 690.0),
        ("GBP", "2026-11", 1, 50.0, 0.0, 50.0),
        ("USD", "2026-10", 2, 0.0, 80.0, -80.0),
    ]


def test_same_month_of_two_years_stays_separate():
    table = make(
        ("2025-01-31", "expense", "food", "10", "EUR"),
        ("2026-01-01", "expense", "food", "20", "EUR"),
    )
    assert list(analysis.monthly_summary(table)["expenses"]) == [10.0, 20.0]


def test_ranking_is_sorted_and_uses_each_currency_as_its_own_whole(sample):
    result = analysis.category_ranking(sample)
    assert list(result.columns) == [
        "currency", "category", "spent", "total_expenses", "share_pct",
    ]  # fmt: skip
    assert records(result[result["currency"] != "GBP"]) == [
        ("EUR", "housing", 1950.0, 2650.0, 73.58),
        ("EUR", "food", 395.0, 2650.0, 14.91),
        ("EUR", "other", 140.0, 2650.0, 5.28),
        ("EUR", "entertainment", 105.0, 2650.0, 3.96),
        ("EUR", "transport", 60.0, 2650.0, 2.26),
        ("USD", "transport", 48.0, 80.0, 60.0),
        ("USD", "food", 32.0, 80.0, 40.0),
    ]


def test_currency_without_expenses_has_no_share():
    result = analysis.category_ranking(make(("2026-09-01", "income", "salary", "50", "GBP")))
    assert result.loc[0, ["spent", "total_expenses"]].tolist() == [0.0, 0.0]
    assert result[["category", "share_pct"]].isna().all(axis=None)


def test_cents_do_not_leave_float_noise():
    table = make(
        ("2026-09-01", "income", "salary", "0.30", "EUR"),
        ("2026-09-02", "expense", "food", "0.10", "EUR"),
        ("2026-09-03", "expense", "food", "0.20", "EUR"),
    )
    assert records(analysis.overview(table)) == [("EUR", 3, 0.3, 0.3, 0.0)]


def test_filter_by_month_and_category(sample):
    result = analysis.filter_rows(sample, month="2026-10", category="food")
    assert list(result["id"]) == ["T011", "T015", "T017", "T023"]


def test_filter_by_month_includes_first_and_last_day():
    table = make(
        ("2026-08-31", "expense", "food", "1", "EUR"),
        ("2026-09-01", "expense", "food", "1", "EUR"),
        ("2026-09-30", "expense", "food", "1", "EUR"),
        ("2026-10-01", "expense", "food", "1", "EUR"),
    )
    assert list(analysis.filter_rows(table, month="2026-09")["id"]) == ["T002", "T003"]


def test_filter_by_kind(sample):
    result = analysis.filter_rows(sample, kind="income")
    assert list(result["id"]) == ["T001", "T009", "T016", "T018", "T025"]
