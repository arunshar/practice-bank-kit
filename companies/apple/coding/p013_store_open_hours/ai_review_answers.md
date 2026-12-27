# p013 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** The missing-day check depends on the order of the windows. The cause is in `StoreSchedule._load`, line 114, and the error appears in `is_open`, line 124.

- **What is wrong:** `_load` keeps each day's windows in the order in which the caller listed them, and it keeps repeats. `is_open` then compares the days as plain tuples. Two days with the same hours in a different order look different, so a query with no day is refused. The statement says that the order does not matter for this check and that a repeated window has no extra effect.
- **Minimal input:** Use `from_day_windows` with 08:00 to 10:00 and 14:00 to 20:00 on every day, but list the two windows in the opposite order on Sunday. Then call `is_open(9)`.
- **Wrong output:** `ValueError: day is required: the days have different windows`
- **Right output:** `True`
- **Caught by:** `ValidationTests.test_missing_day` catches it. No other existing test does.
- **Fix:**

```diff
-        self._windows = [by_day.get(day, ()) for day in ALL_DAYS]
+        self._windows = [tuple(sorted(set(by_day.get(day, ())))) for day in ALL_DAYS]
```

- **Why an LLM makes it:** The constructor gives every open day the same tuple, so the comparison is always right for the four main steps. The `from_day_windows` variant came later and broke that hidden assumption. The model reused the old check and did not ask whether two equal schedules can be stored in two forms.

**Bug 2:** The search stops one day too early in `StoreSchedule.next_open_time`, line 151.

- **What is wrong:** The loop looks at today and the next six days. For today it skips the windows that have already started. If the only open day is today and its windows are over, the answer is the same weekday one week later, which is offset 7. The loop never reaches it and returns `None`, which means that the store never opens.
- **Minimal input:** Build `StoreSchedule([((9, 0), (17, 0))], [0])` and call `next_open_time(0, 17)`.
- **Wrong output:** `None`
- **Right output:** `(0, 9, 0)`
- **Caught by:** `VariantTests.test_next_open_time` and `RandomizedTests.test_against_minute_by_minute_simulation` catch it.
- **Fix:**

```diff
-        for offset in range(DAYS_PER_WEEK):
+        for offset in range(DAYS_PER_WEEK + 1):
```

- **Why an LLM makes it:** A week has seven days, so `range(7)` looks complete. It would be complete if each day were searched in full. The first day is searched only in part, so the rest of it needs an eighth step. Schedules with two or more open days hide the error.

**Bug 3:** `StoreSchedule.open_intervals`, line 172, returns its private cached list to the caller.

- **What is wrong:** The first call saves the merged list in `self._intervals`, and every call returns that same list object. If a caller appends to it, sorts it or clears it, all later calls return the changed list. One caller can therefore corrupt the answer for every other caller. The first answer is always correct.
- **Minimal input:** Build `store = StoreSchedule([((9, 0), (17, 0))], [0])`. Call `store.open_intervals().append((0, 1))`, and then call `store.open_intervals()` again.
- **Wrong output:** `[(540, 1020), (0, 1)]`
- **Right output:** `[(540, 1020)]`
- **Caught by:** silent: no existing test catches it.
- **Fix:**

```diff
-        return self._intervals
+        return list(self._intervals)
```

- **Why an LLM makes it:** Caching is a common answer to the question about millions of queries, and the usual pattern is "compute once, then return the field". That pattern is safe for numbers and tuples. It is unsafe for a list, and the `list` in the return type does not warn the reader. The copy costs time linear in the number of pairs, so the docstring should no longer promise constant time. Storing a tuple inside and converting it on return is also a good fix.

This test method catches the silent bug. Add it to `VariantTests`.

```python
    def test_open_intervals_result_is_independent(self):
        store = StoreSchedule([NINE_TO_FIVE], [MON])
        first = store.open_intervals()
        first.append((0, 1))
        self.assertEqual(store.open_intervals(), [(540, 1020)])
```

**Scoring:** Give two points for each bug, for a total of six.

- Give one point for finding the bug and proving it with an input, the wrong output and the right output.
- Give one point for a correct fix and a test that would catch the bug. For Bugs 1 and 2, naming the existing test is enough.
- **Strong (5 to 6 points):** The candidate found all three bugs, including the silent one, by reading the code after the tests turned green.
- **Passing (3 to 4 points):** The candidate fixed both bugs that the tests catch, and explained the cause of each one.
- **Needs practice (0 to 2 points):** The candidate changed code until the tests passed, or could not give a failing input.
- Take one point off for each reported problem that is not real, if the candidate gave no failing input for it.
