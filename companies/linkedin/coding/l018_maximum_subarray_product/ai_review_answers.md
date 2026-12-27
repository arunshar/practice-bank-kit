# l018 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 16 of the 23 tests. The seven failing tests come from Bugs 1 and 2, and Bug 3 is silent. `AdversarialTests.test_every_short_list_of_small_numbers` checks both functions, so it stays red until Bugs 1 and 2 are both fixed.

## The bugs

**Bug 1:** `max_product`, line 39, never counts a zero as a possible answer.

- **What is wrong:** The code splits the list at each zero and takes the best product of the nonzero runs. A subarray that contains a zero has product 0, and that beats every negative product. The code returns 0 only when the list has no nonzero value at all, through `default=0`.
- **Minimal input:** `max_product([-1, 0])`
- **Wrong output:** `-1`
- **Right output:** `0`
- **Caught by:** `MaxProductTests.test_source_example_zero_between_negatives`, `MaxProductTests.test_ones_and_minus_ones`, `MaxProductTests.test_random_against_brute_force` and `AdversarialTests.test_every_short_list_of_small_numbers`
- **Fix:** The list is not empty, so it holds a nonzero run or a zero. `run_bests` is therefore never empty after this change.

```diff
-    return max(run_bests, default=0)
+    if 0 in nums:
+        run_bests.append(0)
+    return max(run_bests)
```

- **Why an LLM makes this mistake:** "Split at zeros, then solve each run" is a standard plan, and it treats a zero only as a separator. The `default=0` looks like zero handling, so the code seems to cover the case. Most examples have a positive answer, which hides the gap.

**Bug 2:** `max_product_range`, line 68, picks the largest start when two windows tie.

- **What is wrong:** Python compares the tuples `(product, start)` from left to right. When the products are equal, `max` prefers the larger start. The question asks for the smallest one. The check against `best_start` below cannot repair this, because the smaller start is already lost.
- **Minimal input:** `max_product_range([1, 4])`
- **Wrong output:** `(4, 1, 1)`
- **Right output:** `(4, 0, 1)`
- **Caught by:** `MaxProductRangeTests.test_tie_prefers_smallest_start`, `MaxProductRangeTests.test_zero_reaches_back_to_the_first_position`, `MaxProductRangeTests.test_random_against_brute_force` and `AdversarialTests.test_every_short_list_of_small_numbers`
- **Fix:**

```diff
-        product, high_start = max(windows)
+        product, high_start = max(windows, key=lambda window: (window[0], -window[1]))
```

- **Why an LLM makes this mistake:** Taking `max` and `min` of the same tuples looks symmetric. The tie order is right for `min` and wrong for `max`, and nothing in the line shows the difference.

**Bug 3:** `_window_product`, line 44, called from `max_product_range` at line 65, makes the function quadratic.

- **What is wrong:** The loop calls the helper three times for each end position. Each call copies a slice and multiplies all of it again. When the windows are long, the total work grows with the square of the list length. The module docstring promises linear time, so the code breaks its own promise. The returned values are correct.
- **Minimal input:** `max_product_range([1] * n)`. Even a small `n` shows the extra work, because the original code makes about `n * n / 2` multiplications. After the fix for Bug 2 alone, it makes about `n * n`, because both stored starts then stay at 0.
- **Wrong output:** The answer `(1, 0, 0)` is right, but the time is wrong. In one run on a laptop, the call took about 0.07 s for `n = 5000`, 0.27 s for `n = 10000` and 1.5 s for `n = 20000`.
- **Right output:** The answer is the same `(1, 0, 0)`, and the time doubles when `n` doubles. The fixed loop took about 0.005 s for `n = 20000`.
- **Caught by:** silent: no existing test catches it. The longest list that a test passes to `max_product_range` has 2,003 elements, and no test measures the work. `test_longest_input` calls only `max_product`.
- **Fix:** Keep the two previous products next to their starts, and multiply once per window. The factor 1 stands for the window that starts at `end`. Delete `_window_product` and the import of `prod`, because nothing uses them after this change.

```diff
     high_start = low_start = 0
+    high = low = nums[0]
...
         windows = [
-            (_window_product(nums, start, end), start)
-            for start in (high_start, low_start, end)
+            (previous * nums[end], start)
+            for previous, start in ((high, high_start), (low, low_start), (1, end))
         ]
         product, high_start = max(windows)
-        _, low_start = min(windows)
+        high = product
+        low, low_start = min(windows)
```

- **Why an LLM makes this mistake:** A small helper with a clear name reads well, and storing only the starts looks like less state to manage. The loop shows no second loop, so the cost is hidden inside a slice and a library call.

This test catches Bug 3. It counts multiplications, so it does not depend on the speed of the machine. Add it to a `unittest.TestCase` class in `test_solution.py`.

```python
def test_range_uses_linear_number_of_multiplications(self):
    calls = 0

    class CountingInt(int):
        def __mul__(self, other):
            nonlocal calls
            calls += 1
            return CountingInt(int(self) * int(other))

        __rmul__ = __mul__

    size = 2000
    nums = [CountingInt(1) for _ in range(size)]
    self.assertEqual(max_product_range(nums), (1, 0, 0))
    self.assertLessEqual(calls, 10 * size)
```

## Code that looks suspicious but is correct

- `max_product` checks only prefixes and suffixes of each run. This is enough for nonzero integers, because each one has size at least 1. It would fail for fractions such as 0.5.
- `_runs_without_zeros` starts a new list after each `yield`, so the runs do not share state.
- `min(windows)` already prefers the smaller start on a tie, so it needs no key.
- The best answer changes on an equal product only when the start is smaller. The end only grows, so the smallest end is kept.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output. For Bug 3, accept timings at two sizes or a count of the multiplications.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You probably fixed what the tests showed and missed part of Bug 3. |
| 3 to 5 | You need more practice. Work out the tie order and the cost of each helper by hand. |
| 0 to 2 | Read `question.md` again, then repeat the card on another day. |

Take away 1 point for each correct piece of code that you reported as a bug. Stopping when the test suite turns green is the main trap here, because Bug 3 remains after that.
