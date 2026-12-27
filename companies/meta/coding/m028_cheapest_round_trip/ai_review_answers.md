# m028 AI review answers

The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `cheapest_round_trip`, line 64, accepts every equal total.

- **What is wrong:** The test `total <= best_total` replaces the best trip on any tie. That is right only when the departure day is unchanged, because the return is then later. When `cheapest_day` has moved forward, the new trip has a later departure and must lose. The earliest departure is the first tie rule, and the latest return is the second.
- **Minimal input:** `cheapest_round_trip([5, 2, 9], [9, 1, 4])`. The pairs (0, 1) and (1, 2) both cost 6.
- **Wrong output:** `(1, 2)`
- **Right output:** `(0, 1)`
- **Caught by:** four tests in `BaseProblemTests`. They are `test_departure_rule_goes_before_return_rule`, `test_same_day_is_not_allowed`, `test_new_minimum_ties_the_best_total_and_then_beats_it` and `test_random_against_brute_force`.
- **Fix:**

```diff
-        if best_total is None or total <= best_total:
+        if best_total is None or total < best_total or (
+            total == best_total and best_trip is not None and cheapest_day == best_trip[0]
+        ):
```

- **Why an LLM makes this mistake:** The scan moves through the return days in order, so `<=` looks like the short way to say "take the latest return". It also passes the simple tie examples, such as all prices equal. The model checks each tie rule alone and does not check an input where the two rules disagree. The baseline compares full keys and is correct, so the two versions give different answers.

**Bug 2:** `cheapest_round_trip_with_stay`, line 119, drops a departure day one step too early.

- **What is wrong:** The test `window[0] <= j - max_stay` removes the day whose stay is exactly `max_stay`. The statement includes both ends, so that day is still legal. When `min_stay` equals `max_stay`, the window is always empty and the function finds no trip at all.
- **Minimal input:** `cheapest_round_trip_with_stay([4, 9], [9, 6], 1, 1)`
- **Wrong output:** `None`
- **Right output:** `(0, 1)`
- **Second input:** `cheapest_round_trip_with_stay([4, 4, 4], [4, 4, 4], 1, 2)` gives `(0, 1)`, and the right output is `(0, 2)`.
- **Caught by:** seven tests in `StayTests`. They are `test_example`, `test_both_limits_are_included`, `test_same_day_only`, `test_ties`, `test_equal_departures_expire_one_by_one`, `test_random_against_brute_force` and `test_long_input`.
- **Fix:**

```diff
-        while max_stay is not None and window and window[0] <= j - max_stay:
+        while max_stay is not None and window and window[0] < j - max_stay:
```

- **Why an LLM makes this mistake:** The usual sliding-window maximum problem has a window of `k` items, and its code removes the front when `front <= j - k`. Here `max_stay` is a distance and not a count, so the window holds one more day. The model copies the familiar line. The guard `if not window: continue` then hides the empty window, which would otherwise raise an `IndexError`.

**Bug 3:** `cheapest_round_trip_with_stay`, line 109, skips the check of `max_stay` when it is 0.

- **What is wrong:** The test `if max_stay and (...)` is false for `None` and also for 0. Only `None` means that there is no limit. A `max_stay` of 0 with a larger `min_stay` breaks the stay rule and must raise `ValueError`. The function returns `None` instead, which tells the caller that the limits are valid and that no trip exists. The values `0.0` and `False` also pass the type check for the same reason.
- **Minimal input:** `cheapest_round_trip_with_stay([4, 9], [9, 6], 1, 0)`
- **Wrong output:** `None`
- **Right output:** `ValueError`
- **Caught by:** silent: no existing test catches it. `test_bad_limits` tries a `max_stay` of 1, -1 and 2.0 in its bad cases, and all three values are true in Python. `test_same_day_only` uses a `max_stay` of 0, but that call is legal.
- **Fix:**

```diff
-    if max_stay and (not _is_int(max_stay) or max_stay < min_stay):
+    if max_stay is not None and (not _is_int(max_stay) or max_stay < min_stay):
```

- **Why an LLM makes this mistake:** A truth test is the short Python idiom for an optional argument, and it works for most optional types. It fails for optional numbers, where 0 is a real value. Line 119 uses `is not None` correctly, so the function looks careful.
- **Missing test:** Add this method to `StayTests`.

```python
    def test_zero_max_stay_is_still_checked(self):
        for low, high in ((1, 0), (3, 0), (0, 0.0), (0, False)):
            with self.subTest(low=low, high=high):
                with self.assertRaises(ValueError):
                    cheapest_round_trip_with_stay([1, 2, 3], [1, 2, 3], low, high)
```

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- One point is for naming the wrong line and the rule that it breaks.
- One point is for a small failing input with the wrong and the right output.
- One point is for a correct fix that keeps the other tests green.

| Points | Reading |
| --- | --- |
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 6 to 7 | This is a passing result. You handled both bugs that the tests catch, and you may have seen the third. |
| 3 to 5 | This is a borderline result. You relied on the failing tests or left a proof or a fix incomplete. |
| 0 to 2 | Repeat the card after you review `solution.md`. |

Take away one point for each reported bug that is not real, and for each fix that breaks a passing test. Add one point, up to the total of 9, if you wrote the missing test for the silent bug.
