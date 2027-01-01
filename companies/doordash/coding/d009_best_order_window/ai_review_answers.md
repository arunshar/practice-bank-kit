# d009 AI review answers

This is the answer key. Finish the review in `ai_review.md` before you read it. The candidate has 3 planted bugs. The tests catch two of them, and the third is silent.

**Bug 1:** `best_run_start_date`, line 74, `totals[day] = total`.

- **What is wrong:** A date can appear in more than one row, and assumption 8 says that rows with the same date are added together. This line overwrites the earlier total, so only the last row for each date counts.
- **Minimal input:** `best_run_start_date([(date(2024, 1, 1), 2), (date(2024, 1, 2), 3), (date(2024, 1, 1), 2)], 1)`
- **Wrong output:** `date(2024, 1, 2)`, because the code sees 2 on January 1 and 3 on January 2.
- **Right output:** `date(2024, 1, 1)`, because January 1 has a total of 4.
- **Caught by:** `TestDatedRows.test_unordered_and_repeated_dates` and `TestDatedRows.test_random`.
- **Fix:**

```diff
-        totals[day] = total
+        totals[day] = totals.get(day, 0) + total
```

- **Why an LLM makes this mistake:** Loading `(key, value)` rows into a dictionary is a very common pattern, and it usually assumes unique keys. The harder part of this variant is the missing dates. The code handles those well, so the rule about repeated dates is easy to miss.

**Bug 2:** `_BEST_RUN_QUERY`, line 131, which `best_run_start_day_sql` runs.

- **What is wrong:** The filter keeps start days up to `n - length`, but the last full run starts on day `n - length + 1`. The query never considers the last run. When the length equals the number of days, no run is left and the result is `None`.
- **Minimal input:** A table with the single row `(1, 5)` and a length of 1.
- **Wrong output:** `None`.
- **Right output:** `1`.
- **Second example:** The totals `[3, 1, 4, 1, 5, 9, 2, 6]` with a length of 3 give 5, and the right answer is 6.
- **Caught by:** `TestSql.test_examples`, `TestSql.test_random` and `TestAdversarial.test_only_the_last_run_is_best_after_repeated_ties`.
- **Fix:**

```diff
-WHERE day <= (SELECT MAX(day) FROM daily_totals) - :length
+WHERE day <= (SELECT MAX(day) FROM daily_totals) - :length + 1
```

- **Why an LLM makes this mistake:** The last start is `n - length` when days are counted from 0, and that form appears in most sliding-window code. The table counts days from 1, so the same expression stops one day early.

**Bug 3:** `BestRunTracker.add`, line 108, `window_sum = sum(self._window)`.

- **What is wrong:** The method adds up the whole window again on every call. Each call costs `O(length)`, but the module docstring promises constant work per day. For `n` days the total cost is `O(n * length)`, which is quadratic when the length is about half of `n`. The returned days are correct, so this bug affects speed only.
- **Minimal input:** `BestRunTracker(200)`, followed by 600 calls to `add(1)`.
- **Wrong output:** The calls make 80,200 additions, because 401 full windows are each added up from 200 totals.
- **Right output:** A running sum needs one addition per call, which makes 600 additions, and it also needs one subtraction for each day that leaves. `best_start_day()` returns 1 in both versions.
- **Caught by:** silent: no existing test catches it. The tracker tests use at most 12 totals, and the large-input test covers only the base function.
- **Fix:**

```diff
         self._day = 0
+        self._window_sum = 0
@@
         self._window.append(value)
+        self._window_sum += value
         if len(self._window) > self._length:
-            self._window.popleft()
+            self._window_sum -= self._window.popleft()
         if len(self._window) < self._length:
             return
-        window_sum = sum(self._window)
+        window_sum = self._window_sum
```

- **Why an LLM makes this mistake:** The code uses a `deque` and removes old days correctly, so it looks like a proper sliding window. A call to `sum` is short and reads well, and it hides a loop. The model then states the complexity of the textbook method without checking its own code.

This test catches Bug 3. It counts additions, so it does not depend on the speed of the machine. Put the class at the top level of `test_solution.py`, and put the method inside `TestTracker`.

```python
class CountingInt(int):
    """A whole number that counts how often it is added."""

    additions = 0

    def __add__(self, other):
        CountingInt.additions += 1
        return CountingInt(int(self) + int(other))

    __radd__ = __add__
```

```python
    def test_add_does_constant_work(self):
        length = 200
        tracker = BestRunTracker(length)
        CountingInt.additions = 0
        for _ in range(3 * length):
            tracker.add(CountingInt(1))
        self.assertLessEqual(CountingInt.additions, 5 * 3 * length)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the right line and saying what is wrong.
- Give 1 point for a proof. Bugs 1 and 2 need a failing input with the expected output. Bug 3 needs an operation count, a timing or a clear cost argument.
- Give 1 point for a correct fix that changes nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The candidate found the silent bug and proved it. |
| 5 to 7 | This is a fair review. The candidate probably fixed the failing tests and missed the cost problem or a proof. |
| 0 to 4 | This review needs more practice. Read the code against each assumption in `question.md` before you run the tests. |

Take away 1 point for each false report that the candidate insists on after checking it. A strong candidate also says that the tests lack a large input for the live feed.
