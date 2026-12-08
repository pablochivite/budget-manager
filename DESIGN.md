# Design rationale

**Cleaning decision: duplicate ids.** When several rows share an id, all of them are left
out of the analysis and reported with their row numbers. Keeping the first would let the
order of the file decide, and keeping them all could count one payment twice. The cost is
that a real expense is missing from the totals until the file is corrected, so the warning
names every row involved.

**Architectural choice: one set of rules, with pandas around it.** `validation.py` checks a
typed transaction (`add`) and every row of a file with the same functions, so the two paths
cannot disagree. pandas reads the file, finds duplicates and does all the calculations. The
cost is that rows are checked one by one, which is slower than column operations but
irrelevant for a personal budget.

| Module | Job |
|---|---|
| `storage.py` | read and write CSV files |
| `validation.py` | decide which rows are valid, and why not |
| `analysis.py` | calculate with DataFrames |
| `services.py` | add and undo |
| `cli.py` | read arguments and print |

The other decisions and their trade-offs are in [DECISIONS.md](DECISIONS.md).
