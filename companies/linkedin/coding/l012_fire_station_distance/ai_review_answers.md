# l012 AI review answers

This file is the answer key for `ai_candidate.py`. Read it only after you finish the review. Line numbers refer to the original candidate.

**Bug 1:** `full_coverage_time`, line 89 (`while frontier:`).

- **What is wrong:** The loop runs once more for the last group of covered cells. That round covers nothing new, but it still adds a minute. Every city that has a station and no unreachable home gets an answer that is one too large.
- **Minimal input:** `full_coverage_time([[0]])` returns `1`, and the right answer is `0`. In the same way, `full_coverage_time([[0, -1]])` returns `2`, and the right answer is `1`.
- **Caught by:** `CoverageTests.test_examples`, `CoverageTests.test_no_homes` and `CoverageTests.test_random_against_brute_force`.
- **Fix:**

```diff
-    while frontier:
+    while frontier and uncovered:
```

- **Why an LLM makes this mistake:** Counting search levels is the standard pattern for spreading problems. The pattern needs a second loop condition, and the version without it looks complete. The code also handles the harder `-1` case correctly, which makes the rest look safe.

**Bug 2:** `open_station`, line 151 (`if distances[nr][nc] > candidate:`).

- **What is wrong:** An unreachable home holds `-1`, which is a code and not a distance. The comparison treats it as a very small distance, so the search never enters a home that had no route before. The grid keeps `-1` for homes that the new station can reach, and the changed count is too small.
- **Minimal input:** With `grid = [[-1, -1]]`, the call `open_station(grid, 0, 0)` returns `1` and leaves `[[0, -1]]`. The right result is `2` and `[[0, 1]]`.
- **Caught by:** `DistanceTests.test_lake_ring_seals_both_sides` and `OpenStationTests.test_random_openings_match_a_fresh_answer`. The test `test_reaches_a_cut_off_home` does not catch it, because the only cut-off home there is the new station itself.
- **Fix:**

```diff
-            if distances[nr][nc] > candidate:
+            old = distances[nr][nc]
+            if old == HOME or old > candidate:
```

- **Why an LLM makes this mistake:** "Continue only where the distance gets smaller" is the usual rule, and it works when unreached cells hold infinity. This grid uses `-1` for them, and the model copies the rule without checking the code values.

**Bug 3:** `city_total`, line 125 (`prices = sum(cost_grid(city, table), [])`).

- **What is wrong:** The answer is correct, but the time is not linear. Adding lists with `sum` builds a new list for every row and copies all the earlier prices each time. With $R$ rows and $C$ columns this costs $O(R^2 C)$ time, while the task needs only $O(RC)$.
- **Minimal input:** Use a tall city with one column of stations, `[[0]] * rows`, and the table `PriceTable(100, 50, 20, 10, 130)`. The returned total is right at every size, so the wrong output here is the time. In one local run, 5,000 rows took 0.02 seconds, 40,000 rows took 0.84 seconds and 100,000 rows took 4.7 seconds. Eight times as many rows took more than 30 times as long. The right behavior is about eight times as long.
- **Caught by:** silent: no existing test catches it. The largest grid in the cost tests has three rows.
- **Fix:**

```diff
-    prices = sum(cost_grid(city, table), [])
-    total = sum(price for price in prices if price is not None)
+    total = sum(price for row in cost_grid(city, table) for price in row
+                if price is not None)
```

- **Why an LLM makes this mistake:** `sum(rows, [])` is a common short way to flatten a list of lists. It reads well and passes every small test, and the copying is hidden inside a built-in function.
- **Test that catches it:** Add this method to `CostTests` and add `import time` at the top of the file. It compares two sizes, so it does not depend on the speed of the machine.

```python
def test_city_total_scales_with_the_number_of_rows(self):
    table = PriceTable(100, 50, 20, 10, 130)

    def best_time(rows):
        city = [[0] for _ in range(rows)]
        times = []
        for _ in range(3):
            start = time.perf_counter()
            self.assertEqual(city_total(city, table), 50 * rows)
            times.append(time.perf_counter() - start)
        return min(times)

    # Eight times as many rows should take about eight times as long.
    self.assertLess(best_time(40_000), 20 * best_time(5_000))
```

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for proving it with an input, the wrong result and the right result. For Bug 3, a timing table or a clear cost argument counts.
- Give 1 point for a small and correct fix together with a test that would have caught the bug.

A score of 8 or 9 is a strong result. A score of 5 to 7 is a pass if Bug 1 and Bug 2 are both fixed. A score below 5 means that you should repeat the card. Subtract 1 point for each reported "bug" that is really correct behavior, such as the `-1` for an unreachable home. If you missed only Bug 3, practice checking the cost of every line after the tests pass.
