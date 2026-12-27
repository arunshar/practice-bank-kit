# s005 AI review answers

This is the answer key. Do not read it before you finish the card. Line numbers refer to the original `ai_candidate.py`. The original candidate passes 30 of the 34 tests.

## Bugs

**Bug 1:** `keep_k_largest`, line 82, breaks ties at the cutoff in favor of the later copy.

- **What is wrong:** The heap entry is `(value, index)`. When two values are equal, the later one has the larger entry, so it counts as the better item and pushes out the earlier one. The statement and the docstring both say that the earlier copies stay.
- **Minimal input:** `keep_k_largest([4, 9, 4], 2)` returns `[9, 4]`. The right answer is `[4, 9]`, because the first 4 must win the tie.
- **Caught by:** `KeepInOrderTests.test_tie_at_the_cutoff_keeps_exactly_k_and_the_earlier_ones` and `KeepInOrderTests.test_random_against_brute_force`.
- **Fix:** Negate the index in the key, and negate it again when you read the positions.

```diff
-        entry = (value, index)
+        entry = (value, -index)
...
-    positions = sorted(index for _, index in heap)
+    positions = sorted(-negative for _, negative in heap)
```

- **Why an LLM makes this mistake:** The pair `(value, index)` is the most common heap entry in published code, and there the index often only prevents a comparison of the payloads. The model writes the familiar pair and does not ask which copy a min-heap removes first. The result has the right length and the right values, so it looks correct unless the order around the tie is checked.

**Bug 2:** `keep_k_largest_with_ties`, lines 104 and 105, searches a list of `k` values for every item.

- **What is wrong:** The test `value in winners` scans a list, so it takes up to `k` equality checks. The whole sweep takes $O(nk)$ time, which is quadratic when `k` is a fixed share of `n`. The docstring promises expected $O(n)$ time. The returned values are correct.
- **Minimal input:** Take `nums = list(range(4000))` and `k = 2000`. The output is correct, but the sweep makes 5,999,000 equality checks. A sweep with the threshold makes 4,000 comparisons with `>=` and no equality checks. When `n` and `k` both double, the count for the candidate grows about four times.
- **Caught by:** silent: no existing test catches it. The tests for this function use at most 18 values, and the large-input tests do not call it.
- **Fix:** Compare each value with the k-th largest value.

```diff
-    winners = work[:k]
-    return [value for value in nums if value in winners]
+    threshold = work[k - 1]
+    return [value for value in nums if value >= threshold]
```

- **Why an LLM makes this mistake:** "Keep the value if it is one of the winners" reads like the statement, and `in` hides a loop in one short word. The model has just written a linear quickselect, so it repeats the linear bound in the docstring without counting the cost of the last line.
- **Missing test:** Add this method to `KeepWithTiesTests`. It counts equality checks, so it does not depend on the speed of the machine.

```python
    def test_with_ties_time_does_not_grow_with_k(self):
        class CountedEq(int):
            checks = 0
            __hash__ = int.__hash__

            def __eq__(self, other):
                CountedEq.checks += 1
                return int.__eq__(self, other)

        nums = [CountedEq(value) for value in range(4000)]
        self.assertEqual(keep_k_largest_with_ties(nums, 2000), list(range(2000, 4000)))
        CountedEq.checks = 0
        keep_k_largest_with_ties(nums, 2000)
        self.assertLess(CountedEq.checks, 5 * len(nums))
```

**Bug 3:** `rank_stores`, lines 160 to 162, removes closed stores after the best `k` are chosen.

- **What is wrong:** Under the rule `"filter"`, closed stores still enter the heap and take places there. The code drops them at the end, so the result can hold fewer than `k` stores although more open stores exist. The statement says that closed stores are removed before the ranking.
- **Minimal input:** `rank_stores([Store(4.9, 0.5, False), Store(4.5, 2.0, True)], 1)` returns `[]`. The right answer is `[Store(4.5, 2.0, True)]`.
- **Caught by:** `RankStoresTests.test_question_example` and `RankStoresTests.test_random_against_brute_force`. The method `test_k_past_the_number_of_open_stores` does not catch it, because `k` is large enough there for every store to stay in the heap.
- **Fix:** Skip closed stores in the loop, after the validation, so that a bad field in a closed store still raises `ValueError`.

```diff
         _validate_store(index, store)
-        if k == 0:
+        if k == 0 or (open_rule == "filter" and not store.is_open):
             continue
...
-    ranked = [stores[-key[3]] for key in sorted(heap, reverse=True)]
-    if open_rule == "filter":
-        ranked = [store for store in ranked if store.is_open]
-    return ranked
+    return [stores[-key[3]] for key in sorted(heap, reverse=True)]
```

- **Why an LLM makes this mistake:** One heap loop that serves all three rules looks tidy, and a filter at the end looks like a harmless last step. The two orders of work give the same answer whenever `k` covers the whole list, so a quick check with a large `k` passes.

## Scoring

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a small failing input with both the wrong and the right output. For Bug 2, accept an operation count or timings at two sizes that show the growth.
- Give 1 point for a correct fix that breaks nothing else.

**Bands:**

- **8 or 9 points:** This is a strong result. The candidate found the silent bug and proved it.
- **5 to 7 points:** This is a passing result. The candidate fixed the bugs that the tests expose, and the review of the silent one was missing or incomplete.
- **4 points or fewer:** Practice again. For each function, state the tie rule, the order of the steps and the cost of every line.

**Deductions:** Take away 1 point for each false bug report that the candidate cannot prove with an input. Take away 1 point if the candidate rewrites a whole function when a small change is enough.
