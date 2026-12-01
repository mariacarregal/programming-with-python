"""Budget logic: add, filter, and summarize transactions."""


class Budget:
    """Holds a list of Transaction objects and answers questions about them.

    Enforces that every id in the budget is unique -- this is the one place
    that rule is checked, whether a transaction comes from the CLI or from a
    file load, so a duplicate can never slip in from either path.
    """

    def __init__(self):
        self._transactions = []
        self._ids = set()

    def add(self, transaction):
        if transaction.id in self._ids:
            raise ValueError(f"id '{transaction.id}' already exists in this budget")
        self._ids.add(transaction.id)
        self._transactions.append(transaction)

    def all(self):
        return list(self._transactions)

    def count(self):
        return len(self._transactions)

    def filter_by_category(self, category):
        return [t for t in self._transactions if t.category == category]

    def filter_by_kind(self, kind):
        return [t for t in self._transactions if t.kind == kind]

    def total_income(self):
        """Total income, kept separate per currency: {"EUR": 1500.0, "USD": 200.0}."""
        totals = {}
        for t in self._transactions:
            if t.kind == "income":
                totals[t.currency] = totals.get(t.currency, 0) + t.amount
        return totals

    def total_expense(self):
        """Total expense, kept separate per currency, same shape as total_income."""
        totals = {}
        for t in self._transactions:
            if t.kind == "expense":
                totals[t.currency] = totals.get(t.currency, 0) + t.amount
        return totals

    def balance(self):
        """Income minus expense, per currency. Never mixes two currencies into one number."""
        income = self.total_income()
        expense = self.total_expense()
        currencies = set(income) | set(expense)
        return {currency: income.get(currency, 0) - expense.get(currency, 0) for currency in currencies}
