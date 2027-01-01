# s025 AI review card, answer key

Do not read this file before your timed attempt. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent.

**Bug 1:** `largest_common_moment_team_size`, line 102.

- **What is wrong:** The events are pairs of a time and a change, and a plain sort orders equal times by the change. The change -1 comes before +1, so the sweep handles departures before arrivals at the same moment. That treats each shift as if its end did not belong to it, but the statement says that both endpoints do.
- **Minimal input:** Call `largest_common_moment_team_size([1, 3], [3, 5])`.
- **Wrong output:** The call returns 1. The call with `[4]` and `[4]` even returns 0, because the only employee leaves before arriving.
- **Right output:** The first call returns 2, because both employees are present at time 3. The second call returns 1.
- **Caught by:** `CommonMoment.test_examples`, `CommonMoment.test_source_examples_have_smaller_answers`, `CommonMoment.test_random_against_brute_force` and `BaseProblem.test_source_limits`.
- **Fix:**

```diff
-    events.sort()
+    events.sort(key=lambda event: (event[0], -event[1]))
```

- **Why an LLM makes this mistake:** The sweep with +1 and -1 events is a common pattern for meeting rooms, where a meeting that ends at 3 frees the room for one that starts at 3. The plain sort is right there. The model reuses the pattern and does not check it against the inclusive endpoints here.

**Bug 2:** `largest_team_size_min_shared`, lines 86 to 88.

- **What is wrong:** The code moves every end back by `min_shared`, but it never removes the shifts that are shorter than `min_shared`. Such a shift cannot share enough time with anybody. After the move its end lies before its start, and it is still counted as a member. The docstring has the same gap, because its condition compares each shift only with the other one and leaves out the length of each shift.
- **Minimal input:** Call `largest_team_size_min_shared([0, 4], [10, 5], 2)`.
- **Wrong output:** The call returns 2.
- **Right output:** The call returns 1. The shift `[4, 5]` lasts one unit, so it cannot share two.
- **Caught by:** `MinimumShared.test_short_window_inside_a_long_one` and `MinimumShared.test_random_against_brute_force`.
- **Fix:**

```diff
-    shifted_ends = [end - min_shared for end in end_times]
+    kept = [
+        (start, end - min_shared)
+        for start, end in zip(start_times, end_times)
+        if end - start >= min_shared
+    ]
     # One person is always a valid team.
-    return max(1, max(_sizes_by_core(start_times, shifted_ends)))
+    starts = [start for start, _ in kept]
+    shifted_ends = [end for _, end in kept]
+    return max(_sizes_by_core(starts, shifted_ends), default=1)
```

- **Why an LLM makes this mistake:** Moving the ends is a neat reduction to the base problem, and it is correct for every pair of long shifts. The model does not check that the moved shifts are still legal input for the helper. The final `max(1, ...)` also hides the zero and negative counts that would have shown the problem.

**Bug 3:** `largest_team`, line 61.

- **What is wrong:** The generator calls `max(sizes)` again for every core that it tests. Each call scans the whole list, so the search takes $O(n^2)$ time when the first best core sits near the end of the input. The returned value is correct. The docstring promises $O(n \log n)$, and the statement asks for a few seconds at 200,000 employees.
- **Minimal input:** The smallest input that shows the shape is `largest_team([0, 3, 0], [1, 4, 6])`, where the best core is last. It returns `(2, [0, 1, 2])`, which is right, but it calls `max(sizes)` 3 times. The same shape with 40,000 employees makes the cost visible.
- **Wrong output:** The search calls `max(sizes)` 40,000 times on a list of 40,000 items. The call took more than 20 seconds in a check on one laptop, and 200,000 employees need about 25 times as much work.
- **Right output:** The same team comes back after one call to `max(sizes)`. The fixed code took about 0.03 seconds on the same laptop.
- **Caught by:** silent: no existing test catches it. The large tests call only the other three functions, and every test of `largest_team` uses at most 9 employees.
- **Fix:**

```diff
-    core = next(i for i, size in enumerate(sizes) if size == max(sizes))
+    core = sizes.index(max(sizes))
```

- **Why an LLM makes this mistake:** The line reads like the statement, "the first index whose size is the largest", and it gives the right answer on every input. The cost of `max` is hidden inside a condition, and small examples never show it.
- **Test that catches it:** Add the method to `NamedTeam`, and add `import time` at the top of the file. The best core is last, so the search cannot stop early. The limit of 2 seconds is far above the time of the fixed code.

```python
def test_large_input_with_the_best_core_last(self):
    n = 40_000
    starts = [3 * i for i in range(n - 1)] + [0]
    ends = [3 * i + 1 for i in range(n - 1)] + [3 * n]
    began = time.perf_counter()
    core, members = largest_team(starts, ends)
    elapsed = time.perf_counter() - began
    self.assertEqual(core, n - 1)
    self.assertEqual(members, list(range(n)))
    self.assertLess(elapsed, 2.0)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find and prove (1 point):** The candidate names the faulty line and gives a concrete input with the wrong and the right result. For Bug 3, an input shape that puts the best core last, together with a count of the work, counts as proof.
- **Fix (1 point):** The change is correct and small, and it breaks no other test. For Bug 2, removing short shifts must still leave an answer of 1 when no shift remains. Give half a point if that case crashes or returns 0.
- **Explain and test (1 point):** The candidate says why the code is wrong and names a test that would catch it.

| Points | Reading |
|---|---|
| 8 to 9 | Strong. The silent bug was found and proved. |
| 5 to 7 | Good. Both bugs that the tests catch were handled well. |
| 3 to 4 | Mixed. The candidate leaned on the failing tests and explained little. |
| 0 to 2 | Practice again after you review `solution.md`. |

Take away 1 point for each correct piece of code that is reported as a bug without a failing input. A likely false alarm is `_sizes_by_core`, which uses `bisect_right` for the starts and `bisect_left` for the ends. The two sides must differ because the endpoints are inclusive. The helper also adds no 1 for the core, because the core is already in the count.
