# w005 AI review answers

Do not read this file before you finish the card in `ai_review.md`.

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The unchanged candidate passes 27 of 33 tests.

**Bug 1:** `_ordered`, lines 59 and 60. The `"input_order"` tie rule is accepted, but it behaves exactly like `"open_first"`.

- **What is wrong:** The code picks `END` as the first action for `"end_first"` and `OPEN` for everything else. Entries at equal times are therefore reordered under `"input_order"`, although the statement says that they keep the order of the input list. The error reaches both `is_vehicle_ready` and `find_problems`.
- **Minimal input:** `is_vehicle_ready([["open", 1, "oil"], ["end", 5, "oil"], ["open", 5, "oil"], ["end", 9, "oil"]], tie_rule="input_order")`
- **Wrong output:** `False`
- **Right output:** `True`
- **Opposite error:** `[["end", 5, "oil"], ["open", 5, "oil"]]` with `"input_order"` returns `True`, and the right answer is `False`.
- **Caught by:** `TestTies.test_touching_jobs`, `TestTies.test_zero_length_job` and `TestRandom.test_against_brute_force`.
- **Fix:** Sort by time alone for this rule. Python's sort is stable, so ties keep their input order.

```diff
-    first = END if tie_rule == "end_first" else OPEN
-    log.sort(key=lambda entry: (entry[1], entry[0] != first))
+    if tie_rule == "input_order":
+        log.sort(key=lambda entry: entry[1])
+    else:
+        first = END if tie_rule == "end_first" else OPEN
+        log.sort(key=lambda entry: (entry[1], entry[0] != first))
```

- **Why an LLM makes this mistake:** Two of the three rules are mirror images, so a two-way expression looks complete. The third name passes validation, and nothing in the output shows that its rule was dropped.

**Bug 2:** `ready_at`, line 120. A job still counts as active at its own end time.

- **What is wrong:** A job is active from its open time up to, but not including, its end time. An end at time `t` must count as finished for a query at `t`. `bisect_left` counts only the ends strictly before `t`, so the code treats the period as closed on both sides.
- **Minimal input:** `ready_at([["open", 1, "oil"], ["end", 4, "oil"]], [4])`
- **Wrong output:** `[False]`
- **Right output:** `[True]`
- **Caught by:** `TestReadyAt.test_boundaries`, `TestReadyAt.test_touching_jobs_leave_no_gap` and `TestRandom.test_queries_against_direct_check`.
- **Fix:** Use `bisect_right` for both lists. The `bisect_left` import is then unused, so remove it too.

```diff
-        closed = bisect_left(stops, query)
+        closed = bisect_right(stops, query)
```

- **Why an LLM makes this mistake:** Many interval problems use closed intervals, and there the pair `bisect_right` for starts and `bisect_left` for ends is correct. The model repeats that familiar pair and does not check the interval rule of this statement.

**Bug 3:** `ReadinessTracker.record`, line 136. The clock check is skipped when the last entry was at time 0.

- **What is wrong:** `if self._last_time and ...` is meant to skip the check before the first entry, when the value is `None`. The integer 0 is also falsy, so an entry at time 0 turns the check off for the next entry. Times may be negative, so an earlier entry is possible and must raise `ValueError`.
- **Minimal input:** Create a tracker, call `record("open", 0, "oil")`, and then call `record("end", -5, "oil")`.
- **Wrong output:** The second call is accepted, and `is_ready()` returns `True`.
- **Right output:** The second call raises `ValueError`, and `is_ready()` returns `False` because the oil job is still open.
- **Caught by:** silent: no existing test catches it. The test of rejected calls uses a last time of 5, and the random test feeds the tracker in sorted order.
- **Fix:** Compare with `None` explicitly.

```diff
-        if self._last_time and time < self._last_time:
+        if self._last_time is not None and time < self._last_time:
```

- **Why an LLM makes this mistake:** The short truth test is a common Python habit for optional values. It is safe for most objects, and it fails only for a number whose valid range includes 0.

Add this method to `TestTracker`. It fails on the candidate and passes after the fix.

```python
    def test_time_zero_still_blocks_earlier_entries(self):
        tracker = ReadinessTracker()
        tracker.record("open", 0, "oil")
        with self.assertRaises(ValueError):
            tracker.record("end", -5, "oil")
        self.assertIs(tracker.is_ready(), False)
```

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- Give 1 point for naming the wrong line and the rule that it breaks.
- Give 1 point for a small failing input with the right expected output.
- Give 1 point for a correct fix that keeps the other tests green.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug by reading the statement, and you proved it. |
| 5 to 7 | This is a passing result. You fixed the bugs that the tests show, and you should practice reading for untested cases. |
| 0 to 4 | Try the card again after you reread the Assumptions section of the question. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. The best missing-test answer names time 0 and negative times for the tracker.
