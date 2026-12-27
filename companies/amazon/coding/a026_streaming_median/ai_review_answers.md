# a026 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 20 of the 28 existing tests. The eight failures come from Bug 1 and Bug 2. Fixing only Bug 1 leaves five failures, and fixing only Bug 2 leaves six. Fixing both makes every existing test pass, although Bug 3 is still there.

**Bug 1:** `MedianStream._rebalance`, line 110. The upper heap may hold one more value than the lower heap, and `median` does not expect that.

- **What is wrong:** `median` treats the lower heap as the one that holds the extra value when the count is odd. The size test for the upper heap allows a lead of one, so the extra value can sit in the upper heap. `median` then averages two values when it should return the top of the upper heap.
- **Minimal input:** Use a `MedianStream`. Call `add(1)`, `add(2)` and `add(3)`, and then call `median()`.
- **Wrong output:** `median()` returns `1.5`.
- **Right output:** `median()` returns `2.0`.
- **Caught by:** `BaseProblem.test_medians_can_sort`, `BaseProblem.test_random_floats_and_ints`, `Factory.test_each_kind_works_through_the_interface`, `SharedBehavior.test_examples`, `SharedBehavior.test_random_mixed_calls` and `SharedBehavior.test_sorted_and_reversed_arrivals`.
- **Fix:** Move a value down as soon as the upper heap is larger.

```diff
-        elif len(self._upper) > len(self._lower) + 1:
+        elif len(self._upper) > len(self._lower):
```

- **Why an LLM makes this mistake:** Two designs are common. One lets either heap lead by one and gives `median` three cases. The other lets only the lower heap lead and gives `median` two cases. A model can join the balancing step of the first design to the query of the second. Each half looks correct alone, and the symmetric conditions look tidy.

**Bug 2:** `MostlyBoundedMedianStream.add`, line 178. A new value above the range does not mark the tails as unsorted.

- **What is wrong:** `_tails_sorted` tells `_select` whether it can skip the sort. The branch for values below the range clears the flag, and the branch for values above the range does not. The upper list then stays in arrival order until some value below the range arrives.
- **Minimal input:** Use `MostlyBoundedMedianStream(0, 9)`. Call `add(30)`, `add(10)` and `add(20)`, and then call `median()`.
- **Wrong output:** `median()` returns `10.0`.
- **Right output:** `median()` returns `20.0`.
- **Caught by:** `RangeTrackers.test_everything_outside_the_range`, `RangeTrackers.test_random_heavy_tails`, `SharedBehavior.test_examples`, `SharedBehavior.test_random_mixed_calls` and `SharedBehavior.test_sorted_and_reversed_arrivals`. The last three also fail because of Bug 1, so they stay red until both bugs are fixed.
- **Fix:** Clear the flag in both branches.

```diff
         elif value > self._high:
             self._above.append(value)
+            self._tails_sorted = False
```

- **Why an LLM makes this mistake:** The flag is an optimization that the model adds on its own. Each place that changes the data must then update the flag, and one of two similar branches is easy to miss. `Adversarial.test_tail_values_that_arrive_after_a_query` looks like the test for this case, but it passes. Its values arrive in fully reversed order, and reversing a list does not change its middle.

**Bug 3:** `make_median_tracker`, line 221. The range from 0 to 0 is treated as if no range was given.

- **What is wrong:** The test `not low and not high` is true for `None`, and it is also true for `0`. The contract allows `low` to equal `high`, so `(0, 0)` is a valid range. The caller gets an unbounded tracker that accepts values outside the promised range.
- **Minimal input:** Call `tracker = make_median_tracker(0, 0)`, then `tracker.add(5)`, and then `tracker.median()`.
- **Wrong output:** The factory returns a `MedianStream`, `add(5)` succeeds, and `median()` returns `5.0`. The call `make_median_tracker(0, 0, allow_outliers=True)` also goes wrong, because it raises `ValueError: allow_outliers needs a range`.
- **Right output:** The factory returns a `BoundedMedianStream`, and `add(5)` raises `ValueError`. With `allow_outliers=True`, it returns a `MostlyBoundedMedianStream`.
- **Caught by:** silent: no existing test catches it. The factory tests use ranges with at least one end that is not zero, and one such end is enough to take the correct path.
- **Fix:** Compare with `None`.

```diff
-    if not low and not high:
+    if low is None or high is None:
```

- **Why an LLM makes this mistake:** `if not x` is a very common short form for "x was not given" in Python code. It is wrong when `0` is a legal value. The line just above uses `is None` correctly, so the reader is likely to trust the next line too.

**Missing test:** This method goes in `Factory`. It fails on the original candidate, and it passes on `solution.py` and on the fixed candidate.

```python
    def test_range_of_only_zero(self):
        tracker = make_median_tracker(0, 0)
        self.assertIs(type(tracker), BoundedMedianStream)
        with self.assertRaises(ValueError):
            tracker.add(5)
        self.assertEqual(medians_after_each_add(tracker, [0, 0]), [0.0, 0.0])
        self.assertIs(type(make_median_tracker(0, 0, allow_outliers=True)),
                      MostlyBoundedMedianStream)
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled most of the bugs, and you should practice looking past the tests. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
