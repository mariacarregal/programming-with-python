"""pandas analysis of a transactions CSV (Practice 2).

This module never writes to the input file. It reads it into a DataFrame,
splits the rows into valid and invalid ones (using the same rules as
validation.py), and builds summary tables from the valid rows only.

Money is never added across currencies: every table is grouped by
"currency" first.
"""

from pathlib import Path

import pandas as pd

from .storage import FIELDNAMES
from .validation import build_transaction


def load_dataframe(path):
    """Read a CSV file into a DataFrame of text values.

    Raises FileNotFoundError if the file does not exist and ValueError if it
    is empty, has no data rows, or is missing any of the six columns.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if path.stat().st_size == 0:
        raise ValueError(f"{path} is empty: it has no header and no transactions.")

    # dtype=str keeps every value exactly as written in the file;
    # keep_default_na=False turns empty cells into "" instead of NaN.
    df = pd.read_csv(path, dtype=str, keep_default_na=False)

    missing = [column for column in FIELDNAMES if column not in df.columns]
    if missing:
        raise ValueError(f"{path} is missing column(s): {', '.join(missing)}")
    if len(df) == 0:
        raise ValueError(f"{path} has a header but no transactions.")
    return df


def validate_dataframe(df):
    """Split the rows into (valid, invalid) DataFrames.

    invalid keeps the original text of each bad row plus "row_number" (line
    in the CSV file) and "reason". valid has clean values: amount as a float,
    kind/category in lowercase, currency in uppercase, and a "year_month"
    column such as "2026-01".

    Duplicate ids: the first row with an id is kept, every later row with
    the same id is marked invalid (same rule as Budget.add in Practice 1).
    """
    rows = df.copy()
    rows["row_number"] = rows.index + 2  # line 1 of the file is the header
    rows["reason"] = ""

    clean_ids = rows["id"].str.strip()
    duplicated = clean_ids.duplicated(keep="first") & (clean_ids != "")

    valid_records = []
    for index in rows.index:
        row_number = rows.loc[index, "row_number"]
        raw = {}
        for field in FIELDNAMES:
            raw[field] = rows.loc[index, field]
        try:
            transaction = build_transaction(raw, row_number)
        except ValueError as exc:
            rows.loc[index, "reason"] = str(exc)
            continue
        if duplicated[index]:
            rows.loc[index, "reason"] = (
                f"Row {row_number}: duplicate id '{transaction.id}', "
                "only the first row with this id is used"
            )
            continue
        valid_records.append(transaction.to_dict())

    invalid = rows.loc[rows["reason"] != "", ["row_number"] + FIELDNAMES + ["reason"]]

    valid = pd.DataFrame(valid_records, columns=FIELDNAMES)
    valid["year_month"] = valid["date"].str[:7]  # dates are already checked as YYYY-MM-DD
    return valid, invalid.reset_index(drop=True)


def add_income_expense_columns(valid):
    """Copy of valid with an "income" and an "expense" column (0 when not that kind)."""
    data = valid.copy()
    data["income"] = 0.0
    data["expense"] = 0.0
    data.loc[data["kind"] == "income", "income"] = data["amount"]
    data.loc[data["kind"] == "expense", "expense"] = data["amount"]
    return data


def overview(valid):
    """One row per currency: transactions, total_income, total_expenses, balance."""
    data = add_income_expense_columns(valid)
    table = data.groupby("currency", as_index=False).agg(
        transactions=("id", "count"),
        total_income=("income", "sum"),
        total_expenses=("expense", "sum"),
    )
    table["balance"] = table["total_income"] - table["total_expenses"]
    return table.round(2)


def monthly_summary(valid):
    """One row per currency and year-month: income, expenses, balance."""
    data = add_income_expense_columns(valid)
    table = data.groupby(["currency", "year_month"], as_index=False).agg(
        income=("income", "sum"),
        expenses=("expense", "sum"),
    )
    table["balance"] = table["income"] - table["expenses"]
    table = table.sort_values(["currency", "year_month"]).reset_index(drop=True)
    return table.round(2)


def percentage(part, total):
    """part / total * 100 rounded to 2 decimals, or "N/A" when total is 0."""
    if total == 0:
        return "N/A"
    return round(100 * part / total, 2)


def category_ranking(valid):
    """Expenses per currency and category, highest first, with each share.

    percent_of_expenses = total_spent / total_expenses_in_currency * 100.
    The denominator is shown in the "total_expenses_in_currency" column.
    A currency with no expenses gets one row with category "(no expenses)"
    and "N/A" as its percentage instead of dividing by zero.
    """
    expenses = valid.loc[valid["kind"] == "expense"]
    table = expenses.groupby(["currency", "category"], as_index=False).agg(
        total_spent=("amount", "sum"),
    )
    table["total_expenses_in_currency"] = table.groupby("currency")["total_spent"].transform("sum")

    shares = []
    for index in table.index:
        shares.append(
            percentage(table.loc[index, "total_spent"], table.loc[index, "total_expenses_in_currency"])
        )
    table["percent_of_expenses"] = shares

    # Currencies that only have income: their total expenses are 0, so N/A.
    no_expenses = [c for c in sorted(set(valid["currency"])) if c not in list(table["currency"])]
    if no_expenses:
        extra = pd.DataFrame({
            "currency": no_expenses,
            "category": ["(no expenses)"] * len(no_expenses),
            "total_spent": [0.0] * len(no_expenses),
            "total_expenses_in_currency": [0.0] * len(no_expenses),
            "percent_of_expenses": ["N/A"] * len(no_expenses),
        })
        table = pd.concat([table, extra], ignore_index=True)

    table = table.sort_values(["currency", "total_spent", "category"], ascending=[True, False, True])
    table = table.reset_index(drop=True)
    table["total_spent"] = table["total_spent"].round(2)
    table["total_expenses_in_currency"] = table["total_expenses_in_currency"].round(2)
    return table


def filter_transactions(valid, month=None, category=None):
    """Valid rows for one year-month ("2026-01") and/or one category."""
    selected = valid
    if month:
        if len(month) != 7 or month[4] != "-":
            raise ValueError(f"month must look like YYYY-MM, got {month}")
        selected = selected.loc[selected["year_month"] == month]
    if category:
        selected = selected.loc[selected["category"] == category.strip().lower()]
    return selected.reset_index(drop=True)


def export_reports(valid, input_path, out_dir):
    """Write monthly_summary.csv and category_ranking.csv into out_dir.

    Refuses to write over the input transactions file. Returns the two paths.
    """
    out_dir = Path(out_dir)
    monthly_path = out_dir / "monthly_summary.csv"
    ranking_path = out_dir / "category_ranking.csv"

    input_file = Path(input_path).resolve()
    for target in (monthly_path, ranking_path):
        if target.resolve() == input_file:
            raise ValueError(f"Refusing to overwrite the input file {input_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    monthly_summary(valid).to_csv(monthly_path, index=False)
    category_ranking(valid).to_csv(ranking_path, index=False)
    return monthly_path, ranking_path
