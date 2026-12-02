from budget_manager.models import Transaction
from budget_manager.services import Budget


def test_balance_for_a_single_currency():
    """Normal case: income minus expense for one currency."""
    budget = Budget()
    budget.add(Transaction(id="T001", date="2026-01-01", kind="income", category="salary", amount=1500, currency="EUR"))
    budget.add(Transaction(id="T002", date="2026-01-02", kind="expense", category="food", amount=40, currency="EUR"))

    assert budget.total_income() == {"EUR": 1500.0}
    assert budget.total_expense() == {"EUR": 40.0}
    assert budget.balance() == {"EUR": 1460.0}


def test_totals_are_kept_separate_per_currency():
    """Boundary: EUR and USD amounts must never be added together into one number."""
    budget = Budget()
    budget.add(Transaction(id="T001", date="2026-01-01", kind="income", category="salary", amount=1000, currency="EUR"))
    budget.add(Transaction(id="T002", date="2026-01-02", kind="income", category="salary", amount=500, currency="USD"))
    budget.add(Transaction(id="T003", date="2026-01-03", kind="expense", category="food", amount=50, currency="EUR"))

    assert budget.total_income() == {"EUR": 1000.0, "USD": 500.0}
    assert budget.total_expense() == {"EUR": 50.0}
    assert budget.balance() == {"EUR": 950.0, "USD": 500.0}


def test_add_rejects_duplicate_id():
    """Boundary: a transaction id can only exist once in a given budget."""
    budget = Budget()
    budget.add(Transaction(id="T001", date="2026-01-01", kind="income", category="salary", amount=100, currency="EUR"))

    raised = False
    message = ""
    try:
        budget.add(Transaction(id="T001", date="2026-01-02", kind="expense", category="food", amount=10, currency="EUR"))
    except ValueError as exc:
        raised = True
        message = str(exc)

    assert raised
    assert message == "id 'T001' already exists in this budget"
    assert budget.count() == 1
