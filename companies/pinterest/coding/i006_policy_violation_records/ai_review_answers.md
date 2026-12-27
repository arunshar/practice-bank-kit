# i006 AI review card, answer key

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. The unfixed candidate passes 31 of the 36 tests.

**Bug 1:** `count_unique_pins_for_ranges`, line 174, treats the end date as excluded.

- **What is wrong:** The sweep reads rows while `days[next_row] < end`. Rows on the end date are not read before the query is answered, so the range is half-open. The specification says that both ends belong to the range. The other range methods in the file include the end date, so the same question gets two different answers.
- **Minimal input:** `count_unique_pins_for_ranges([(1, "spam", "2026-03-01")], [("2026-03-01", "2026-03-01")])`
- **Wrong output:** `[0]`
- **Right output:** `[1]`
- **Caught by:** `TestCountUniquePinsForRanges.test_examples_keep_input_order`, `TestCountUniquePinsForRanges.test_random_against_brute_force` and `TestAdversarial.test_one_pin_on_many_dates_counts_once`.
- **Fix:**

```diff
-        while next_row < len(rows) and days[next_row] < end:
+        while next_row < len(rows) and days[next_row] <= end:
```

- **Why an LLM makes this mistake:** Half-open ranges are the usual convention in Python code, and sweep loops with `<` are very common. The model gets the harder Fenwick tree part right and falls back on the usual comparison at the boundary.

**Bug 2:** `PostViolationLog.__init__`, lines 204 to 206, drops exact repeats that one query must count.

- **What is wrong:** The constructor skips a record when the same `(post, policy, timestamp)` was seen before. This is harmless for every query that counts different posts. The method `violation_records_per_policy_in_range` counts records, and the specification says that an exact repeat counts there. The repeated rows are gone before that method runs.
- **Minimal input:** `PostViolationLog([[1, "spam", 10], [1, "spam", 10]]).violation_records_per_policy_in_range(10, 10)`
- **Wrong output:** `{"spam": 1}`
- **Right output:** `{"spam": 2}`
- **Caught by:** `TestPostViolationLog.test_two_readings_of_the_last_query` and `TestPostViolationLog.test_random_against_brute_force`.
- **Fix:** Store every row. The sets already remove repeats for the other queries.

```diff
-        seen: set[tuple[int, str, int]] = set()
         previous: int | None = None
...
             previous = timestamp
-            if (post, policy, timestamp) in seen:
-                continue
-            seen.add((post, policy, timestamp))
             self._rows.append((post, policy))
```

- **Why an LLM makes this mistake:** Removing repeats is correct for the pin classes, so the model carries the same step into the variant. The one query with a different counting rule is easy to miss, because its code looks right when you read it alone.

**Bug 3:** `ManyQueryViolationLog.unique_pins_per_policy_in_range`, line 132, returns the cached dictionary itself.

- **What is wrong:** The method stores its result in `_breakdown_cache` and hands the caller the same mutable object. If the caller edits the result, the cache changes too, and every later call for that range returns the edited data. The specification says that the log is fixed after construction. `ViolationLog` builds a new dictionary each time, so the two classes stop agreeing.
- **Minimal input:**

```python
log = ManyQueryViolationLog([(1, "spam", "2026-03-01")])
first = log.unique_pins_per_policy_in_range("2026-03-01", "2026-03-01")
first["spam"] += 10
log.unique_pins_per_policy_in_range("2026-03-01", "2026-03-01")
```

- **Wrong output:** The last call returns `{"spam": 11}`.
- **Right output:** The last call returns `{"spam": 1}`.
- **Caught by:** silent: no existing test catches it. The test `test_caller_edits_and_queries_do_not_change_the_log` edits only the input list, and it never edits a returned result.
- **Fix:** Return a copy. Removing the cache is also a correct fix, because the task does not ask for one.

```diff
-        return self._breakdown_cache[key]
+        return dict(self._breakdown_cache[key])
```

- **Why an LLM makes this mistake:** "Many queries" suggests a cache, and the check, fill and return pattern is common in training code. That pattern is safe for integers and strings, but it shares state when the value is a dictionary.
- **Missing test:** Add this method to `PinLogCases`, so that it runs against both pin classes.

```python
def test_editing_a_result_does_not_change_later_answers(self):
    log = self.log_class([(1, "spam", "2026-03-01")])
    first = log.unique_pins_per_policy_in_range("2026-03-01", "2026-03-01")
    first["spam"] += 10
    self.assertEqual(
        log.unique_pins_per_policy_in_range("2026-03-01", "2026-03-01"),
        {"spam": 1},
    )
```

**Also worth saying:** The cache has no size limit, so a long-running process that sees many different ranges keeps growing. This is a design concern, and it does not count as one of the 3 bugs.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the broken rule.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a correct small fix, with the missing test for Bug 3 or the name of a covering test for Bugs 1 and 2.

| Total | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate found the silent bug and proved it. |
| 6 to 7 | This is a pass. It usually means that Bugs 1 and 2 are complete and Bug 3 is missing or unproven. |
| 3 to 5 | This is borderline. The candidate probably relied on the failing tests and did not explain the causes. |
| 0 to 2 | Read the assumptions in question.md again, and repeat the card on another day. |

Take away 1 point for each false claim that the candidate states as a proven bug, and do not go below 0.
