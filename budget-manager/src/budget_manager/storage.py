"""Load/save transactions to a CSV file."""

import csv
import os
from pathlib import Path

from .validation import build_transaction

FIELDNAMES = ["id", "date", "kind", "category", "amount", "currency"]


def load_transactions(path):
    """Read a CSV file and return (transactions, errors), one entry per row.

    Invalid rows are skipped and reported in errors instead of crashing the
    whole load. This function does not check for duplicate ids -- that rule
    lives in Budget.add, so it is enforced exactly once, no matter whether a
    transaction came from a file or was typed at the CLI.
    """
    path = Path(path)
    transactions = []
    errors = []

    if not path.exists():
        return transactions, errors

    with path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    for row_number, row in enumerate(rows, start=2):  # row 1 is the header
        try:
            transactions.append(build_transaction(row, row_number))
        except ValueError as exc:
            errors.append(str(exc))

    return transactions, errors


def save_transactions(path, transactions):
    """Write all transactions to a CSV file, replacing its current contents.

    Writes to a temporary file next to the target first, then swaps it in
    with os.replace. If writing fails partway through, the original file is
    never touched -- the existing data on disk is protected either way.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(path.name + ".tmp")

    with tmp_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for transaction in transactions:
            writer.writerow(transaction.to_dict())

    os.replace(tmp_path, path)
