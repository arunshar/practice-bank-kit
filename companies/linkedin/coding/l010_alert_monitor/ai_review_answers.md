# l010 AI review answers

This is the answer key for `ai_candidate.py`. The file has three planted bugs. The tests catch two of them, and one is silent. With only the two caught bugs fixed, all 37 tests pass and the silent bug is still there.

**Bug 1:** `AlertMonitor.record_alert`, line 107, treats minute 0 as if it were not set.

- **What is wrong:** `_first_minute` starts as `None`, and the code tests it with `if not self._first_minute`. The value 0 is also falsy. When the first alert falls in minute 0, the next alert in a later minute overwrites the first minute. The earliest minutes then disappear from the result, and every index shifts.
- **Minimal input:** Record `(0, "LOW")` and `(60, "LOW")`, then call `detect_alert_volume_spike()`.
- **Wrong output:** `[-1]`
- **Right output:** `[-1, -1]`
- **Caught by:** `ExampleTests.test_our_example`, `ExampleTests.test_source_volume_example`, `MonitorTests.test_open_minute_keeps_growing`, `MonitorTests.test_silent_minutes_and_later_queries`, `MonitorTests.test_only_the_last_15_minutes` and `MonitorTests.test_silent_week_is_padded_with_zeros`.
- **Fix:**

```diff
-        if not self._first_minute:
+        if self._first_minute is None:
             self._first_minute = minute
```

- **Why an LLM makes this mistake:** `if not x` is a very common Python idiom for "x is not set". It is safe for most objects, and it fails only when 0 is a valid value. The code looks normal, and it works for any stream that starts after the first minute.

**Bug 2:** `VolumeStream.close_minute`, line 195, returns the pairs in the wrong order.

- **What is wrong:** The stack gives up its newest minute first, so `settled` is built in decreasing order of `earlier_minute`. The statement asks for increasing order. The pairs themselves are correct.
- **Minimal input:** Call `close_minute(2)`, `close_minute(1)` and then `close_minute(3)`.
- **Wrong output:** The last call returns `[(1, 2), (0, 2)]`.
- **Right output:** The last call returns `[(0, 2), (1, 2)]`.
- **Caught by:** `StreamTests.test_answers_arrive_in_order` and `StreamTests.test_random_against_brute_force`.
- **Fix:**

```diff
         self._stack.append((minute, volume))
+        settled.reverse()
         return settled
```

- **Why an LLM makes this mistake:** The list version writes each answer into a slot by index, so the pop order does not matter there. The model adapts that loop for the stream variant and does not notice that the pop order is now visible to the caller.

**Bug 3:** `AlertHistory.record_alert`, lines 153 and 154, changes the history before it checks the severity.

- **What is wrong:** The timestamp goes into `self._times` first. The severity is checked later, inside `_times_for`. A call with a bad severity does raise `ValueError`, but its timestamp stays in the history. The statement says that a rejected call leaves the object unchanged. The count is then too high and disagrees with the histogram. A later valid alert can also be refused, because the rejected time became the latest time.
- **Minimal input:** Record `(5, "LOW")`, then call `record_alert(6, "")` and catch the `ValueError`. Then call `report_alerts_last_15_min(6)`.
- **Wrong output:** `2`. A following `record_alert(5, "LOW")` also raises `ValueError`.
- **Right output:** `1`. A following `record_alert(5, "LOW")` is accepted.
- **Caught by:** silent: no existing test catches it. `HistoryTests.test_empty_and_bad_input` makes this rejected call, but afterwards it checks only the histogram. The ghost time falls in the same hour, so the histogram does not change.
- **Fix:**

```diff
     def record_alert(self, timestamp: int, severity: str) -> None:
         """Store one alert. Alerts must arrive in time order."""
+        _require_label(severity)
         _require_count(timestamp, "time")
```

- **Why an LLM makes this mistake:** The check does exist, but it sits inside a helper that looks harmless. The model confirms that a bad label raises an error and stops there. It does not ask what had already changed when the error was raised. `AlertMonitor.record_alert` in the same file does it correctly, so the variant is easy to trust.

This test method catches Bug 3. Add it to `HistoryTests`.

```python
    def test_rejected_label_changes_nothing(self):
        history = AlertHistory()
        history.record_alert(5, "LOW")
        with self.assertRaises(ValueError):
            history.record_alert(6, "")
        self.assertEqual(history.report_alerts_last_15_min(6), 1)
        history.record_alert(5, "LOW")  # The latest accepted time is still 5.
        self.assertEqual(history.report_alerts_last_15_min(6), 2)
        self.assertEqual(history.report_severity_distribution(6), counts(low=2))
```

**Scoring:**

Give up to three points for each bug, for a total of nine.

- One point is for finding the bug and naming the broken rule.
- One point is for a failing input with the correct expected output.
- One point is for a small fix that breaks nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. All three bugs were found, including the silent one. |
| 5 to 7 | This is a solid result. The two bugs that the tests catch were found and fixed. |
| 3 to 4 | This is a partial result. Practice turning a failing test into a minimal input. |
| 0 to 2 | Redo the card after you review `solution.md`. |

Take away one point for each reported problem that is not a real bug, or for a rewrite of code that was already correct. A candidate who stops when the tests pass can earn at most six points, because Bug 3 is still in the code.
