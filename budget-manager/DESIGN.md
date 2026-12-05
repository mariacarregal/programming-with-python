# Design Rationale

Validation is split across two layers on purpose. `Transaction.__init__`
checks the domain invariants (amount must be positive, kind and category
must be known values) and raises before assigning anything, so an invalid
`Transaction` can never exist in memory no matter how it was built. One
level above, `validation.py` handles the messier job of turning raw,
external input -- a CSV row full of strings, or text typed at the CLI --
into clean data the constructor can accept, and attaches row-level context
(`"Row 8: amount must be a positive number, got -9.99"`) to whatever error
comes back. The effect is that the business rule for "what is a valid
amount" is written exactly once, inside `Transaction`, and both `storage.py`
and `cli.py` reuse the same `build_transaction` function instead of each
re-implementing their own checks -- so the CLI and the file loader can never
silently disagree about what counts as a valid transaction. The same
one-rule-one-place idea applies to uniqueness: id duplicates are rejected
exactly once, in `Budget.add`, so a duplicate can't slip in whether it came
from the CLI or from a file that is loaded into a budget that already has
data. Income/expense/balance are kept as one total per currency rather than
a single number, since adding EUR and USD amounts together would silently
produce a meaningless figure.

## Practice 2

**Cleaning decision, report, don't fix.** Invalid rows are never corrected
or deleted. `analysis.validate_dataframe` sends every row through the same
`build_transaction` used by the Practice 1 loader, and copies each row it
rejects into an "invalid" table with its row number and the reason. Only
whitespace and letter case are normalised. For duplicate ids, the first row
with an id is used and later ones are reported, because the program cannot
know which copy is right, and "first wins" is the same rule `Budget.add`
already uses. The input file is only read.

**Architectural choice, a separate `analysis.py`.** All pandas code lives
in one new module whose functions take a DataFrame and return a DataFrame
(`overview`, `monthly_summary`, `category_ranking`, `filter_transactions`).
They don't print or ask for input. `cli.py` only parses the arguments and
prints the tables. That is why the tests can check exact numbers without
running the CLI. The validation rules are not copied into pandas code:
they stay in `models.py` / `validation.py`, so the menu, the subcommands
and the analysis all agree on what a valid row is. Every groupby starts
with `currency` so amounts in different currencies are never added together.

