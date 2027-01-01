# w075 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`. The original fails 7 of the 23 existing tests.

**Bug 1:** `sort_transformed`, line 31. The order check rejects repeated values.

- **What is wrong:** The check `value <= nums[index - 1]` demands a strictly increasing list. `question.md` says that ascending means non-decreasing, so equal neighbors are valid input.
- **Failing input:** `sort_transformed([2, 2], 1, 0, 0)` raises `ValueError`. The right answer is `[4, 4]`.
- **Caught by:** `SortTransformedTest.test_bank_examples`, `test_every_sign_of_a_and_b`, `test_repeated_results_are_all_kept` and `test_random_against_brute_force` in the same class, `AdversarialTest.test_every_short_input_and_every_k`, and `TurningPointTest.test_turning_point_on_or_beside_a_repeated_element`.
- **Fix:**

```diff
-        if index > 0 and value <= nums[index - 1]:
+        if index > 0 and value < nums[index - 1]:
```

- **Why an LLM makes this mistake:** The word "ascending" is often read as strictly increasing, and typical examples contain distinct numbers. The model adds the check for safety and does not compare it with the rule about repeats.

**Bug 2:** `smallest_transformed`, lines 86 and 87. The turning point is computed as a float.

- **What is wrong:** The expression `-b / (2 * a)` rounds to the nearest float. Above $2^{53}$ a float cannot hold every integer, so the binary search can split the input at the wrong element. The outward walk then starts in the wrong place and returns values that are not the smallest. The division also raises `OverflowError` when the quotient is too large for a float.
- **Failing input:** Let `m = 10**17 + 1`. The call `smallest_transformed([m - 1, m], 1, -2 * m, m * m, 1)` computes $(x - m)^2$ and returns `[1]`. The right answer is `[0]`. The turning point is exactly `m`, but the nearest float is `m - 1`.
- **Caught by:** `SmallestTransformedTest.test_turning_point_with_huge_values`. No other test catches it.
- **Fix:** Compare $2ax$ with $-b$, so that only integers are used.

```diff
-        vertex = -b / (2 * a)
-        right = bisect_left(range(size), vertex, key=element)
+        right = bisect_left(range(size), -b, key=lambda index: 2 * a * element(index))
```

- **Why an LLM makes this mistake:** The formula $-b/(2a)$ is the textbook answer for the turning point, so the model copies it directly. It gives correct results for small numbers, and the statement that answers must be exact for integers of any size is easy to miss.

**Bug 3:** `sort_transformed`, lines 40 and 48. The merge is quadratic in the worst case.

- **What is wrong:** `values.pop(0)` shifts every remaining element of the list by one place, so one call takes $O(n)$ time. About half of the elements leave from the front when the turning point is near the middle. The total is then $O(n^2)$, but the task requires $O(n)$. The returned values are correct, so only the running time shows the bug.
- **Failing input:** Use `nums = range(-n // 2, n // 2)` with `a = 1`, `b = 1` and `c = 0`. The wrong result is the growth in time. In four runs for this bank, going from 25,000 to 100,000 elements made the call about 10 to 20 times slower. The right growth is about 4 times.
- **Caught by:** silent: no existing test catches it. `SortTransformedTest.test_long_input` uses 200,001 elements and becomes slower by a few seconds, but it checks only the values and still passes.
- **Fix:** Use a `deque`, which removes an element from either end in constant time. Two index pointers into the list also work.

```diff
 from bisect import bisect_left
+from collections import deque
 from collections.abc import Sequence
```

```diff
-    values = [(a * x + b) * x + c for x in nums]
+    values = deque((a * x + b) * x + c for x in nums)
```

```diff
-                result.append(values.pop(0))
+                result.append(values.popleft())
```

```diff
-            result.append(values.pop(0))
+            result.append(values.popleft())
```

The last two changes are the same edit in the two loops. A `deque` has no `pop(0)`, so a loop that you miss raises `TypeError`.

- **Why an LLM makes this mistake:** Taking items from both ends with `pop(0)` and `pop()` is short and reads like the two-pointer idea. The model counts the loop steps and forgets the cost that is hidden inside one list method.
- **Missing test:** Add this method to a `unittest.TestCase` class in `test_solution.py`, and add `import time` at the top. The input grows 8 times, so linear work grows about 8 times and quadratic work grows about 64 times. The limit of 24 leaves room for timing noise on both sides.

```python
def test_running_time_grows_linearly(self):
    def best_time(size, a):
        nums = range(-size // 2, size // 2)
        times = []
        for _ in range(3):
            start = time.perf_counter()
            sort_transformed(nums, a, 1, 0)
            times.append(time.perf_counter() - start)
        return min(times)

    for a in (-1, 1):
        with self.subTest(a=a):
            self.assertLess(best_time(200_000, a), 24 * best_time(25_000, a))
```

**Code that is correct:** These parts may look wrong, but they are not bugs.

- The `else` side of the sign test in `sort_transformed` also handles `a = 0`. The results of a straight line are monotone, so the largest remaining value is at one end.
- `smallest_transformed` does not check the order of `nums`. `question.md` says that this function trusts the order, because a full check would read every element.
- The walks in `smallest_transformed` evaluate some elements more than once. Each step reads at most three elements, so the cost is still $O(\log n + k)$ for `a > 0` and $O(k)$ otherwise.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a concrete failing input with the wrong and right results. For Bug 3, accept a timing comparison at two sizes.
- Give 1 point for a small fix that keeps all other tests green.
- Take away 1 point for each correct part that you reported as a bug.

| Score | Meaning |
| --- | --- |
| 8 to 9 | You found all three bugs, including the silent one. This is a strong result. |
| 5 to 7 | You found the bugs that the tests show. Practice checking the cost of each library call against the required complexity. |
| 0 to 4 | Repeat the card after a few days. Compare each function with the rules in `question.md` one at a time. |
