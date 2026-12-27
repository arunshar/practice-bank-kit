# j003 AI review answers

The candidate has 3 planted bugs. Two of them make existing tests fail, and one is silent. With all three fixed, every existing test passes. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** The amount gap ranks ahead of the due date in `reconcile_payment`, line 163.

- **What is wrong:** The rank is `(level, amount gap, due date)`. The statement says that the earliest due date decides inside every level, so the gap must not take part. The error shows up in the tolerance level and also in the ID level, where two rows can share an ID and have different amounts.
- **Minimal input:** `reconcile_payment("p, 100, m", ["close, 2026-02-01, 101", "early, 2026-01-01, 105"], 5)`
- **Wrong output:** `Payment p paid 100 for invoice close due on 2026-02-01`
- **Right output:** `Payment p paid 100 for invoice early due on 2026-01-01`
- **Caught by:** `test_tolerance_takes_earliest_and_not_closest`, `test_full_tie_keeps_input_order` and `test_repeated_id_takes_earliest_date` in `MatchingRules`, and `RandomizedAgainstBruteForce.test_matching`.
- **Fix:** Drop the gap from the rank and from its type.

```diff
-    best_rank: Optional[tuple[int, int, str]] = None
+    best_rank: Optional[tuple[int, str]] = None
...
-        rank = (level, abs(invoice.amount - paid.amount), invoice.due)
+        rank = (level, invoice.due)
```

- **Why an LLM makes this mistake:** In most matching problems the closest value wins, so the model adds that familiar rule. The result looks more careful than the rule in the statement, and it is easy to accept in review.

**Bug 2:** A payment of zero cents creates an empty share in `distribute_payment`, line 237.

- **What is wrong:** The loop checks for remaining money only after it has added a share. A payment that starts at zero therefore adds one pair with 0 cents before the loop stops. Payments above zero behave correctly, including those that finish exactly on an invoice.
- **Minimal input:** `distribute_payment("p, 0, m", ["a, 2026-03-01, 100"])`
- **Wrong output:** `([("a", 0)], 0)`
- **Right output:** `([], 0)`
- **Caught by:** `Distribute.test_edges` and `RandomizedAgainstBruteForce.test_distribution_one_cent_at_a_time`.
- **Fix:** Move the check to the top of the loop.

```diff
     for invoice in open_invoices:
+        if remaining == 0:
+            break
         share = min(remaining, invoice.amount)
         applied.append((invoice.invoice_id, share))
         remaining -= share
-        if remaining == 0:
-            break
```

- **Why an LLM makes this mistake:** The model writes the loop for the normal case, where a payment has money at the start. A check after the subtraction reads naturally, and it handles the exact finish, so the zero case is easy to miss.

**Bug 3:** The payment currency keeps its letter case in `_parse_currency_payment`, line 94.

- **What is wrong:** Invoice currencies are changed to upper case, but the payment currency is not. A payment in `usd` then counts every invoice as foreign, although the statement says that currency codes are compared without regard to case. The preference for the same currency is lost, and `require_same_currency=True` rejects every amount match.
- **Minimal input:** `reconcile_with_currency("p, 100, usd, m", ["u, 2026-01-01, 100, USD"], 0, True)`
- **Wrong output:** `Payment p could not be matched to any invoice`
- **Right output:** `Payment p paid 100 for invoice u due on 2026-01-01`
- **Second input:** With the rows `e, 2025-01-01, 100, EUR` and `u, 2026-01-01, 100, USD` and the flag off, the same payment goes to `e`. It should go to `u`.
- **Caught by:** silent: no existing test catches it. The tests use a lower-case currency on an invoice, but every payment that reaches the currency comparison says `USD`.
- **Fix:** Normalize the payment currency at the parsing step, as the invoice parser does.

```diff
-    currency = parts[2].strip()
+    currency = parts[2].strip().upper()
```

- **Why an LLM makes this mistake:** The model writes the two parsers separately and applies the rule in only one of them. Each parser looks correct alone, and the usual examples write every currency in capitals.

This test method belongs in the `WithCurrency` class, and it catches the bug:

```python
def test_payment_currency_ignores_case(self):
    rows = ["e, 2025-01-01, 100, EUR", "u, 2026-01-01, 100, USD"]
    for strict in (False, True):
        self.assertEqual(
            reconcile_with_currency("p, 100, usd, m", rows, 0, strict),
            matched("p", 100, "u", "2026-01-01"),
        )
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the wrong line and the rule that it breaks.
- Give 1 point for a small failing input with the correct expected output.
- Give 1 point for a minimal fix that keeps every other test green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug by reading the code against the statement. |
| 5 to 7 | This is a solid review. You probably fixed what the tests showed and missed part of the silent bug. |
| 0 to 4 | Practice again. Read each rule in the statement and point to the line that applies it. |

Take away 1 point for each reported problem that is not a real bug, and for each fix that breaks a passing test. Naming the missing test for the lower-case payment currency is the best sign that you did not rely on the test run alone.
