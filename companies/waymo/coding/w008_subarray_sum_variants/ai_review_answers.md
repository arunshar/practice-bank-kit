# w008 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. With all three bugs in place, 23 of the 29 tests pass. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `count_subarrays_with_sum`, lines 23 and 24, counts empty subarrays when `k` is 0.

- **What is wrong:** The loop stores the current prefix sum before it looks up `prefix - k`. When `k` is 0, the lookup key is the current prefix itself, so each element adds one empty run to the total. Other targets are not affected.
- **Minimal input:** `count_subarrays_with_sum([1], 0)` returns `1`. The right answer is `0`. A second example is `[0, 0, 0]` with `k = 0`, which returns `9` when the right answer is `6`.
- **Caught by:** `test_example_3_zero_target`, `test_empty_run_does_not_match_zero`, `test_long_input` and the random test `test_sum_variants`.
- **Fix:**

```diff
         prefix += value
-        counts[prefix] += 1
         total += counts[prefix - k]
+        counts[prefix] += 1
```

- **Why an LLM makes this mistake:** Both orders look natural, and they agree for every nonzero target. Many published examples use a nonzero target, so the order seems to be a matter of style.

**Bug 2:** `find_subarray_with_sum`, line 50, breaks the tie rule on the start.

- **What is wrong:** The assignment overwrites the stored position each time a prefix sum repeats. The map then holds the latest start, but the contract asks for the smallest start among the matches with the smallest end. The returned subarray still has the right sum, so a check of the sum alone does not reveal the bug.
- **Minimal input:** `find_subarray_with_sum([0, 5], 5)` returns `(1, 1)`. The right answer is `(0, 1)`. A second example is `[1, -1, 4]` with `k = 4`, which returns `(2, 2)` when the right answer is `(0, 2)`.
- **Caught by:** `test_find_tie_smallest_end_then_smallest_start`, `test_zeros_around_a_match` and the random test `test_sum_variants`.
- **Fix:**

```diff
-        start_after[prefix] = end + 1
+        start_after.setdefault(prefix, end + 1)
```

- **Why an LLM makes this mistake:** Plain assignment is the usual way to fill a map. The model repeats the tie rule in the docstring but does not connect it to the line that updates the map.

**Bug 3:** `has_subarray_with_sum`, lines 30 and 33, takes quadratic time.

- **What is wrong:** `prefixes` is a list, so `current - k in prefixes` scans it from the start. Each element can cost $O(n)$, and the whole call can cost $O(n^2)$. The module docstring promises $O(n)$ expected time, and `question.md` asks for a solution clearly faster than checking every pair of endpoints. The returned value is always correct, so this bug concerns only the running time.
- **Minimal input:** Use an input with no match and with prefix sums that are all different, such as `has_subarray_with_sum([1] * 20_000, -1)`. The answer `False` is right. One run of the candidate took about 2.4 seconds, and the fixed code took about 0.002 seconds. Timings depend on the machine. An array of 100,000 elements needs about 25 times as many comparisons as this one. An exact count also shows the problem: for 1,000 ones and `k = -1`, the list does 500,500 equality checks and the set does none.
- **Caught by:** silent: no existing test catches it. `test_long_input` does not call this function, and the other tests use short arrays.
- **Fix:**

```diff
-    prefixes = [0]
+    seen = {0}
+    prefix = 0
     for value in nums:
-        current = prefixes[-1] + value
-        if current - k in prefixes:
+        prefix += value
+        if prefix - k in seen:
             return True
-        prefixes.append(current)
+        seen.add(prefix)
     return False
```

- **Why an LLM makes this mistake:** The `in` operator looks the same for a list and a set. A list of prefix sums is also a familiar structure, and `prefixes[-1]` removes the need for a separate running sum. The code reads well, so the model states the usual $O(n)$ bound without checking the container.

**Missing test for Bug 3:** This method counts equality checks, so it does not depend on the speed of the machine. Add it to `EdgeCases` in a copy of the test file. It fails on the original candidate and passes after the fix.

```python
def test_existence_does_not_scan_all_prefixes(self):
    comparisons = 0

    class CountingInt(int):
        def __add__(self, other):
            return CountingInt(int(self) + int(other))

        __radd__ = __add__

        def __sub__(self, other):
            return CountingInt(int(self) - int(other))

        def __eq__(self, other):
            nonlocal comparisons
            comparisons += 1
            return int(self) == int(other)

        __hash__ = int.__hash__

    n = 1000
    nums = [CountingInt(1) for _ in range(n)]
    self.assertIs(has_subarray_with_sum(nums, -1), False)
    self.assertLess(comparisons, 20 * n)
```

In an interview, a simpler test is enough. Call the function on 100,000 ones with `k = -1` and say that it should finish well under a second.

**Results after a single fix:** Use this table to check your own fixes.

| Bugs fixed | Tests that still fail |
|---|---|
| None | 6 |
| Bug 1 only | 3 |
| Bug 2 only | 4 |
| Bug 3 only | 6 |
| Bugs 1 and 2 | 0, but Bug 3 remains |

The random test `test_sum_variants` fails for both Bug 1 and Bug 2, so it passes only after both fixes.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the right line and explaining the cause.
- Give 1 point for a concrete failing input with the actual and the required result. For Bug 3, a slow input with a timing or an operation count earns this point.
- Give 1 point for a correct small fix that keeps every other test green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The reviewer found all three bugs, including the silent one. |
| 5 to 7 | This is a solid review. The usual gap is Bug 3, because the tests turn green without it. |
| 3 to 4 | The reviewer relied on the failing tests and did not explain the causes well. |
| 0 to 2 | Study the prefix sum loop in `solution.md` again, and then repeat the card. |

Take away 1 point for each false alarm that the reviewer defends as a bug after checking it. For example, `longest_subarray_bounds` keeps the earliest position on purpose, and Python's `%` already gives a nonnegative remainder for a positive divisor.
