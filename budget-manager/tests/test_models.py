from budget_manager.models import Transaction


def test_create_valid_transaction():
    """Normal case: a well-formed transaction is accepted and stores the right values."""
    t = Transaction(id="T001", date="2026-01-15", kind="expense", category="food", amount=18.5, currency="EUR")

    assert t.id == "T001"
    assert t.kind == "expense"
    assert t.category == "food"
    assert t.amount == 18.5
    assert t.currency == "EUR"


def test_rejects_non_positive_amount():
    """Boundary: amount must be strictly positive -- 0 and negative are both rejected."""
    for bad_amount in (0, -5):
        raised = False
        message = ""
        try:
            Transaction(id="T002", date="2026-01-15", kind="expense", category="food", amount=bad_amount, currency="EUR")
        except ValueError as exc:
            raised = True
            message = str(exc)

        assert raised, f"amount={bad_amount} should have been rejected"
        assert message == f"amount must be a positive, finite number, got {bad_amount}"


def test_rejects_unknown_category():
    """Boundary: category must be one of the controlled vocabulary values."""
    raised = False
    message = ""
    try:
        Transaction(id="T003", date="2026-01-15", kind="expense", category="crypto", amount=10, currency="EUR")
    except ValueError as exc:
        raised = True
        message = str(exc)

    assert raised
    assert "crypto" in message
    assert "category must be one of" in message


def test_rejects_invalid_date():
    """Boundary: date must be a real calendar date, not just any text."""
    for bad_date in ("2026-13-40", "not-a-date", "2026/09/04"):
        raised = False
        message = ""
        try:
            Transaction(id="T004", date=bad_date, kind="expense", category="food", amount=10, currency="EUR")
        except ValueError as exc:
            raised = True
            message = str(exc)

        assert raised, f"date={bad_date} should have been rejected"
        assert message == f"date must be a real calendar date (YYYY-MM-DD), got {bad_date}"


def test_rejects_non_finite_amount():
    """Boundary: nan and inf are rejected, even though they are not <= 0."""
    for bad_amount in (float("nan"), float("inf"), float("-inf")):
        raised = False
        message = ""
        try:
            Transaction(id="T005", date="2026-01-15", kind="expense", category="food", amount=bad_amount, currency="EUR")
        except ValueError as exc:
            raised = True
            message = str(exc)

        assert raised, f"amount={bad_amount} should have been rejected"
        assert message == f"amount must be a positive, finite number, got {bad_amount}"


def test_currency_is_required():
    """Boundary: currency has no default -- omitting it is an error, not EUR."""
    raised = False
    try:
        Transaction(id="T006", date="2026-01-15", kind="expense", category="food", amount=10)
    except TypeError:
        raised = True

    assert raised, "omitting currency should be rejected, not silently set to EUR"



def test_rejects_unknown_currency_and_non_iso_date():
    """Boundary: currency must be in the documented list; dates only as YYYY-MM-DD."""
    errors = []
    for kwargs in (
        {"date": "2026-01-15", "currency": "XYZ"},
        {"date": "20260115", "currency": "EUR"},
    ):
        try:
            Transaction(id="T007", kind="expense", category="food", amount=10, **kwargs)
        except ValueError as exc:
            errors.append(str(exc))

    assert errors == [
        "currency must be one of ['EUR', 'GBP', 'USD'], got XYZ",
        "date must be a real calendar date (YYYY-MM-DD), got 20260115",
    ]
