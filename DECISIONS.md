# Decision log, Release 2

Decision 1 was made by Pablo after comparing the options. Claude made the others while
building the program.

| # | Decision | Alternative | Why | Cost |
|---|---|---|---|---|
| 1 | Leave out every row that shares an id | Keep the first, or keep all with a warning | Nothing says which row is right | Real money can be missing until the file is fixed |
| 2 | Reuse the Release 1 checks on each row | Rewrite the rules as pandas masks | One set of rules for typed input and files | Slower on very large files |
| 3 | Read everything as text, then validate | Let pandas guess the types | pandas would turn 007 into 7 and the text NA into a missing value | Types are converted in a second step |
| 4 | Read the header as a row, with spare columns | Default `read_csv` | An unquoted 12,50 in the first row shifts every column with no error | Less obvious code; at most 20 columns |
| 5 | Group by currency in every calculation | Convert to EUR | Conversion needs a rate for each date, which the data does not have | No single total |
| 6 | Group by year-month (`to_period("M")`) | Month number | January 2025 and January 2026 must not be added | None here |
| 7 | With a category filter, divide by all expenses of the period | Divide by the filtered rows | The second option always gives 100% | The denominator differs from the filtered overview, so it is printed |
| 8 | Extend `summary` and `list` | Add a separate `analyze` command | Two commands could show different totals for one file | Release 1 `summary` output changed |
| 9 | Store a missing share as NaN and show N/A | Show 0% | 0% would mean there were expenses, but none in that category | One row without a category for that currency |
| 10 | Refuse an export that would replace the transaction file | Rename the report | The user should know where the file went | The user must choose another folder |
