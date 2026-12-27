# w007 AI review answers

The candidate has three planted bugs. Two of them fail existing tests, and one is silent. The inputs below avoid events at `start` except where Bug 1 needs one, so each input shows its own bug in the unmodified candidate.

**Bug 1:** `SignalHistory.value_at`, line 63 (`index = bisect_left(self._times, timestamp)`).

- **What is wrong:** An event must count at its own time, because it sets the value on `[t, next event)`. `bisect_left` counts only the events strictly before the time, so the method returns the old value. The walk also reads its starting state from `value_at(start)`, and `events_after(start)` skips the event at `start`. An event exactly at `start` is therefore lost in both `SignalConditionQuery.intervals` and `intervals_for_signals`.
- **Minimal input:** `SignalHistory([(3, 1)]).value_at(3)` returns 0, and the right output is 1. As a query, A = `[(3, 1)]`, B = `[(0, 1)]` and the range `[3, 8)` give `[]`, and the right output is `[(3, 8)]`.
- **Caught by:** `test_value_at` and `test_event_exactly_at_start_counts` catch it most directly. It also fails 12 other tests, because many inputs have an event at time 0 and a range that starts at 0.
- **Fix:**

```diff
-        index = bisect_left(self._times, timestamp)
+        index = bisect_right(self._times, timestamp)
```

The import of `bisect_left` is then unused, so remove it.

- **Why an LLM makes this mistake:** The two bisect functions differ only when the time is equal to an event time. "Find the position, then step back one" reads correctly with either name, and the model rarely traces the equal case.

**Bug 2:** `SignalConditionQuery.intervals`, lines 119 to 124 (`if time_a <= time_b: ... else: ...`).

- **What is wrong:** When both signals change at the same time, the code applies only A's event and then goes back to check the condition. That check sees a pair of values that never existed. It can split one interval in two, or it can report an interval of zero length. The k-signal function applies all events at one time together, so the two functions disagree.
- **Minimal input:** A = `[(1, 1), (5, 0)]`, B = `[(5, 1)]`, the condition `either_on` and the range `[0, 10)` give `[(1, 5), (5, 10)]`. The right output is `[(1, 10)]`. The default condition also fails. A = `[(5, 1)]`, B = `[(1, 1), (5, 0)]` and the range `[0, 10)` give `[(5, 5)]`, and the right output is `[]`.
- **Caught by:** `test_either_handover_is_one_interval` and `test_two_signals_against_brute_force`. Bug 1 also breaks both tests, so they stay red until both bugs are fixed. Example 3 of the question does not catch this bug, because A turns off first there and the false state (0, 0) does not qualify.
- **Fix:**

```diff
-            if time_a <= time_b:
+            if time_a == now:
                 a = next_a[1]
                 next_a = next(events_a, None)
-            else:
+            if time_b == now:
                 b = next_b[1]
                 next_b = next(events_b, None)
```

- **Why an LLM makes this mistake:** The `if`/`else` step is the standard merge of two sorted lists, and it is correct when the order of equal items does not matter. The model copies that pattern, but this problem needs all equal items applied before the next check.

**Bug 3:** `intervals_for_signals`, line 183 (`holds = condition(values)`).

- **What is wrong:** The type hint and the docstring promise a tuple, but the code passes its own working list. A list never equals a tuple, so a condition that compares with a tuple is always false. A condition that looks the values up in a set of tuples raises `TypeError`. The list is also shared state. A condition that stores its argument sees the stored value change later, and a condition that sorts it in place corrupts the walk.
- **Minimal input:** The signals `[(1, 1)]` and `[(2, 1), (5, 0)]`, the condition `lambda v: v == (1, 1)` and the range `[0, 8)` give `[]`. The right output is `[(2, 5)]`.
- **Caught by:** silent: no existing test catches it. The existing conditions use only `all` and `sum`, and both accept a list.
- **Fix:**

```diff
-        holds = condition(values)
+        holds = condition(tuple(values))
```

- **Why an LLM makes this mistake:** Python does not enforce type hints, and a list works with the usual conditions. The model writes the correct contract in the signature and then passes the variable that is already at hand.

This test method catches it. Add it to `FollowUpTests`:

```python
def test_condition_receives_a_tuple(self):
    signals = [SignalHistory([(1, 1)]), SignalHistory([(2, 1), (5, 0)])]
    got = intervals_for_signals(signals, lambda v: v == (1, 1), 0, 8)
    self.assertEqual(got, [(2, 5)])
```

**Scoring:**

Give up to 3 points for each bug, for a total of 9. One point is for finding it and explaining the broken rule. One point is for a failing input with the right expected output. One point is for a correct, small fix.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. All three bugs were found, including the silent one. |
| 6 to 7 | This is a passing review. Both bugs that fail tests were proved and fixed. |
| 3 to 5 | This is a partial review. One bug was missed, or the fixes came without proof. |
| 0 to 2 | Repeat the card after you study the pitfalls in `solution.md`. |

Add a note, without points, if the candidate named a missing test for the silent bug. Take off 1 point for each reported problem that is not a real one, and for a rewrite of code that already worked.
