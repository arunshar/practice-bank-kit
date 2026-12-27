# j061 AI review card: answer key

The candidate has three bugs. Two of them make existing tests fail, and one is silent.

**Bug 1:** `_weekday_index`, the line `if month >= 2 and is_leap_year(year):`.

**What is wrong:** The extra leap day is added for every February date in a leap year. 29 February comes at the end of February, so it may only move dates from March onward.

**Minimal input:** `day_of_week(2024, 2, 1)`.

- Wrong output: `"Fri"`.
- Right output: `"Thu"`.

`month_calendar(2024, 2)` shows the same error. It puts day 1 under `Fri`, and it should put it under `Thu`.

**Caught by:** `SourceExamples.test_february_2024`, `Weekdays.test_known_dates` (on 29 February 2000), `Weekdays.test_random_days_against_a_day_by_day_walk`, `Layout.test_every_month_in_range` and `OtherWeekStart.test_random_months_and_first_columns`.

**Fix:**

```diff
-    if month >= 2 and is_leap_year(year):
+    if month > 2 and is_leap_year(year):
```

**Why an LLM makes it:** The condition "February or later" sounds like a fair reading of "leap years matter from February". Dates in January, in March or in a common year all pass, so a quick check does not show the error.

**Bug 2:** `_render`, the line `offset = _weekday_index(year, month, 1) - start`.

**What is wrong:** The number of blank cells is not taken modulo 7. When day 1 falls on a weekday with a smaller index than the left column, the offset is negative. `["   "] * offset` is then an empty list without any error, so day 1 lands in the left column.

**Minimal input:** `month_calendar_starting(2023, 1, "Mon")`. 1 January 2023 is a Sunday.

- Wrong first week line: `"  1   2   3   4   5   6   7"`.
- Right first week line: `"                          1"` (26 spaces, then `1`).

**Caught by:** `Adversarial.test_sunday_start_with_monday_first_column` and `OtherWeekStart.test_random_months_and_first_columns`. The Sunday-first calendar is not affected, because `start` is 0 there.

**Fix:**

```diff
-    offset = _weekday_index(year, month, 1) - start
+    offset = (_weekday_index(year, month, 1) - start) % 7
```

**Why an LLM makes it:** The model writes the Sunday-first version first, where no modulo is needed. It then adds the follow-up by subtracting the start index. It rotates the header correctly, so the change looks complete.

**Bug 3:** `is_leap_year`, the line `if year < MIN_YEAR:`.

**What is wrong:** The function checks only the lower limit. The statement limits the year to 1900 through 9999, and a year outside the limits must raise `ValueError`.

**Minimal input:** `is_leap_year(10000)`.

- Wrong output: `True`.
- Right output: `ValueError`.

**Caught by:** silent: no existing test catches it. `LeapYears.test_bad_labels_raise` checks only 1899 for this function. The other public functions reject 10000 because they go through `_validate_year_month`.

**Fix:**

```diff
-    if year < MIN_YEAR:
+    if not MIN_YEAR <= year <= MAX_YEAR:
```

**Missing test:**

```python
    def test_leap_year_rejects_years_above_the_limit(self):
        self.assertFalse(is_leap_year(9999))
        with self.assertRaises(ValueError):
            is_leap_year(10000)
```

**Why an LLM makes it:** The function has its own inline check beside a shared validator. The model remembers the anchor year 1900 as the important limit and forgets the upper one.

**Scoring:**

- Give yourself 1 point for each bug that you prove with a failing input and the right expected output.
- Give yourself 1 more point for each correct fix that keeps the other tests green.
- Give yourself 1 point for writing a test for the case that no existing test covers.
- The maximum is 7. A score of 5 or more in 30 minutes is a good result. Finding Bug 3 shows that you checked the code against the limits and did not rely on the test run.
