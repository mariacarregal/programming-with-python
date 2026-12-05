# Interpretation of the sample data

Figures come from `analyze ../data/sample_transactions.csv` (see `reports/`).

1. **Rent dominates spending.** In EUR, rent is 2100.00 of 2708.00 total
   expenses, i.e. 77.55 %. Food is a distant second with 320.00 (11.82 %).
2. **Every EUR month ends positive, but February cost the most.** The EUR
   balance is 1260.00 in January, 1040.00 in February and 1142.00 in March;
   February has the highest expenses (960.00) and January the highest
   income (2150.00, thanks to an extra 150.00 of other income).
   In USD, March is negative (-135.00) because there was no USD income that month.

**Limitation:** the data is a small synthetic sample (24 transactions over
three months, written for this assignment), so it says nothing about real
spending habits or seasonality. EUR and USD cannot be compared or added,
because the data has no exchange rates.
