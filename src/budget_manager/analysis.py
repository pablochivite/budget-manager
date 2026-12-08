"""The pandas analysis. DataFrame in, DataFrame out: no files and no printing.

Every calculation groups by currency first, so two currencies are never added together.
"""

import pandas as pd


def prepare(valid: pd.DataFrame) -> pd.DataFrame:
    """Give valid text rows real types, and add the year-month of each date."""
    dates = pd.to_datetime(valid["date"], format="%Y-%m-%d")
    return valid.assign(
        date=dates,
        month=dates.dt.to_period("M"),  # 2025-01 and 2026-01 stay different
        amount=valid["amount"].astype(float),
    )


def filter_rows(
    table: pd.DataFrame,
    month: str | None = None,
    category: str | None = None,
    kind: str | None = None,
) -> pd.DataFrame:
    """Only the rows that match every filter given."""
    keep = pd.Series(True, index=table.index)
    if month is not None:
        keep &= table["month"] == pd.Period(month, "M")
    if category is not None:
        keep &= table["category"] == category
    if kind is not None:
        keep &= table["kind"] == kind
    return table[keep]


def totals(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Number of transactions, income, expenses and balance for each group."""
    result = (
        table.assign(
            income=table["amount"].where(table["kind"] == "income", 0.0),
            expenses=table["amount"].where(table["kind"] == "expense", 0.0),
        )
        .groupby(keys, as_index=False)
        .agg(transactions=("id", "size"), income=("income", "sum"), expenses=("expenses", "sum"))
        .round({"income": 2, "expenses": 2})
    )
    result["balance"] = (result["income"] - result["expenses"]).round(2)
    return result


def overview(table: pd.DataFrame) -> pd.DataFrame:
    """One row per currency."""
    return totals(table, ["currency"])


def monthly_summary(table: pd.DataFrame) -> pd.DataFrame:
    """One row per currency and year-month."""
    return totals(table, ["currency", "month"])


def category_ranking(table: pd.DataFrame) -> pd.DataFrame:
    """Spending per category, highest first, and its share of that currency's expenses.

    share_pct = 100 * spent / total_expenses. A currency with no expenses keeps one row
    with no category and no share (shown as N/A), so nothing is divided by zero.
    """
    spent = (
        table[table["kind"] == "expense"]
        .groupby(["currency", "category"], as_index=False)
        .agg(spent=("amount", "sum"))
    )
    whole = overview(table)[["currency", "expenses"]].rename(columns={"expenses": "total_expenses"})
    ranking = whole.merge(spent, on="currency", how="left").fillna({"spent": 0.0})
    denominator = ranking["total_expenses"].where(ranking["total_expenses"] > 0)
    ranking["share_pct"] = 100 * ranking["spent"] / denominator
    return (
        ranking[["currency", "category", "spent", "total_expenses", "share_pct"]]
        .round(2)
        .sort_values(["currency", "spent", "category"], ascending=[True, False, True])
        .reset_index(drop=True)
    )
