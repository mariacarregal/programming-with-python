# Personal Budget Manager

A command-line tool to add, list, and report income/expense transactions
(Practice 1), extended with a pandas analysis of a transactions CSV
(Practice 2): data-quality checks, overview, monthly summary, category
ranking with percentages, filters and CSV export. Every total is calculated
separately for each currency.

**Reviewed version (commit ID):** `<COMMIT_ID>` <!-- fill in after the final commit -->

## Setup

Requires Python 3.13 and [uv](https://docs.astral.sh/uv/). From the
repository root (the folder with `pyproject.toml`):

```bash
uv sync          # installs pandas, and pytest for the tests
```

Without uv: `pip install pandas pytest`.

## Run

Commands are run from `budget-manager/src`:

```bash
cd budget-manager/src
```

### Practice 2: analysis commands (pandas)

```bash
uv run python -m budget_manager.cli analyze ../data/sample_transactions.csv
uv run python -m budget_manager.cli analyze ../data/invalid_transactions.csv
uv run python -m budget_manager.cli filter ../data/sample_transactions.csv --month 2026-02 --category food
uv run python -m budget_manager.cli export ../data/sample_transactions.csv --out-dir ../reports
```

- `analyze FILE` checks the data and prints the overview, the monthly
  summary and the expense ranking with percentages.
- `filter FILE [--month YYYY-MM] [--category NAME]` shows the valid
  transactions for a year-month and/or category, and their totals.
- `export FILE [--out-dir DIR]` writes `monthly_summary.csv` and
  `category_ranking.csv` into `DIR` (default `reports`). It refuses to write
  over the input file. Exported examples are in `reports/`.

The input file is only read, never changed or cleaned.

### Practice 1: interactive menu and subcommands

```bash
uv run python -m budget_manager.cli                     # interactive menu
uv run python -m budget_manager.cli --file ../data/sample_transactions.csv add \
    --id T100 --date 2026-02-10 --kind expense --category food --amount 12.40 --currency EUR
uv run python -m budget_manager.cli --file ../data/sample_transactions.csv list
uv run python -m budget_manager.cli --file ../data/sample_transactions.csv report
```

`add` loads the file first, adds the transaction (rejecting it if the id
already exists or any field is invalid), and saves the result back to the
same file -- `list` and `report` only read it. `--currency` is required;
it is never assumed to be EUR.

## Validation rules

| Column | Rule |
|--------|------|
| all six | the header must contain `id, date, kind, category, amount, currency`, otherwise a clear error lists the missing ones |
| `id` | required; duplicates: the **first** row with an id is used, later rows with the same id are reported as invalid |
| `date` | a real calendar date written `YYYY-MM-DD` (`2026-02-30` and `20260115` are invalid) |
| `kind` | `income` or `expense` |
| `category` | `food`, `transport`, `rent`, `salary`, `leisure`, `other` |
| `amount` | a number, strictly positive and finite (`-12`, `0`, `abc`, `inf`, `nan` are invalid) |
| `currency` | required, one of `EUR`, `USD`, `GBP`; never filled in when it is missing |

Whitespace is stripped and letter case is normalised (`Food` -> `food`,
`eur` -> `EUR`); nothing else is corrected. A missing file, an empty file,
or a file with only a header gives a clear error message.

## Examples (real output)

```
$ uv run python -m budget_manager.cli analyze ../data/sample_transactions.csv
Read 24 rows from ../data/sample_transactions.csv: 24 valid, 0 invalid.

== Overview (per currency) ==
currency  transactions  total_income  total_expenses  balance
     EUR            20        6150.0          2708.0   3442.0
     USD             4         300.0           165.0    135.0

== Monthly summary ==
currency year_month  income  expenses  balance
     EUR    2026-01  2150.0     890.0   1260.0
     EUR    2026-02  2000.0     960.0   1040.0
     EUR    2026-03  2000.0     858.0   1142.0
     USD    2026-02   300.0      30.0    270.0
     USD    2026-03     0.0     135.0   -135.0

== Expense ranking by category (percent of total expenses in the same currency) ==
currency  category  total_spent  total_expenses_in_currency  percent_of_expenses
     EUR      rent       2100.0                      2708.0                77.55
     EUR      food        320.0                      2708.0                11.82
     EUR   leisure        195.0                      2708.0                 7.20
     EUR transport         73.0                      2708.0                 2.70
     EUR     other         20.0                      2708.0                 0.74
     USD   leisure        120.0                       165.0                72.73
     USD      food         30.0                       165.0                18.18
     USD transport         15.0                       165.0                 9.09
```

The percentage denominator is `total_expenses_in_currency`: the total
expenses of the same currency. A currency with no expenses shows one row
`(no expenses)` with `N/A` instead of dividing by zero.

```
$ uv run python -m budget_manager.cli analyze ../data/invalid_transactions.csv
Read 12 rows from ../data/invalid_transactions.csv: 2 valid, 10 invalid.
Invalid rows (ignored in the analysis, left unchanged in the file):
  - Row 4: duplicate id 'T002', only the first row with this id is used
  - Row 5: date must be a real calendar date (YYYY-MM-DD), got 2026-02-30
  - Row 6: amount must be a positive, finite number, got -12.0
  - Row 7: amount must be a number, got abc.
  - Row 8: amount must be a positive, finite number, got inf
  - Row 9: missing required field 'currency'.
  - Row 10: category must be one of ['food', 'leisure', 'other', 'rent', 'salary', 'transport'], got crypto
  - Row 11: kind must be one of ['expense', 'income'], got refund
  - Row 12: currency must be one of ['EUR', 'GBP', 'USD'], got XYZ
  - Row 13: missing required field 'id'.
...
```

```
$ uv run python -m budget_manager.cli filter ../data/sample_transactions.csv --month 2026-02 --category food
Read 24 rows from ../data/sample_transactions.csv: 24 valid, 0 invalid.

== Filtered transactions ==
  id       date    kind category  amount currency year_month
T010 2026-02-07 expense     food    80.0      EUR    2026-02
T013 2026-02-21 expense     food    40.0      EUR    2026-02
T022 2026-02-12 expense     food    30.0      USD    2026-02

== Totals for the filtered transactions (per currency) ==
currency  transactions  total_income  total_expenses  balance
     EUR             2           0.0           120.0   -120.0
     USD             1           0.0            30.0    -30.0
```

```
$ uv run python -m budget_manager.cli export ../data/sample_transactions.csv --out-dir ../reports
Read 24 rows from ../data/sample_transactions.csv: 24 valid, 0 invalid.
Wrote ../reports/monthly_summary.csv
Wrote ../reports/category_ranking.csv

$ uv run python -m budget_manager.cli analyze ../data/nope.csv
Error: File not found: ../data/nope.csv
```

## Sample data

- `data/sample_transactions.csv`: 24 valid transactions, January-March 2026,
  income and expenses, 6 categories, in EUR (20) and USD (4).
- `data/invalid_transactions.csv`: 2 valid rows plus 10 invalid ones
  (duplicate id, impossible date, negative / non-numeric / infinite amount,
  missing currency, unknown category, kind and currency, missing id).

## Test

From the `budget-manager/` folder:

```bash
uv run pytest
```

30 tests. `tests/test_analysis.py` (11 tests) covers the Practice 2 analysis
with expected values worked out by hand from the sample: a normal overview,
monthly summary and ranking, a filter, boundary cases (no match, zero
expenses -> `N/A`, missing/empty/header-only file, missing column), invalid
data, the original file staying unchanged, and an export/read-back check.
The other files cover the Practice 1 rules (models, validation, storage,
services).

## Interpretation

See [INTERPRETATION.md](INTERPRETATION.md).

## Known limitations

- Currencies are only reported separately; there are no exchange rates, so
  there is no single combined balance.
- The allowed categories and currencies are fixed lists in `models.py`.
- Duplicate ids: the first row wins; the program cannot tell which of two
  rows with the same id is the correct one.
- Single in-memory budget per menu session: no undo and no concurrent
  access from two processes at once.
- The whole file is loaded into memory; there's no streaming for very large files.
