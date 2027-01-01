# d010 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The line numbers refer to the original `ai_candidate.py`. All outputs below come from runs with SQLite 3.53.2.

**Bug 1:** `dasher_delivery_counts`, line 167, includes the end of the period.

- **What is wrong:** `BETWEEN :start AND :end` includes both ends. The statement counts orders from `start` up to but not including `end`. An order delivered exactly at `end` is counted here, and it is counted again in the next period.
- **Minimal input:** There is one dasher, `(1, 'Ana')`, with one order delivered at `2026-01-02 00:00:00`. The call is `dasher_delivery_counts(conn, "2026-01-01 00:00:00", "2026-01-02 00:00:00")`.
- **Wrong output:** `[(1, 'Ana', 1)]`
- **Right output:** `[(1, 'Ana', 0)]`
- **Caught by:** `test_dasher_counts`, `test_dasher_period_includes_start_and_excludes_end` and `test_against_loops`.
- **Fix:**

```diff
-              AND o.delivered_at BETWEEN :start AND :end
+              AND o.delivered_at >= :start
+              AND o.delivered_at < :end
```

- **Why an LLM makes this mistake:** `BETWEEN` is the most common way to write a date range in SQL examples, and it reads like the English request. The model does not connect the words "not including" with the closed upper end.

**Bug 2:** `rolling_deliveries`, lines 266 and 267, counts table rows and ignores the calendar.

- **What is wrong:** `ROWS BETWEEN :reach PRECEDING` reaches back over `days - 1` earlier rows of `daily`. That table has a row only for a day with a delivery. When a dasher skips a day, the window reaches too far back in time. The statement asks for the `days - 1` calendar days before the current day.
- **Minimal input:** Dasher 1 has one delivery on `2026-01-01 12:00:00` and one on `2026-01-05 12:00:00`. The call is `rolling_deliveries(conn, 2)`.
- **Wrong output:** `[(1, '2026-01-01', 1), (1, '2026-01-05', 2)]`
- **Right output:** `[(1, '2026-01-01', 1), (1, '2026-01-05', 1)]`
- **Caught by:** `test_rolling`, `test_rolling_reaches_exactly_the_requested_days` and `test_against_loops`.
- **Fix:** Order by a day number and use `RANGE`, so that the distance is measured in days.

```diff
-                   ORDER BY day
-                   ROWS BETWEEN :reach PRECEDING AND CURRENT ROW
+                   ORDER BY julianday(day)
+                   RANGE BETWEEN :reach PRECEDING AND CURRENT ROW
```

- **Why an LLM makes this mistake:** `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` is the standard example of a seven-day window. It is correct only when every day has a row. The model copies the pattern and does not state that condition.

**Bug 3:** `_MERCHANT_REVENUE`, line 71, merges merchants that share a name and a city. The bug affects `top_merchants`, `top_merchants_with_ties`, `top_merchants_per_city` and `top_revenue_levels`.

- **What is wrong:** The query groups by `m.name, m.city`, but the key of a merchant is `merchant_id`. Two branches of one chain in the same city become one row with their revenue added together. SQLite also allows the bare column `merchant_id` in the `SELECT` list, so it returns the id of one branch without any error. PostgreSQL would reject this query.
- **Minimal input:** All three merchants are in city `X`, and each has one delivered order. Merchant 1 is `Taco Stop` with 300 cents, merchant 2 is `Taco Stop` with 400 cents, and merchant 3 is `Leaf` with 500 cents. The call is `top_merchants(conn)`.
- **Wrong output:** `[(1, 'Taco Stop', 700), (3, 'Leaf', 500)]`. SQLite may choose either id for the merged row.
- **Right output:** `[(3, 'Leaf', 500), (2, 'Taco Stop', 400), (1, 'Taco Stop', 300)]`
- **Caught by:** silent: no existing test catches it. Every fixture, including the random one, gives each merchant its own name.
- **Fix:**

```diff
-        GROUP BY m.name, m.city
+        GROUP BY m.merchant_id, m.name, m.city
```

- **Why an LLM makes this mistake:** The model groups by the columns that a reader sees in the report. Names in sample data are nearly always unique, so the output looks right.
- **Missing test:** Add this method to `EdgeTests` in `test_solution.py`. It fails on the candidate and passes after the fix.

```python
    def test_merchants_that_share_a_name_stay_separate(self):
        conn = self.make(
            merchants=[(1, "Taco Stop", "X", 1), (2, "Taco Stop", "X", 1), (3, "Leaf", "X", 1)],
            menu_items=[(1, 1, "taco", 0), (2, 2, "taco", 0), (3, 3, "salad", 1)],
            orders=[(n, n, None, "delivered", "2026-01-01 00:00:00") for n in (1, 2, 3)],
            order_items=[(1, 1, 1, 300), (2, 2, 1, 400), (3, 3, 1, 500)])
        self.assertEqual(top_merchants(conn),
                         [(3, "Leaf", 500), (2, "Taco Stop", 400), (1, "Taco Stop", 300)])
        self.assertEqual(top_merchants_with_ties(conn, 2),
                         [(3, "Leaf", 500, 1), (2, "Taco Stop", 400, 2)])
        self.assertEqual(top_merchants_per_city(conn, 2),
                         [("X", 1, 3, 500), ("X", 2, 2, 400)])
```

**Scoring:** Give up to 3 points per bug, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a minimal failing input with the correct expected output.
- Give 1 point for a correct fix that breaks no other test. For Bug 3, this point also needs a new test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate found the silent bug and did not stop at a green test run. |
| 5 to 7 | This is a passing result. The candidate used the failing tests well but probably missed the silent bug or its test. |
| 0 to 4 | This needs more practice. Reread the rules in `question.md` and check each query against them one by one. |

Take away 1 point for each correct piece of code that the candidate reports as a bug and changes without proof. One example is the `24:00:00` upper bound in `deliveries_on_day`, which is correct because every stored time of that day sorts before it.
