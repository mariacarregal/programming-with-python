"""Command-line interaction: interactive menu and direct subcommands.

This module only asks for input and prints output. It never calculates
totals itself (that's services.py) and never touches files directly
(that's storage.py) -- it just calls into those two.
"""

import argparse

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
        "currency": ask("currency [EUR]: ") or "EUR",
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
    add_parser.add_argument("--currency", default="EUR")

    subparsers.add_parser("list", help="List all transactions in --file")
    subparsers.add_parser("report", help="Show a per-currency income/expense report for --file")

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
    else:
        run_menu()


if __name__ == "__main__":
    main()
