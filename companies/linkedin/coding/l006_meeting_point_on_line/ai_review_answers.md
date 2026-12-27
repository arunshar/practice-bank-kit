# l006 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## Bug 1

**Bug 1:** `_best_partition`, inner function `fill`, line 103. The search over cuts stops too early.

**What is wrong:** The docstring says that the best cuts lie in `cut_lo..cut_hi`, and both ends are included. The loop uses `min(cut_hi, mid)` as the end of a `range`, which leaves its end out. When `cut_hi < mid`, the cut at `cut_hi` is never tried. The bound `mid` is correct as an open end, because the last group must hold at least one person. The bound `cut_hi` is a closed end, so the two cannot share one `min` without an adjustment.

**Minimal input:** `place_k_points_absolute([0, 1], 2)`

- Wrong output: `(1, [0])`
- Right output: `(0, [0, 1])`

The squared version fails on the same input. It returns a total of 1/2 with the point 1/2, and the right answer is 0 with the points 0 and 1.

**Caught by:** `TestKPoints.test_examples`, `test_few_hundred_positions`, `test_medium_against_full_table` and `test_random_against_brute`, and also `TestAdversarial.test_far_position_takes_its_own_point`.

**Fix:**

```diff
-            for t in range(cut_lo + 1, min(cut_hi, mid)):
+            for t in range(cut_lo + 1, min(cut_hi, mid - 1) + 1):
```

**Why an LLM makes this mistake:** Published versions of this method use both closed and half-open bounds. A model can mix the two styles, and `min(cut_hi, mid)` looks natural. The code never crashes, because the search starts from `cut_lo`, so the result is only a worse total.

## Bug 2

**Bug 2:** `MeetingPointTracker.best`, line 197. The stream returns the wrong point when the count is even.

**What is wrong:** The heap `_high` holds the same number of positions as `_low`, or one more. Its top is the median when the count is odd. When the count is even, its top is the upper median. The question asks for the smallest optimal point, which is the lower median at the top of `_low`. The total is still right, because both medians are optimal, so a check of the total alone misses this bug.

**Minimal input:** Add 1 and then 3, and call `best()`.

- Wrong output: `(3, 2)`
- Right output: `(1, 2)`

**Caught by:** `TestTracker.test_small_stream`, `test_random_against_brute` and `test_long_sorted_streams`, and also `TestAdversarial.test_tracker_with_ties_and_negatives`.

**Fix:**

```diff
-        point = self._high[0]
+        point = -self._low[0] if len(self._low) == len(self._high) else self._high[0]
```

The total needs no change, because its formula holds for either median. Another good fix is to let `_low` hold the extra position, as `solution.py` does.

**Why an LLM makes this mistake:** The usual running-median problem averages the two middle values, so either heap may hold the extra one. The tie rule appears in the Assumptions section of the question, far from the class description. The model followed the rule in `best_meeting_point` and then dropped it in the follow-up.

## Bug 3

**Bug 3:** `_select`, line 38. The fixed pivot makes quickselect quadratic on some ordinary inputs.

**What is wrong:** The pivot is always the element in the middle of the list, and the docstring promises O(n) time. On a list that rises to a peak and then falls, the middle element is always the largest one. Each round then removes only one or two elements, so the running time is O(n^2). The answer is still correct. The functions `best_meeting_point` and `optimal_interval` are both affected, and they miss the limit of about a second for 200,000 positions.

**Minimal input:** The smallest example of the pattern is `[0, 1, 2, 1, 0]`. The first pivot is 2, the largest value, and the split removes only that one element. The output `(1, 3)` is right, so the failure shows only in the amount of work. Use the same shape with 4,001 positions, where position `i` is `2000 - abs(i - 2000)`.

- Wrong result: `_select` makes 3,005,001 calls to `<` and `>`, which is about 751 per position. Doubling the list makes this about four times as large.
- Right result: with a random pivot, the average count over 1,000 runs was about 20,000, which is about 5 per position. The largest count in those runs was 55,179. The count changes from run to run, and the test below allows 240,060. Doubling the list about doubles the expected count.

Both versions return the point 1000.

**Caught by:** silent: no existing test catches it. `test_large_inputs` uses a sorted list and a list of equal values. The middle element is a perfect pivot for the first one, and the three-way split finishes the second one in a single round.

**Fix:**

```diff
+import random
...
-        pivot = pool[len(pool) // 2]
+        pivot = random.choice(pool)
```

The docstring should then say "expected O(n) time". Sorting is also a fair fix, because it takes O(n log n) time in the worst case.

**Why an LLM makes this mistake:** A middle pivot is a well-known cure for sorted input, and it passes the usual sorted and all-equal tests. A model can then repeat the textbook O(n) claim, although that claim needs a random pivot or the median-of-medians rule.

**Test that catches it:** This test counts comparisons, so it does not depend on the speed of the machine. Put the class and the method in `test_solution.py`.

```python
class CountingInt(int):
    """An integer that counts the calls to < and >."""
    comparisons = 0

    def __lt__(self, other):
        CountingInt.comparisons += 1
        return int(self) < int(other)

    def __gt__(self, other):
        CountingInt.comparisons += 1
        return int(self) > int(other)

class TestSelectionCost(unittest.TestCase):
    def test_mountain_order_stays_linear(self):
        n = 4001
        half = n // 2
        xs = [CountingInt(half - abs(i - half)) for i in range(n)]
        CountingInt.comparisons = 0
        self.assertEqual(best_meeting_point(xs)[0], 1000)
        self.assertLess(CountingInt.comparisons, 60 * n)
```

## Scoring

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the faulty line and explaining the cause.
- Give 1 point for a concrete failing input with the expected output. For Bug 3, a slow input with a reason or a measurement counts.
- Give 1 point for a correct and small fix that passes the tests.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate found the silent bug and proved it. |
| 5 to 7 | This is a solid result. The candidate fixed both failing areas but missed or did not prove the silent bug. |
| 0 to 4 | The candidate needs more practice. Read the code against each rule in question.md before running the tests. |

**Missing tests:** A strong answer names an input order that defeats a fixed pivot. It also says that a green test run does not prove a running-time claim.

**False alarms:** Take away 1 point for each correct piece of code that the candidate reports as a bug and changes. The lower-median rank, the cap `min(k, n)` and the shorter list of points for repeated positions are all correct.
