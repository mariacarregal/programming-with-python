"""Tests for the pandas analysis (Practice 2).

Expected numbers were worked out by hand from data/sample_transactions.csv:
EUR income 2000+150+2000+2000 = 6150, EUR expenses 890 (Jan) + 960 (Feb)
+ 858 (Mar) = 2708; USD income 300, USD expenses 30+120+15 = 165.
"""

from pathlib import Path

import pandas as pd

from budget_manager import analysis

DATA = Path(__file__).resolve().parent.parent / "data"
SAMPLE = DATA / "sample_transactions.csv"
INVALID = DATA / "invalid_transactions.csv"
HEADER = "id,date,kind,category,amount,currency\n"


def load_valid(path):
    valid, _ = analysis.validate_dataframe(analysis.load_dataframe(path))
    return valid


def test_overview_of_sample_is_per_currency():
    """Normal case: totals per currency, EUR and USD never added together."""
    table = analysis.overview(load_valid(SAMPLE))

    assert list(table["currency"]) == ["EUR", "USD"]
    assert list(table["transactions"]) == [20, 4]
    assert list(table["total_income"]) == [6150.0, 300.0]
    assert list(table["total_expenses"]) == [2708.0, 165.0]
    assert list(table["balance"]) == [3442.0, 135.0]


def test_monthly_summary_of_sample():
    """Normal case: one row per currency and year-month."""
    table = analysis.monthly_summary(load_valid(SAMPLE))

    assert list(table["currency"]) == ["EUR", "EUR", "EUR", "USD", "USD"]
    assert list(table["year_month"]) == ["2026-01", "2026-02", "2026-03", "2026-02", "2026-03"]
    assert list(table["income"]) == [2150.0, 2000.0, 2000.0, 300.0, 0.0]
    assert list(table["expenses"]) == [890.0, 960.0, 858.0, 30.0, 135.0]
    assert list(table["balance"]) == [1260.0, 1040.0, 1142.0, 270.0, -135.0]


def test_category_ranking_and_percentages_of_sample():
    """Normal case: highest spending first; share uses the same currency's total."""
    table = analysis.category_ranking(load_valid(SAMPLE))
    eur = table.loc[table["currency"] == "EUR"]
    usd = table.loc[table["currency"] == "USD"]

    assert list(eur["category"]) == ["rent", "food", "leisure", "transport", "other"]
    assert list(eur["total_spent"]) == [2100.0, 320.0, 195.0, 73.0, 20.0]
    assert list(eur["total_expenses_in_currency"]) == [2708.0] * 5
    assert list(eur["percent_of_expenses"]) == [77.55, 11.82, 7.2, 2.7, 0.74]
    assert list(usd["category"]) == ["leisure", "food", "transport"]
    assert list(usd["percent_of_expenses"]) == [72.73, 18.18, 9.09]


def test_filter_by_month_and_category():
    """Filter: February food expenses only (EUR 80 + 40, USD 30)."""
    selected = analysis.filter_transactions(load_valid(SAMPLE), month="2026-02", category="Food")

    assert list(selected["id"]) == ["T010", "T013", "T022"]
    totals = analysis.overview(selected)
    assert list(totals["total_expenses"]) == [120.0, 30.0]


def test_filter_with_no_match_returns_empty_table():
    """Boundary: a month that has no transactions gives zero rows, not an error."""
    selected = analysis.filter_transactions(load_valid(SAMPLE), month="2025-12")
    assert len(selected) == 0


def test_percentage_is_na_when_total_expenses_are_zero(tmp_path):
    """Boundary: a currency with only income shows N/A instead of dividing by 0."""
    path = tmp_path / "only_income.csv"
    path.write_text(HEADER + "T1,2026-01-01,income,salary,100,GBP\n", encoding="utf-8")

    table = analysis.category_ranking(load_valid(path))

    assert analysis.percentage(10, 0) == "N/A"
    assert list(table["currency"]) == ["GBP"]
    assert list(table["total_expenses_in_currency"]) == [0.0]
    assert list(table["percent_of_expenses"]) == ["N/A"]


