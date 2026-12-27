# j006 AI review card, answer key

Do not read this file before you finish the review. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `next_deployment_windows`, line 112, lays out too few copies of the week.

**What is wrong:** The timeline holds weeks `-1` to `search_weeks`, so with one search week the last copy is week 1. The earliest start is below 10080, so a window can start as late as minute 20158. It can then run far past minute 20160, which is where week 2 begins. The rows of week 2 are missing there. A stretch that continues into week 2 is cut short, and a freeze in week 2 is ignored. The code can therefore lose a real window or return a window that a freeze forbids.

**Input that loses a window:** The two allowed rows meet at the week boundary and form a stretch of three minutes.

```text
rows   = ["10079,0,3,5", "10078,10080,allowed,0", "0,1,allowed,0"]
wrong  = []
right  = [[20158, 20161]]
```

**Input that returns a forbidden window:** The freeze at minute 5 repeats every week, so no full week is free.

```text
rows   = ["10079,0,10080,5", "0,10080,allowed,300", "5,6,freeze,0"]
wrong  = [[10086, 20166]]
right  = []
```

**Caught by:** `test_minimum_of_a_whole_week` and `test_part2_against_minutes`.

**Fix:**

```diff
-    stretches = _deployable(groups, range(-1, search_weeks + 1))
+    stretches = _deployable(groups, range(-1, search_weeks + 2))
```

**Why an LLM makes this mistake:** "Previous, current and next week" is the usual recipe, and it sounds complete. The model checks where windows start and forgets that a window can end up to a week later. The comment above the line repeats the same reasoning, so it looks like a justification.

**Bug 2:** `next_windows_within_week`, lines 145 and 146, ignores the strict length rule of this variant.

**What is wrong:** Variant 1 says that a clipped stretch counts only when it is strictly longer than `min_continuous_minutes`. The candidate cuts the stretch at the week boundary, but it then reuses the inclusive rule of the main version. A stretch exactly as long as the minimum wrongly gives a window.

**Minimal input:**

```text
rows   = ["0,0,60,5", "0,60,allowed,0"]
wrong  = [[0, 60]]
right  = []
```

**Caught by:** `test_within_week_is_strict` and `test_within_week_cutoff_at_or_after_the_boundary` (the case with lead 79). The random test `test_within_week_against_minutes` misses it, because its random rows do not expose a stretch of exactly the minimum length.

**Fix:**

```diff
     for start, end in intersect_intervals(stretches, [(earliest, WEEK)]):
+        if end - start <= minimum:
+            continue
         windows.extend(_cut(start, end, minimum, k - len(windows)))
```

The check belongs in this function. Changing `_cut` would break the main version, which is inclusive. The check applies once to the whole stretch, so a stretch of 120 minutes with a minimum of 60 still gives two windows.

**Why an LLM makes this mistake:** The variant changes two rules at once. The model handles the visible one, the cut at 10080, and shares a helper for the rest. The docstring mentions only the first rule, so the code and its documentation agree with each other and both miss the statement.

**Bug 3:** `subtract_intervals`, lines 178 to 187, has a hidden quadratic step.

**What is wrong:** The inner loop starts again at the first hole for every base interval. It skips all the earlier holes one by one with `continue`. With $a$ allowed intervals and $f$ freeze intervals after the unions, this costs $O(af)$ time. The required bound is $O(n \log n)$, and the sweep itself should be $O(a + f)$. The output is always correct, so only a measurement shows the problem.

**Minimal input:** Use `n` base intervals `(4i, 4i + 3)` and `n` holes `(4i + 1, 4i + 2)`. Both versions return the same `2n` intervals. The wrong result is the growth in time. One local run gave these numbers:

| n | Candidate | Fixed |
|---|---|---|
| 1000 | 0.0044 s | 0.0004 s |
| 2000 | 0.0174 s | 0.0008 s |
| 4000 | 0.0655 s | 0.0015 s |
| 8000 | 0.2505 s | 0.0045 s |

The candidate takes about four times as long when `n` doubles. Linear growth would take about twice as long.

**Caught by:** silent: no existing test catches it.

**Fix:** Keep the index of the first hole that can still matter, and never move it back.

```diff
     result: list[Interval] = []
+    first = 0
     for start, end in union_intervals(base):
+        while first < len(holes) and holes[first][1] <= start:
+            first += 1
         cursor = start
-        for hole_start, hole_end in holes:
-            if hole_end <= cursor:
-                continue
-            if hole_start >= end:
-                break
+        i = first
+        while i < len(holes) and holes[i][0] < end:
+            hole_start, hole_end = holes[i]
             if cursor < hole_start:
                 result.append((cursor, hole_start))
             cursor = hole_end
+            i += 1
+        first = max(first, i - 1)
         if cursor < end:
             result.append((cursor, end))
```

The last line uses `i - 1` because the last hole can reach into the next base interval. Setting `first = i` would fail `test_one_freeze_spans_two_windows`.

**Test that catches it:** This test counts comparisons, so it does not depend on the speed of the machine. Doubling the input should about double the count. The candidate multiplies it by almost four.

```python
class TestSweepCost(unittest.TestCase):
    def test_subtract_grows_linearly_on_sorted_input(self):
        calls = [0]

        class Counted(int):
            __hash__ = int.__hash__

            def _count(name):
                compare = getattr(int, name)

                def method(self, other):
                    calls[0] += 1
                    return compare(self, other)
                return method

            __lt__, __le__ = _count("__lt__"), _count("__le__")
            __gt__, __ge__ = _count("__gt__"), _count("__ge__")
            __eq__ = _count("__eq__")

        def cost(n):
            base = [(Counted(4 * i), Counted(4 * i + 3)) for i in range(n)]
            holes = [(Counted(4 * i + 1), Counted(4 * i + 2)) for i in range(n)]
            calls[0] = 0
            self.assertEqual(len(subtract_intervals(base, holes)), 2 * n)
            return calls[0]

        self.assertLess(cost(1000), 3 * cost(500))
```

**Why an LLM makes this mistake:** The nested loop is the shortest correct version, and the early `break` makes it look like a sweep. Small tests pass at once, and nothing in the output reveals the cost. A model rarely checks the complexity of a helper after the code works.

**Missing tests:**

1. There is no test of running time or of the number of steps in any helper.
2. There is no small, named test for a window that starts in the last minutes of the search range and needs a separate Monday row. Only the random test covers a lost window of this kind.
3. The random test for the variant should sometimes set the minimum to the exact length of a stretch.

**Scoring:** There are 3 bugs. Give one point for each part below, for 9 points in total.

1. The reviewer names the bug and points to the right function.
2. The reviewer proves it with an input and both outputs, or with a measurement for Bug 3.
3. The reviewer gives a correct fix that keeps the other tests green.

- **8 to 9 points:** This is a strong result. The reviewer checked cost as well as output.
- **5 to 7 points:** This is a passing result. The usual gap is Bug 3, because the tests are green without it.
- **0 to 4 points:** Practice the card again. Compare each rule in the statement with the line that implements it.

Take away one point for each false alarm that the reviewer defends as a bug after checking it. Add one point, up to the maximum of 9, for a useful missing test that the reviewer writes in full.
