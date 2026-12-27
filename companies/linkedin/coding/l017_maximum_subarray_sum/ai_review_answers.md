# l017 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 21 of the 26 tests. The five failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `max_subarray_range`, line 49, restarts the block when the running sum is exactly 0.

- **What is wrong:** The tie rule asks for the smallest `start`. A prefix with sum 0 does not change the total, so the block must keep it. The test `current > 0` drops that prefix and reports a later start. The sum itself is still right.
- **Minimal input:** `max_subarray_range([0, 3])`
- **Wrong output:** `(3, 1, 1)`
- **Right output:** `(3, 0, 1)`
- **Caught by:** `MaxSubarrayRangeTest.test_examples`, `MaxSubarrayRangeTest.test_ties_and_zeros`, `MaxSubarrayRangeTest.test_random_against_brute_force` and `AdversarialTest.test_every_short_list_of_small_numbers`
- **Fix:**

```diff
-        if current > 0:
+        if current >= 0:
```

- **Why an LLM makes this mistake:** Many versions of Kadane's algorithm extend only when the running sum is positive. That is correct when only the sum matters. The docstring repeats the tie rule, but the familiar loop was not adjusted to follow it.

**Bug 2:** `max_circular_subarray_sum`, line 79, uses the wrong test for a list of negative numbers.

- **What is wrong:** The special case is needed only when every entry is negative, which means that `best_max < 0`. The code tests `total < 0`. A list with a negative total can still have a good wrapping block, and the code then ignores it.
- **Minimal input:** `max_circular_subarray_sum([1, -3, 1])`
- **Wrong output:** `1`
- **Right output:** `2`, because the last 1 and the first 1 are neighbors in the circle.
- **Caught by:** `MaxCircularSubarraySumTest.test_random_against_brute_force` and `AdversarialTest.test_every_short_list_of_small_numbers`. The hand-written circular tests all pass, so read the failing input from the output of these two generated tests.
- **Fix:**

```diff
-    if total < 0:
+    if best_max < 0:
```

- **Why an LLM makes this mistake:** The model remembers that this problem has a guard for negative numbers, and `total < 0` looks like that guard. It gives the right answer for lists of only negative numbers, which is the case that the comment names.

**Bug 3:** `_NEG_INF` and `_merge`, lines 93 to 104, use a finite number as minus infinity.

- **What is wrong:** `RangeBestSum.best` starts from `_EMPTY`, whose best sum is $-10^{18}$. Python integers have no such limit, and `question.md` says that the code accepts larger integers. When the true answer is below $-10^{18}$, the placeholder wins the `max`, and the method returns a number that is not in the list.
- **Minimal input:** `RangeBestSum([-2 * 10**18]).best(0, 0)`
- **Wrong output:** `-1000000000000000000`
- **Right output:** `-2000000000000000000`. The function `max_subarray_sum([-2 * 10**18])` already returns this, so comparing the two exposes the bug.
- **Caught by:** silent: no existing test catches it. `AdversarialTest.test_integers_beyond_64_bits` covers the functions but not the class.
- **Fix:** Return the other side when one side is empty, so the placeholder never enters a comparison.

```diff
     """Combine the summaries of two adjacent stretches, left before right."""
+    if left is _EMPTY:
+        return right
+    if right is _EMPTY:
+        return left
     return _Node(
```

- **A weaker fix:** `float("-inf")` repairs the minimal input. However, adding it to an integer above about $1.8 \times 10^{308}$ raises `OverflowError`, so the exact fix is better.
- **Why an LLM makes this mistake:** A constant such as $-10^{18}$ is standard in C++ and Java segment trees, where it lies safely outside the input limits. The model carries the habit over to Python, and every input within the stated limits works.

This test catches Bug 3. Add it to `RangeBestSumTest` in `test_solution.py`.

```python
def test_integers_beyond_64_bits(self):
    big = 10**30
    index = RangeBestSum([-big, -big - 1, -big - 2])
    self.assertEqual(index.best(0, 2), -big)
    self.assertEqual(index.best(1, 2), -big - 1)
    index.set(0, -3 * big)
    self.assertEqual(index.best(0, 0), -3 * big)
```

## Code that looks suspicious but is correct

- `next(stream)` does not leak `StopIteration` for an empty input. The generator `_validated` raises `ValueError` before it ends.
- In `max_subarray_range`, the strict test `current > best_sum` is right. It keeps the smallest `end` among equal sums.
- The tree works for sizes that are not a power of two. Some inner nodes then mix entries from both ends of the list, but `best` never uses those nodes.
- `best` keeps `left` and `right` apart and passes them to `_merge` in list order, which is needed because the order matters.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You probably fixed what the tests showed and missed part of Bug 3. |
| 3 to 5 | You need more practice. Check each comparison and each constant against the assumptions. |
| 0 to 2 | Read `question.md` again, then repeat the card on another day. |

Take away 1 point for each correct piece of code that you reported as a bug. Bug 3 remains after the test suite turns green, so do not stop at that point.
