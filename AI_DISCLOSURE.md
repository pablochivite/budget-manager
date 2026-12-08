# AI disclosure

Tool: Claude (Anthropic), through Claude Code, in both releases.

## Release 2

**What the AI generated or modified**
- Code: analysis.py (new), validation.py, storage.py, services.py, cli.py and models.py.
- Tests: test_quality.py, test_analysis.py and test_cli.py (new), and test_budget.py.
- Sample data, the exported examples, README.md, DESIGN.md, DECISIONS.md and this file.

**Why I used it:** to extend Release 1 with pandas while understanding each step and
recording the decisions and their trade-offs.

**What I decided:** how to treat duplicate ids. I compared three options and chose to leave
out every row that shares an id. The AI made the other decisions in DECISIONS.md.

**What I personally wrote or changed:** I did not write the code. I chose how to treat
duplicates and went through practically all the functions.

### Two examples of AI output that I checked
1. Category share with a filter
   - Input: `uv run budget --file data/sample_transactions.csv summary --month 2026-10 --category food`
   - Expected, by hand: EUR food is 72.30 + 57.70 + 44.00 = 174.00; October EUR expenses
     are 1020.00; 100 * 174 / 1020 = 17.06%
   - Actual: EUR food, spent 174.00, total_expenses 1020.00, share_pct 17.06
   - Correction: none needed, it matched
2. Duplicate id
   - Input: `uv run budget --file data/sample_invalid.csv summary`
   - Expected: rows 3 and 4 (both T002) are reported and neither the 10.00 nor the 20.00
     is counted, so EUR expenses are 5.00
   - Actual: rows 3 and 4 reported as duplicate id 'T002' and skipped; EUR expenses 5.00
   - Correction: none needed, it matched

### How it works, in my own words
- Monthly grouping: income and expenses are added up by currency and by month. The month
  includes the year, because otherwise the same month of different years would be added
  together, and that would be wrong.
- Category percentage: it is divided by the expenses. What must be greater than 0 is each
  amount: both income and expenses are written as positive numbers, and the kind says
  whether the cash comes in or goes out. If the expenses are 0, the percentage is N/A.
- Invalid rows: `split_rows` separates the valid rows from the invalid ones, which get a
  column with the reason. For duplicates, it takes the rows that have an id and whose id is
  repeated in another row, and puts them in `repeated` with their reason.

## Release 1

What the AI produced:
- A step-by-step plan for the practice, based on the professor's brief.
- The code in models.py, validation.py, services.py, storage.py and cli.py,
  plus the sample data and the tests. I typed or pasted each file myself, ran
  every command and compared the output with what I expected.
- After a review, two fixes: amounts such as "inf" and "nan" are now rejected,
  and add/undo no longer rewrite a file that has invalid rows (which used to
  delete those rows). It also wrote the tests for both fixes.
- The paragraph in DESIGN.md, which I read and checked against the code.

Why I used it: I had never built a layered, tested project before and wanted
to see how one fits together.

What I checked and can explain:
- Validation lives in one place: make_transaction checks both typed input and
  CSV rows, so the two paths can never apply different rules.
- Unknown categories, kinds and currencies are rejected, not guessed, and each
  error says which row and field failed.
- Undo saves the file straight away, so after a crash and reload the file still
  matches what the program showed.
