# c001 AI review answers

Read this file only after you finish the review. The card has 3 planted bugs. The existing tests catch two of them, and one is silent.

**Bug 1:** `max_earnings`, line 49, `for _, length in gaps:`

- **What is wrong:** The loop fills gaps from left to right. The greedy method is only correct when it fills the shortest gaps first. A long gap on the left can use the budget that would have closed several shorter gaps.
- **Minimal input:** `max_earnings("10010101", 2, 10, 5)` returns 75. The right answer is 80. The gaps are 2, 1 and 1. The code fills the gap of length 2 and joins one pair of blocks, but the two gaps of length 1 join two pairs.
- **Caught by:** `TestMaxEarnings.test_added_examples`, `TestMaxEarnings.test_every_short_schedule`, `TestMaxEarnings.test_random_against_brute_force` and `TestAdversarial.test_short_gap_after_long_gaps`.
- **Fix:**

```diff
-    for _, length in gaps:
+    for _, length in sorted(gaps, key=lambda gap: gap[1]):
```

- **Why an LLM makes this mistake:** The scan returns the gaps in position order, and the loop looks like a finished greedy. Both source examples pass without the sort, because one has equal gaps and the other has a single gap. The other two functions do sort, so a quick reader assumes that this one does too.

**Bug 2:** `max_earnings_varied_wages`, line 139, `work: list[float] = [0] * (limit + 1)`

- **What is wrong:** The `work` state means that the latest day is a workday. Before day 1 no day has been worked, so this state must be impossible. A start value of 0 acts like a workday before the plan, and day 1 then collects a bonus.
- **Minimal input:** `max_earnings_varied_wages("1", 0, [10], 5)` returns 15. The right answer is 10, because day 1 never pays a bonus.
- **Caught by:** `TestVariedWages.test_small`, `TestVariedWages.test_matches_fixed_wage` and `TestVariedWages.test_random_against_brute_force`.
- **Fix:**

```diff
-    work: list[float] = [0] * (limit + 1)
+    work: list[float] = [impossible] * (limit + 1)
```

- **Why an LLM makes this mistake:** Many dynamic programs start every state at 0, and a pay of 0 before the first day sounds natural. The two start lines also look tidy when they match. The model writes the table before it asks which states can exist at the start.

**Bug 3:** `best_schedule`, lines 98 to 100, together with `_next_day_to_extend`, line 70

- **What is wrong:** The returned plan is correct, but the running time is not. Each leftover change calls `_next_day_to_extend`, which scans the list again from day 1. With `L` leftover changes this costs $O(nL)$ steps, which is $O(n^2)$ in the worst case. The module docstring promises $O(n \log n)$, and `n` can be 200,000.
- **Minimal input:** `best_schedule("1" + "0" * (n - 1), n - 1)` returns the right plan, `"1" * n`, for every `n`. The wrong output is the time. One run took about 0.8 seconds at `n = 4000` and about 3.4 seconds at `n = 8000`, so the time grows about four times when `n` doubles. The expected behavior is close to linear growth. The fixed code took about 0.05 seconds at `n = 200000` on the same machine.
- **Caught by:** silent: no existing test catches it. `TestAdversarial.test_all_functions_at_the_largest_size` does call `best_schedule` with 200,000 days, but its `k` equals the total length of the gaps. No change is left over, so the slow loop never runs.
- **Fix:** Grow the blocks in two passes, first to the right and then to the left. The helper `_next_day_to_extend` is then unused, so delete it.

```diff
-    while budget > 0:
-        days[_next_day_to_extend(days)] = "1"
-        budget -= 1
+    for day in range(1, n):
+        if budget > 0 and days[day] == "0" and days[day - 1] == "1":
+            days[day] = "1"
+            budget -= 1
+    for day in range(n - 2, -1, -1):
+        if budget > 0 and days[day] == "0" and days[day + 1] == "1":
+            days[day] = "1"
+            budget -= 1
```

- **Why an LLM makes this mistake:** A small helper with a clear name reads well, and the call site shows one short loop. The cost of the scan is hidden inside the helper. The outputs are all correct, so checks on small inputs give no warning.
- **Test that catches it:** Add this method to `TestBestSchedule`. The buggy code took about 7 seconds here, and the fixed code took a few milliseconds.

```python
def test_many_leftover_changes_are_fast(self):
    n = 20_000
    start = time.perf_counter()
    self.assertEqual(best_schedule("1" + "0" * (n - 1), n - 1), "1" * n)
    self.assertLess(time.perf_counter() - start, 1)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a proof. Bugs 1 and 2 need a concrete input with the wrong and the right output. Bug 3 needs a timing at two sizes or a step count.
- Give 1 point for a correct fix that breaks no other test.

A score of 8 or 9 is strong. A score of 5 to 7 is a pass when bug 3 is at least suspected. A score below 5 means that you should repeat the card. Take off 1 point for each correct line that you report as a bug without a failing input. The best answers also say that the tests lack a large `best_schedule` case with leftover changes.
