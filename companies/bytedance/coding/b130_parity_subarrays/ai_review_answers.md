# b130 AI review answer key

**Bug 1:** `longest_alternating_length`, the line `best = current = 1`.

- **What is wrong:** The running maximum starts at 1, so an empty array reports a block of length 1.
- **Input:** `longest_alternating_length([])` returns `1`. The right output is `0`.
- **Caught by:** `VariantTests.test_longest` and `RandomTests.test_against_brute_force`.
- **Fix:**

```diff
     parities = [_parity(value) for value in nums]
+    if not parities:
+        return 0
     best = current = 1
```

- **Why an LLM does this:** The common template for a longest run starts both counters at 1 because one element is always a run. The template assumes that there is at least one element.

**Bug 2:** `_parity`, the line `if not isinstance(value, int):`.

- **What is wrong:** `bool` is a subclass of `int` in Python, so `True` and `False` pass as values. The assumptions in `question.md` say that a `bool` raises `ValueError`.
- **Input:** `count_alternating_subarrays([1, True])` returns `2`. The right behavior is to raise `ValueError`.
- **Caught by:** `CountTests.test_bad_values`.
- **Fix:**

```diff
-    if not isinstance(value, int):
+    if isinstance(value, bool) or not isinstance(value, int):
```

- **Why an LLM does this:** `isinstance(value, int)` is the usual integer check, and the `bool` subclass is easy to forget. The candidate even excludes `bool` for `k` and the indices, so the check is inconsistent.

**Bug 3:** `count_alternating_in_ranges`, the `sum(...)` over `range(left, right + 1)`.

- **What is wrong:** The values are correct, but each query scans its whole range. The cost is $O(n + \sum (right - left + 1))$, which is $O(nq)$ in the worst case. With $10^5$ queries on $10^5$ elements this is about $10^{10}$ steps. The target is $O(n + q)$.
- **Input:** Take `nums = [i % 2 for i in range(100_000)]` and 1,000 copies of the query `(0, 99_999)`. Each answer of `5000050000` is correct, but the call does $10^8$ steps and takes several seconds. It should finish in well under one second.
- **Caught by:** silent: no existing test catches it.
- **Fix:** Cut only the block that holds `left`, and take the rest from prefix sums.

```diff
     lengths = _run_lengths([_parity(value) for value in nums])
+    n = len(lengths)
+    prefix = [0]
+    for length in lengths:
+        prefix.append(prefix[-1] + length)
+    run_end = [0] * n
+    for i in range(n - 1, -1, -1):
+        run_end[i] = run_end[i + 1] if i + 1 < n and lengths[i + 1] > 1 else i
     ...
-        results.append(
-            sum(min(lengths[i], i - left + 1) for i in range(left, right + 1))
-        )
+        end = min(run_end[left], right)
+        size = end - left + 1
+        results.append(size * (size + 1) // 2 + prefix[right + 1] - prefix[end + 1])
```

- **Why an LLM does this:** The `min(length, i - left + 1)` clip is short and obviously correct. The model precomputes the run lengths and treats that as enough preprocessing, without counting the work per query.
- **Test that catches it:**

```python
import time
import unittest

from solution import count_alternating_in_ranges

class RangeSpeedTest(unittest.TestCase):
    def test_many_long_ranges_are_fast(self):
        n = 100_000
        nums = [i % 2 for i in range(n)]
        start = time.perf_counter()
        answers = count_alternating_in_ranges(nums, [(0, n - 1)] * 1_000)
        elapsed = time.perf_counter() - start
        self.assertEqual(answers, [n * (n + 1) // 2] * 1_000)
        self.assertLess(elapsed, 1.5)
```

The 1.5 second limit is a wall-clock bound, so a very slow or heavily loaded machine may need a larger one.

**Scoring:**

- Give 1 point for each bug that you found by reading or testing.
- Give 1 more point for each bug that you proved with an input and the expected output. For the range queries, an input with its measured running time counts.
- Give 1 more point for each correct fix. The range fix must remove the per-query scan.
- Give 1 bonus point if you named the missing speed test for the range queries.
- The maximum is 10. A score of 8 or more is strong, 5 to 7 is fair, and below 5 means you should practice again.
