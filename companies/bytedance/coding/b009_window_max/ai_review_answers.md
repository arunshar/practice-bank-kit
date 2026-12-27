# b009 AI review card, answers

Read this file only after you finish the review. The candidate has three planted bugs. The existing tests catch two of them, and one is silent. `max_sliding_window` and `max_sliding_window_brute` are correct.

**Bug 1:** `SlidingWindowMax.push`, line 76, keeps an expired maximum for one extra step.

- **What is wrong:** The class numbers arrivals from 1, because it adds 1 to `_count` before it stores the pair. The window therefore holds arrivals `_count - k + 1` to `_count`, and arrival `_count - k` has already left. The test uses `<`, so it treats that arrival as still inside. The object can also store `k + 1` values, which breaks its docstring.
- **Minimal input:** Use `k = 1` and push `2`, then `0`. The code returns `2, 2`, and the correct answers are `2, 0`. With `k = 3` and the pushes `9, 1, 2, 3`, the last answer is `9`, and it should be `3`.
- **Caught by:** `StreamingTests.test_window_of_one_answers_at_once`, `StreamingTests.test_random_against_reference` and `AdversarialTests.test_stream_stores_at_most_k_values`. The source example as a stream still passes.
- **Fix:**

```diff
-        if self._candidates[0][0] < self._count - self._k:
+        if self._candidates[0][0] <= self._count - self._k:
```

- **Why an LLM makes this mistake:** The test `position < count - k` is correct when positions start at 0. The model mixes that familiar line with a counter that starts at 1. Each line looks normal when it is read alone.

**Bug 2:** `max_sliding_window_blocks`, line 95, skips the last block when it has fewer than `k` elements.

- **What is wrong:** The loop visits only full blocks. No window starts in a short last block, so its suffix maxima are never read. Windows do end there, so its prefix maxima are needed. Those entries still hold the raw values of `nums`.
- **Minimal input:** `nums = [0, 0, 0, 1, 0]` and `k = 3`. The code returns `[0, 1, 0]`, and the correct result is `[0, 1, 1]`. The last window is `[0, 1, 0]`, and the code reads `prefix[4] = 0` where it needs `1`. The short block must have at least two elements for the bug to show, so no array with fewer than five elements fails.
- **Caught by:** `ArrayTests.test_length_that_is_not_a_multiple_of_k`, `ArrayTests.test_random_against_reference` and `AdversarialTests.test_long_random_arrays_with_ties`. The source example still passes, although its length of 8 is not a multiple of 3.
- **Fix:**

```diff
-    for start in range(0, n - k + 1, k):
-        end = start + k
+    for start in range(0, n, k):
+        end = min(start + k, n)
```

- **Why an LLM makes this mistake:** The expression `range(n - k + 1)` appears in almost every sliding-window program, because it lists the window starts. The model reuses it for block starts, where the correct limit is `n`. It also avoids an index error, so the code looks careful.

**Bug 3:** `min_sliding_window`, line 52, has a hidden quadratic step.

- **What is wrong:** The function scans the whole window again each time the current minimum leaves. In an increasing array the minimum leaves at every step, so the time is $O((n-k+1)\,k)$. The module docstring promises $O(n)$ for this function. The returned values are always correct, so only the cost is wrong.
- **Minimal input:** `nums = list(range(8))` and `k = 4`. The code returns the correct `[0, 1, 2, 3, 4]`, but it makes 19 order comparisons. The deque version makes 7. With `nums = list(range(2000))` and `k = 1000`, the counts are 1,000,999 and 1,999. When `n` and `k` both double, the first count grows about four times and the second about two times.
- **Caught by:** silent: no existing test catches it. `ArrayTests.test_linear_number_of_comparisons` covers only the two maximum versions in `LINEAR_VERSIONS`.
- **Fix:** Reuse the linear maximum version. Its call to `_validate` keeps the same errors.

```diff
-    _validate(len(nums), k)
-    if not nums:
-        return []
-    current = min(nums[:k])
-    result: List[int] = [current]
-    for right in range(k, len(nums)):
-        if nums[right] <= current:
-            current = nums[right]
-        elif nums[right - k] == current:
-            current = min(nums[right - k + 1:right + 1])
-        result.append(current)
-    return result
+    return [-value for value in max_sliding_window([-value for value in nums], k)]
```

A second deque with the comparison flipped is also a correct fix.

- **Why an LLM makes this mistake:** Carrying one running minimum is a common shortcut, and it is fast on random data. The model describes the usual case and then states it as a worst-case bound. The code around it is linear, so the claim is easy to believe.
- **Missing test:** Add this method to `MinimumTests`. It uses `CountingInt` from `test_solution.py`. The small subclass keeps the counter working when a solution negates the values.

```python
def test_minimum_uses_a_linear_number_of_comparisons(self):
    class NegatableCountingInt(CountingInt):
        def __neg__(self):
            return NegatableCountingInt(-int(self))

    n, k = 2000, 1000
    nums = [NegatableCountingInt(value) for value in range(n)]
    CountingInt.count = 0
    self.assertEqual(min_sliding_window(nums, k), list(range(n - k + 1)))
    self.assertLessEqual(CountingInt.count, 6 * n)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the correct line and the reason that it is wrong.
- Give 1 point for a failing input with the wrong and the right output. Bug 3 needs a count, a timing or a clear worst-case argument, because its output is correct.
- Give 1 point for a correct fix that breaks nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The candidate found the silent bug and proved it. |
| 5 to 7 | This is a passing review. The candidate probably relied on the failing tests and missed the cost problem. |
| 0 to 4 | The candidate needs more practice. Repeat the card after you review the window invariant and the block method in `solution.md`. |

Take away 1 point for each reported bug that is not real, such as a claim that popping on `<=` loses equal values. Take away 1 point for replacing a whole function when a one-line fix was enough. That rule does not apply to Bug 3.
