# AI Disclosure -- Practice 2 (DRAFT, rewrite in your own words)

> Draft prepared by the AI assistant. Maria: check every point, change it to
> describe what you really did, rewrite the explanations in your own words,
> then copy the final text into `AI_DISCLOSURE.md` and delete this file.

**1. Tool used and what it touched**

I used Grok (xAI) as a chat assistant. 
I described what I needed, and it generated code that I copied into my
project in VS Code. 


**2. Why I used it and what I did myself**

I'm new to Python and pandas, so I used Grok to generate these parts and to explain how they work. I went through them step by step, asking it what each part did.

**Example 1: EUR total expenses and the rent percentage**
- Input: `analyze data/sample_transactions.csv`.
- Expected (worked out by hand): EUR expenses January 700+45.50+30+60+54.50
  = 890, February 700+80+25+95+40+20 = 960, March 700+62+18+40+38 = 858,
  total 2708. Rent 3 x 700 = 2100, so 2100 / 2708 x 100 = 77.55 %.
- Actual: overview `total_expenses` 2708.0, ranking `rent` 2100.0 with
  `percent_of_expenses` 77.55. Same as expected (also checked in
  `test_overview_of_sample_is_per_currency` and
  `test_category_ranking_and_percentages_of_sample`).
- Correction: none needed.

**Example 2: dates like `20260115`**
- Input: a transaction with date `20260115`.
- Expected: rejected, because the rule is `YYYY-MM-DD` and `year_month` is
  taken from the first 7 characters of the date.
- Actual (before the fix): `date.fromisoformat("20260115")` is accepted by
  Python 3.13, so the Practice 1 check let it through and the month would
  have been `"2026011"`.
- Correction: `Transaction.__init__` now also requires
  `parsed.isoformat() == date`; test
  `test_rejects_unknown_currency_and_non_iso_date` checks the message
  `date must be a real calendar date (YYYY-MM-DD), got 20260115`.

## 4. How it works 
**Monthly grouping.** Dates are already validated as `YYYY-MM-DD`, so the
first 7 characters give the year and month (`"2026-02"`). I store them in a new `year_month` column. I also add `income` and `expense` columns, which hold the amount when the row is that type and 0 otherwise. Then `groupby(["currency", "year_month"]).agg(...)` adds them up for each currency and month, and `balance = income - expenses`. Because currency is the first grouping key, EUR and USD amounts never get mixed.

**Category percentage.** I take only the expense rows and add up `amount` by currency and category, sorted from largest to smallest. Each percentage is taken over the total expenses in that row's currency. I get that total with `groupby("currency")["total_spent"].transform("sum")` and show it in the `total_expenses_in_currency` column, so the percentage is total_spent / total_expenses_in_currency × 100. If a currency has no expenses, the total is 0, so the row shows `N/A` instead of dividing by zero.

**Invalid rows.** Every row of the DataFrame goes through `build_transaction` from Practice 1. If that raises an error, I save the message, including the row number, in a `reason` column and move the row to the "invalid" table. A row is also invalid if its id already appeared in an earlier row (`duplicated(keep="first")`). The analysis uses only the valid rows. The invalid ones are printed with their reason, and the original file is never modifed.
