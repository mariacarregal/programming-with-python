# Personal Budget Manager

A command-line tool to add, list, and report income/expense transactions,
with validation at every entry point and persistence to a CSV file.

## Setup

Requires Python 3.10+. No external dependencies for the app itself;
`pytest` is only needed to run the test suite.

```bash
pip install pytest
```

## Run

From the `budget-manager/` folder:

```bash
cd src
```

**Interactive menu** -- no arguments:

```bash
python -m budget_manager.cli
```

```
1. Add transaction
2. List transactions
3. Report
4. Save to file
5. Load from file
6. Quit
```

**Direct subcommands** -- for scripting, one operation per call. `--file`
is optional on every subcommand (defaults to `data/sample_transactions.csv`):

```bash
python -m budget_manager.cli --file ../data/sample_transactions.csv add \
    --id T100 --date 2026-02-10 --kind expense --category food --amount 12.40 --currency EUR

python -m budget_manager.cli --file ../data/sample_transactions.csv list

python -m budget_manager.cli --file ../data/sample_transactions.csv report
```

`add` loads the file first, adds the transaction (rejecting it if the id
already exists or any field is invalid), and saves the result back to the
same file -- `list` and `report` only read it. `--currency` is required;
it is never assumed to be EUR.

## Example

Listing and reporting on the bundled sample data (menu mode):

```
Choose an option: 5
path [data/sample_transactions.csv]:
Loaded 6 transactions from data/sample_transactions.csv
  Skipped -> Row 8: amount must be a positive, finite number, got -9.99
  Skipped -> Row 9: category must be one of ['food', 'leisure', 'other', 'rent', 'salary', 'transport'], got crypto
  Skipped -> id 'T002': id 'T002' already exists in this budget

Choose an option: 3
Transactions: 6
-- EUR --
Income:  2300.00
Expense: 715.80
Balance: 1584.20
```

`data/sample_transactions.csv` deliberately contains 3 broken rows (negative
amount, unknown category, duplicate id) to show that bad rows are reported
and skipped instead of crashing the load or silently corrupting totals.
Income/expense/balance are reported per currency, never added together.

Adding a transaction by hand (menu mode):

```
Choose an option: 1
id: T100
date (YYYY-MM-DD): 2026-02-10
kind (expense/income): expense
category: food
amount: 12.40
currency: EUR
Added: [T100] 2026-02-10 food -12.40 EUR
```

## Test

From the `budget-manager/` folder:

```bash
python -m pytest
```

18 tests: one normal case plus at least two boundary cases for each of
`models.py`, `services.py`, `validation.py`, and `storage.py` -- positive
construction, rejected negative / non-finite amount / unknown category /
invalid date, required currency, per-currency totals, duplicate-id rejection,
dirty-input cleanup, missing fields, non-numeric amounts, and a save/load
round-trip.

## Known limitations

- Single in-memory budget per CLI session: no undo (see the stretch
  challenge in the practice brief) and no concurrent access from two
  processes at once.
- The interactive menu and the subcommands both load the whole file into
  memory; there's no streaming for very large files.
