# Personal Budget Manager (Release 2)

A command-line budget manager. It records income and expenses in a CSV file, checks
every row, and uses pandas to summarise the valid ones per currency, month and category.

Reviewed version: commit `PENDING`

## Setup
Needs uv (https://docs.astral.sh/uv/). It installs Python 3.14 and pandas.

    git clone https://github.com/pablochivite/budget-manager.git
    cd budget-manager
    uv sync

## Analyse a file
`--file` goes before the command. Without it, the file is data/transactions.csv.

    uv run budget --file data/sample_transactions.csv summary

## Filter
By year-month, by category, or both:

    uv run budget --file data/sample_transactions.csv list --month 2026-10 --category food
    uv run budget --file data/sample_transactions.csv summary --month 2026-10
    uv run budget --file data/sample_transactions.csv summary --month 2026-10 --category food

## Export
Writes monthly_summary.csv and category_ranking.csv. The result for the sample file is in
[reports/](reports/). Exporting again replaces those two reports, but never the
transaction file: the command stops if a report would overwrite it.

    uv run budget --file data/sample_transactions.csv export --out-dir reports

## Record transactions

    uv run budget add 1500 --kind income --category salary --date 2026-09-01
    uv run budget add 18.50 --category food --date 2026-09-04 --currency USD
    uv run budget undo

## Example

    $ uv run budget --file data/sample_transactions.csv summary --month 2026-10 --category food
    25 valid transactions, 0 invalid rows left out

    Overview
    currency  transactions  income  expenses  balance
         EUR             3    0.00    174.00  -174.00
         USD             1    0.00     32.00   -32.00

    Monthly summary
    currency   month  transactions  income  expenses  balance
         EUR 2026-10             3    0.00    174.00  -174.00
         USD 2026-10             1    0.00     32.00   -32.00

    Expense ranking
    currency category  spent  total_expenses  share_pct
         EUR     food 174.00         1020.00      17.06
         USD     food  32.00           80.00      40.00
    share_pct = 100 * spent / total_expenses, where total_expenses is every expense
    in the same currency (2026-10, all categories).

The denominator is every expense in that currency and period, even when one category is
selected. If a currency has no expenses, the share is N/A.

## Validation rules

| Column | Rule |
|---|---|
| id | not empty, no spaces, unique in the file (compared exactly) |
| date | a real day written as YYYY-MM-DD |
| kind | expense, income |
| category | food, transport, entertainment, housing, salary, other |
| amount | plain digits, greater than 0, at most 2 decimals, decimal point |
| currency | EUR, USD, GBP |

Files are comma-separated UTF-8. Other columns are ignored when reading.

- **Invalid row:** reported with its row number and every reason, left out of the
  analysis, and never changed in the file.
- **Duplicate id:** every row with that id is left out, because nothing says which is right.
- **Missing column, missing file or no valid transactions:** a message and exit code 2.
- **add and undo** refuse to write to a file with invalid rows or extra columns, because
  saving would lose that data.

To see the messages:

    uv run budget --file data/sample_invalid.csv summary

## Test

    uv run pytest -v

## Interpretation of the sample data
- Housing is the largest expense: 1950.00 of 2650.00 EUR, or 73.58% of EUR expenses.
- October has the highest EUR spending, 1020.00, against 820.00 in September (+200.00,
  +24.39%). A single 140.00 payment in "other" is the largest part of that increase.
- Limitation: the data is invented and covers three months, so it shows how the program
  works but says nothing about real habits or yearly patterns.

## Known limitations
- Currencies are never converted, so there is no combined total.
- Months without transactions do not appear in the monthly summary.
- Amounts are floats, rounded to 2 decimals after adding; a real money app would use
  Decimal. Rounded shares can add up to 99.99 or 100.01.
- Categories and currencies are fixed lists in models.py.
- Undo removes only the last transaction. There is no redo and no editing.
