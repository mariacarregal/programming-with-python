"""Command-line interaction: interactive menu and direct subcommands.

This module only asks for input and prints output. It never calculates
totals itself (that's services.py) and never touches files directly
(that's storage.py) -- it just calls into those two.
"""

import argparse
import sys

from . import analysis
from .services import Budget
from .storage import load_transactions, save_transactions
from .validation import build_transaction

DATA_FILE = "data/sample_transactions.csv"

MENU = """
1. Add transaction
2. List transactions
3. Report
4. Save to file
5. Load from file
6. Quit
"""


def ask(prompt):
    return input(prompt).strip()


def load_into_budget(budget, path):
    """Load a CSV file's rows into an existing Budget.

    Reports (without raising) any row that fails validation, and any row
    whose id duplicates one already in the budget -- loading into a budget
    that already has data never silently overwrites or duplicates it.
    """
    transactions, errors = load_transactions(path)
    loaded = 0
    for transaction in transactions:
        try:
            budget.add(transaction)
            loaded += 1
        except ValueError as exc:
            errors.append(f"id '{transaction.id}': {exc}")
    return loaded, errors


def add_transaction(budget, row):
    try:
        transaction = build_transaction(row)
        budget.add(transaction)
    except ValueError as exc:
        print(f"Could not add transaction: {exc}")
        return None
    print("Added:", transaction.describe())
    return transaction


def list_transactions(budget):
    if budget.count() == 0:
        print("No transactions yet.")
        return
    for transaction in budget.all():
        print(transaction.describe())


def show_report(budget):
    print(f"Transactions: {budget.count()}")
    income = budget.total_income()
    expense = budget.total_expense()
    balance = budget.balance()

    currencies = sorted(set(income) | set(expense))
    if not currencies:
        print("No transactions yet.")
        return

    for currency in currencies:
        print(f"-- {currency} --")
        print(f"Income:  {income.get(currency, 0):.2f}")
        print(f"Expense: {expense.get(currency, 0):.2f}")
        print(f"Balance: {balance.get(currency, 0):.2f}")


# --- Interactive menu mode --------------------------------------------------


def add_transaction_interactive(budget):
    row = {
        "id": ask("id: "),
        "date": ask("date (YYYY-MM-DD): "),
        "kind": ask("kind (expense/income): "),
        "category": ask("category: "),
        "amount": ask("amount: "),
        "currency": ask("currency: "),
    }
    add_transaction(budget, row)


def save_to_file(budget):
    path = ask(f"path [{DATA_FILE}]: ") or DATA_FILE
    save_transactions(path, budget.all())
    print(f"Saved {budget.count()} transactions to {path}")


def load_from_file(budget):
    path = ask(f"path [{DATA_FILE}]: ") or DATA_FILE
    loaded, errors = load_into_budget(budget, path)
    print(f"Loaded {loaded} transactions from {path}")
    for error in errors:
        print("  Skipped ->", error)


def run_menu():
    budget = Budget()
    print("Personal Budget Manager")

    while True:
        print(MENU)
        choice = ask("Choose an option: ")

        if choice == "1":
            add_transaction_interactive(budget)
        elif choice == "2":
            list_transactions(budget)
        elif choice == "3":
            show_report(budget)
        elif choice == "4":
            save_to_file(budget)
        elif choice == "5":
            load_from_file(budget)
        elif choice == "6":
            break
        else:
            print(f"Unknown option: {choice}")


# --- Direct subcommands (python -m budget_manager.cli <command> ...) -------


def run_add(args):
    budget = Budget()
    _, errors = load_into_budget(budget, args.file)
    for error in errors:
        print("  Skipped ->", error)

    row = {
        "id": args.id,
        "date": args.date,
        "kind": args.kind,
        "category": args.category,
        "amount": args.amount,
        "currency": args.currency,
    }
    transaction = add_transaction(budget, row)
    if transaction is None:
        return
    save_transactions(args.file, budget.all())


def run_list(args):
    budget = Budget()
    _, errors = load_into_budget(budget, args.file)
    list_transactions(budget)
    for error in errors:
        print("  Skipped ->", error)


