---
name: update-power-law
description: Update the Bitcoin power law slope (m) and y-intercept in main.py from porkopolis.io/thechart. Use when the user wants to refresh the power law coefficients.
---

Update the power law coefficients in `main.py`.

Steps:
1. Fetch https://www.porkopolis.io/thechart/ and extract the slope (b) and intercept (a) values from the power law formula `y = ax^b`
2. Convert to the format used in `get_power_law_price()` in `main.py`:
   - `m` = slope (b value directly)
   - `y` = log10(a) (the y-intercept in log10 space)
3. Update the `get_power_law_price()` function signature in `main.py` with the new values:
   ```python
   def get_power_law_price(date=None, m=<new_m>, y=<new_y>):
   ```
