# r006 AI review answers

Do not open this file before your timed attempt. The candidate has 3 planted bugs. The tests catch two of them, and one is silent. Line numbers refer to the committed `ai_candidate.py`.

All examples use these names:

```python
from datetime import date
TODAY = date(2026, 1, 15)
FEB = date(2026, 2, 1)
APR = date(2026, 4, 1)
```

**Bug 1:** `HRSystem._value_on`, line 262, picks the wrong row when changes were submitted out of date order.

- **What is wrong:** The query sorts by `submission_id` alone, so the last submission wins across all dates. The submission number should only break a tie between changes that share an effective date. The latest effective date must come first. `state_as_of` and `retroactive_effect` both use this method, so both return wrong values.
- **Minimal input:**

```python
hr = HRSystem()
hr.add_employee("ann", date(2024, 1, 1), "Sales", 100, "Analyst")
hr.schedule_change("ann", {"salary": 140}, APR, TODAY)
hr.schedule_change("ann", {"salary": 120}, FEB, TODAY)
hr.state_as_of("ann", APR)["salary"]
```

- **Wrong output:** `120`
- **Right output:** `140`
- **Caught by:** `TestScheduling.test_effective_date_beats_submission_order`, `TestFollowUps.test_backdated_change_stops_at_the_next_known_change` and `TestRandom.test_against_replay`.
- **Fix:**

```diff
-            "ORDER BY submission_id DESC LIMIT 1",
+            "ORDER BY effective_date DESC, submission_id DESC LIMIT 1",
```

- **Why an LLM makes this mistake:** The prompt says that the change submitted later wins. The model turns that sentence into the whole sort order and drops the condition that it applies only to one effective date. Both examples of a same-day change still pass.

**Bug 2:** `HRSystem.due_changes`, line 212, includes the start of a window that should exclude it.

- **What is wrong:** SQL `BETWEEN` includes both ends. The contract is `after < date <= through`. A daily job that passes its last processed date as `after` would receive the changes of that date a second time.
- **Minimal input:**

```python
hr = HRSystem()
hr.add_employee("ann", date(2024, 1, 1), "Sales", 100, "Analyst")
hr.schedule_change("ann", {"salary": 120}, FEB, TODAY)
hr.due_changes(FEB, date(2026, 2, 28))
```

- **Wrong output:** `[(date(2026, 2, 1), "ann", {"salary": 120})]`
- **Right output:** `[]`
- **Caught by:** `TestFollowUps.test_due_changes`.
- **Fix:**

```diff
-            "SELECT * FROM EmployeeHistory WHERE effective_date BETWEEN ? AND ? "
+            "SELECT * FROM EmployeeHistory WHERE effective_date > ? AND effective_date <= ? "
```

- **Why an LLM makes this mistake:** `BETWEEN` is the most common way to write a date range in SQL, and it reads well. The model reaches for it and does not check whether each end is open or closed.

**Bug 3:** `SalarySchedule.create`, lines 359 to 361, checks the dates before it looks up the idempotency key.

- **What is wrong:** A retry can arrive after the effective date has passed. The first request succeeded, so the retry must return the stored response. The candidate raises `ValueError` first, and the client then believes that the change was never saved. `HRSystem.schedule_change` in the same file has the right order.
- **Minimal input:**

```python
pay = SalarySchedule()
pay.add_employee("e", date(2024, 1, 1))
request = ("e", 5, "USD", "hourly", date(2025, 1, 1))
first = pay.create(*request, date(2025, 1, 1), "hr", idempotency_key="k")
pay.create(*request, date(2025, 1, 2), "hr", idempotency_key="k")
```

- **Wrong output:** `ValueError: effective_date must not be before today`
- **Right output:** The second call returns a dict equal to `first`.
- **Caught by:** silent: no existing test catches it. `test_idempotent_create` sends its retry on the same day as the first request.
- **Fix:** Move the date checks below the key lookup, so that they run only for a new request.

```diff
             employee = self._employee(db, employee_id)
-            if values[3] < now:
-                raise ValueError("effective_date must not be before today")
-            _require_employed(employee, values[3])
             if idempotency_key is not None:
                 ...
                     return self._decode(stored["response"])
+            if values[3] < now:
+                raise ValueError("effective_date must not be before today")
+            _require_employed(employee, values[3])
             change_id = self._insert(db, employee_id, values, None)
```

- **Why an LLM makes this mistake:** Models like to put all validation at the top of a function. That habit is safe for checks on the request alone. It fails here because this check also depends on the current date, and the date differs between the first request and the retry.
- **Missing test:** Add this method to `TestSalarySchedule`.

```python
    def test_retry_after_the_effective_date_has_passed(self):
        made = self.pay.create("emp_123", 5, "USD", "hourly", self.NOW, self.NOW, "hr",
                               idempotency_key="k")
        again = self.pay.create("emp_123", 5, "USD", "hourly", self.NOW, self.NOW + DAY, "hr",
                                idempotency_key="k")
        self.assertEqual(again, made)
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the broken rule.
- Give 1 point for a failing input with the right expected output.
- Give 1 point for a correct fix that breaks no other test.

| Points | Reading |
| --- | --- |
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled both bugs that the tests show, and you may have missed the silent one. |
| 0 to 4 | Repeat the card after a week. Read each query against its contract before you run the tests. |

Take away 1 point for each reported problem that is not a real one. A complete answer also names the missing test: a salary retry that arrives on a later day.