def run_report(args):
    budget = Budget()
    _, errors = load_into_budget(budget, args.file)
    show_report(budget)
    for error in errors:
        print("  Skipped ->", error)


# --- Practice 2: pandas analysis subcommands ---------------------------------


def load_valid_rows(path):
    """Read and validate a CSV with pandas; print the invalid rows and why.

    Exits with a clear message if the file is missing, empty or has the
    wrong columns. The input file is only read, never changed.
    """
    try:
        df = analysis.load_dataframe(path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}")
        sys.exit(1)

    valid, invalid = analysis.validate_dataframe(df)
    print(f"Read {len(df)} rows from {path}: {len(valid)} valid, {len(invalid)} invalid.")
    if len(invalid) > 0:
        print("Invalid rows (ignored in the analysis, left unchanged in the file):")
        for reason in invalid["reason"]:
            print("  -", reason)
    if len(valid) == 0:
        print("Error: there are no valid transactions to analyse.")
        sys.exit(1)
    return valid


def print_table(title, table):
    print()
    print(f"== {title} ==")
    print(table.to_string(index=False))


def run_analyze(args):
    valid = load_valid_rows(args.input)
    print_table("Overview (per currency)", analysis.overview(valid))
    print_table("Monthly summary", analysis.monthly_summary(valid))
    print_table(
        "Expense ranking by category (percent of total expenses in the same currency)",
        analysis.category_ranking(valid),
    )


def run_filter(args):
    valid = load_valid_rows(args.input)
    try:
        selected = analysis.filter_transactions(valid, month=args.month, category=args.category)
    except ValueError as exc:
        print(f"Error: {exc}")
        sys.exit(1)
    if len(selected) == 0:
        print("No valid transactions match this filter.")
        return
    print_table("Filtered transactions", selected)
    print_table("Totals for the filtered transactions (per currency)", analysis.overview(selected))


def run_export(args):
    valid = load_valid_rows(args.input)
    try:
        monthly_path, ranking_path = analysis.export_reports(valid, args.input, args.out_dir)
    except ValueError as exc:
        print(f"Error: {exc}")
        sys.exit(1)
    print(f"Wrote {monthly_path}")
    print(f"Wrote {ranking_path}")


def build_parser():
    parser = argparse.ArgumentParser(description="Personal Budget Manager")
    parser.add_argument("--file", default=DATA_FILE, help=f"CSV file to use (default: {DATA_FILE})")

    subparsers = parser.add_subparsers(dest="command")

    add_parser = subparsers.add_parser("add", help="Add a transaction and save it to --file")
    add_parser.add_argument("--id", required=True)
    add_parser.add_argument("--date", required=True)
    add_parser.add_argument("--kind", required=True)
    add_parser.add_argument("--category", required=True)
    add_parser.add_argument("--amount", required=True)
    add_parser.add_argument("--currency", required=True)

    subparsers.add_parser("list", help="List all transactions in --file")
    subparsers.add_parser("report", help="Show a per-currency income/expense report for --file")

    analyze_parser = subparsers.add_parser("analyze", help="pandas analysis of a CSV file")
    analyze_parser.add_argument("input", help="CSV file to analyse (only read, never changed)")

    filter_parser = subparsers.add_parser("filter", help="Show valid transactions for a month and/or category")
    filter_parser.add_argument("input", help="CSV file to read")
    filter_parser.add_argument("--month", help="year-month, e.g. 2026-02")
    filter_parser.add_argument("--category", help="e.g. food")

    export_parser = subparsers.add_parser("export", help="Export monthly summary and category ranking as CSV")
    export_parser.add_argument("input", help="CSV file to read")
    export_parser.add_argument("--out-dir", default="reports", help="folder for the reports (default: reports)")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "add":
        run_add(args)
    elif args.command == "list":
        run_list(args)
    elif args.command == "report":
        run_report(args)
    elif args.command == "analyze":
        run_analyze(args)
    elif args.command == "filter":
        run_filter(args)
    elif args.command == "export":
        run_export(args)
    else:
        run_menu()


if __name__ == "__main__":
    main()
