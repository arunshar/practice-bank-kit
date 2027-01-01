# g126 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 16 of the 24 tests. Six of the eight failures come from Bug 1, one comes from Bug 2 and one comes from Bug 3. Fixing all three makes every test pass.

**Bug 1:** `MedianStream._rebalance`, line 96. The upper heap may hold one more value than the lower heap, and `median` does not expect that.

- **What is wrong:** `median` treats the lower heap as the one that holds the extra value when the count is odd. The size test for the upper heap allows a lead of one, so the extra value can sit in the upper heap. `median` then averages two values when it should return the top of the upper heap.
- **Minimal input:** Use a `MedianStream`. Call `add(1)`, `add(2)` and `add(3)`, and then call `median()`.
- **Wrong output:** `median()` returns `1.5`.
- **Right output:** `median()` returns `2.0`.
- **Caught by:** `MedianTests.test_examples`, `MedianTests.test_extremes_that_close_in_on_the_middle`, `MedianTests.test_medians_can_sort`, `MedianTests.test_random_floats_and_ints`, `MedianTests.test_random_mixed_calls` and `MedianTests.test_sorted_and_reversed_arrivals`.
- **Fix:** Move a value down as soon as the upper heap is larger.

```diff
-        elif len(self._upper) > len(self._lower) + 1:
+        elif len(self._upper) > len(self._lower):
```

- **Why an LLM makes this mistake:** Two designs are common. One lets either heap lead by one and gives `median` three cases. The other lets only the lower heap lead and gives `median` two cases. The candidate joins the balancing step of the first design to the query of the second. Each half looks correct alone.

**Bug 2:** `BoundedMedianStream.kth_smallest`, line 121. A `k` of zero or below is accepted.

- **What is wrong:** The check covers only the upper end. For `k = 0`, the test `k <= seen` is already true at the first counter, so the method returns `low`, even when `low` never arrived.
- **Minimal input:** Use `BoundedMedianStream(5, 9)`. Call `add(7)`, and then call `kth_smallest(0)`.
- **Wrong output:** The method returns `5`.
- **Right output:** The method raises `ValueError`.
- **Caught by:** `KthTests.test_bad_k_changes_nothing`.
- **Fix:** Check both ends, as the two other classes do.

```diff
-        if k > self._total:
+        if not 1 <= k <= self._total:
```

- **Why an LLM makes this mistake:** The check at the top looks complete, because it covers the case that is easy to imagine. The method never reads a list with `k`, so a bad value gives a believable number and no error.

**Bug 3:** `answer_kth_calls`, line 198. The calls are read twice, but they may come from an iterator that can be read only once.

- **What is wrong:** The first loop collects the values, and it uses up an iterator. The second loop then sees no calls at all, so the function returns an empty list without an error.
- **Minimal input:** `answer_kth_calls(iter([("add", 5), ("kth", 1)]))`.
- **Wrong output:** `[]`.
- **Right output:** `[5]`.
- **Caught by:** `KnownCallsTests.test_calls_can_come_from_an_iterator`.
- **Fix:** Copy the calls into a list first.

```diff
+    calls = list(calls)
     domain = set()
```

- **Why an LLM makes this mistake:** The type hint says `Iterable`, which also covers generators. The usual examples pass a list, and a list can be read many times.

**A remark that is not a bug:** `KthSmallestStream` keeps a sorted list with `insort`. Its answers are right, but each add can shift $O(n)$ items. The statement sets no time bound for this class, so raise it as a remark about cost.

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You proved and fixed almost everything. |
| 5 to 7 | This is a passing result. Practice comparing each check with the contract. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style or cost costs nothing.