def test_invalid_rows_are_reported_with_reason():
    """Invalid data: each bad row is kept aside with a clear reason."""
    valid, invalid = analysis.validate_dataframe(analysis.load_dataframe(INVALID))

    assert list(valid["id"]) == ["T001", "T002"]
    assert list(invalid["row_number"]) == [4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
    reasons = list(invalid["reason"])
    assert reasons[0] == "Row 4: duplicate id 'T002', only the first row with this id is used"
    assert reasons[1] == "Row 5: date must be a real calendar date (YYYY-MM-DD), got 2026-02-30"
    assert reasons[2] == "Row 6: amount must be a positive, finite number, got -12.0"
    assert reasons[4] == "Row 8: amount must be a positive, finite number, got inf"
    assert reasons[5] == "Row 9: missing required field 'currency'."
    assert reasons[8] == "Row 12: currency must be one of ['EUR', 'GBP', 'USD'], got XYZ"
    # the invalid rows keep their original text, e.g. the bad amount
    assert invalid.loc[2, "amount"] == "-12"


def test_loading_does_not_change_the_original_file():
    """Safe handling: reading and validating never edits the input file."""
    before = INVALID.read_text(encoding="utf-8")
    analysis.validate_dataframe(analysis.load_dataframe(INVALID))
    assert INVALID.read_text(encoding="utf-8") == before


def test_missing_file_empty_file_and_missing_columns(tmp_path):
    """Boundary: clear errors instead of a crash."""
    errors = []
    empty = tmp_path / "empty.csv"
    empty.write_text("", encoding="utf-8")
    header_only = tmp_path / "header.csv"
    header_only.write_text(HEADER, encoding="utf-8")
    no_currency = tmp_path / "old.csv"
    no_currency.write_text("id,date,kind,category,amount\nT1,2026-01-01,income,salary,5\n", encoding="utf-8")

    for path in (tmp_path / "nope.csv", empty, header_only, no_currency):
        try:
            analysis.load_dataframe(path)
        except (FileNotFoundError, ValueError) as exc:
            errors.append(str(exc))

    assert errors == [
        f"File not found: {tmp_path / 'nope.csv'}",
        f"{empty} is empty: it has no header and no transactions.",
        f"{header_only} has a header but no transactions.",
        f"{no_currency} is missing column(s): currency",
    ]


def test_export_and_read_back(tmp_path):
    """Export: both reports are written with clear columns and read back the same."""
    valid = load_valid(SAMPLE)
    monthly_path, ranking_path = analysis.export_reports(valid, SAMPLE, tmp_path / "reports")

    monthly = pd.read_csv(monthly_path)
    ranking = pd.read_csv(ranking_path)

    assert list(monthly.columns) == ["currency", "year_month", "income", "expenses", "balance"]
    assert list(monthly["balance"]) == [1260.0, 1040.0, 1142.0, 270.0, -135.0]
    assert list(ranking.columns) == [
        "currency", "category", "total_spent", "total_expenses_in_currency", "percent_of_expenses",
    ]
    assert list(ranking["category"])[:2] == ["rent", "food"]
    assert list(ranking["percent_of_expenses"])[:2] == [77.55, 11.82]


def test_export_refuses_to_overwrite_the_input_file(tmp_path):
    """Safe handling: exporting into a file with the input's name is refused."""
    path = tmp_path / "monthly_summary.csv"
    path.write_text(SAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
    before = path.read_text(encoding="utf-8")

    refused = False
    try:
        analysis.export_reports(load_valid(path), path, tmp_path)
    except ValueError as exc:
        refused = "Refusing to overwrite the input file" in str(exc)

    assert refused
    assert path.read_text(encoding="utf-8") == before
