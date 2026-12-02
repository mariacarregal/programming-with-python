from budget_manager.models import Transaction
from budget_manager.storage import load_transactions, save_transactions


def test_save_and_load_roundtrip(tmp_path):
    """Normal case: what you save is exactly what you get back when you load it."""
    path = tmp_path / "transactions.csv"
    original = [
        Transaction(id="T001", date="2026-03-01", kind="income", category="salary", amount=1500, currency="EUR"),
        Transaction(id="T002", date="2026-03-02", kind="expense", category="food", amount=40, currency="EUR"),
    ]

    save_transactions(path, original)
    loaded, errors = load_transactions(path)

    assert errors == []
    assert [t.to_dict() for t in loaded] == [t.to_dict() for t in original]


def test_load_skips_invalid_rows_but_keeps_duplicate_ids(tmp_path):
    """Boundary: invalid rows are skipped and reported here; duplicate ids are
    NOT this module's job -- it returns both rows, and Budget.add is what
    rejects a duplicate when it's actually added."""
    path = tmp_path / "transactions.csv"
    path.write_text(
        "id,date,kind,category,amount,currency\n"
        "T001,2026-03-01,income,salary,1500,EUR\n"
        "T002,2026-03-02,expense,food,-40,EUR\n"
        "T001,2026-03-03,expense,transport,10,EUR\n",
        encoding="utf-8",
    )

    loaded, errors = load_transactions(path)

    assert [t.id for t in loaded] == ["T001", "T001"]
    assert len(errors) == 1


def test_load_skips_row_with_missing_currency(tmp_path):
    """Boundary: a CSV row with no currency is invalid, not silently set to EUR."""
    path = tmp_path / "transactions.csv"
    path.write_text(
        "id,date,kind,category,amount,currency\n"
        "T001,2026-03-01,income,salary,1500,EUR\n"
        "T002,2026-03-02,expense,food,10,\n",
        encoding="utf-8",
    )

    loaded, errors = load_transactions(path)

    assert [t.id for t in loaded] == ["T001"]
    assert loaded[0].currency == "EUR"
    assert errors == ["Row 3: missing required field 'currency'."]


def test_load_skips_row_with_non_finite_amount(tmp_path):
    """Boundary: a CSV row with an inf or nan amount is skipped and reported."""
    path = tmp_path / "transactions.csv"
    path.write_text(
        "id,date,kind,category,amount,currency\n"
        "T001,2026-03-01,income,salary,1500,EUR\n"
        "T002,2026-03-02,expense,food,inf,EUR\n"
        "T003,2026-03-03,expense,food,nan,USD\n",
        encoding="utf-8",
    )

    loaded, errors = load_transactions(path)

    assert [t.id for t in loaded] == ["T001"]
    assert errors == [
        "Row 3: amount must be a positive, finite number, got inf",
        "Row 4: amount must be a positive, finite number, got nan",
    ]

