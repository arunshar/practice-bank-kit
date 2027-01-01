# u004 AI review answers

Read this file only after your own attempt. The candidate has 3 planted bugs. The tests catch all three. Two of them give wrong answers, and the third gives correct answers too slowly.

**Bug 1:** `IslandMap.add_land`, line 81. The code flattens the neighbor to an id without checking its row and column first.

- **What is wrong:** The step right from the last column gives the id of the first cell in the next row. The step left from the first column gives the last cell of the row above. Cells that do not touch are then joined. Looking up the id in the dictionary does not help, because the wrong id can belong to real land.
- **Minimal input:** `num_islands2(2, 2, [(0, 1), (1, 0)])` returns `[1, 1]`. The right output is `[1, 2]`. The ids of the two cells are 1 and 2.
- **Also affected:** `largest_island_sizes` returns `[1, 2]` on the same input, and the right output is `[1, 1]`. `num_islands(["01", "10"])` returns 1, and the right output is 2.
- **Caught by:** `CountTests.test_row_end_does_not_touch_the_next_row_start` names the problem directly. `test_corner_touch_does_not_join`, `test_every_order_on_a_small_map`, `test_random_against_brute_force`, `LimitTests.test_huge_map_needs_little_memory` and `FinishedGridTests.test_random` also fail, among others.
- **Fix:**

```diff
-            neighbor = (r + dr) * self._cols + (c + dc)
+            nr, nc = r + dr, c + dc
+            if not (0 <= nr < self._rows and 0 <= nc < self._cols):
+                continue
+            neighbor = nr * self._cols + nc
             if neighbor in self._parent and self._union(cell, neighbor):
```

- **Why an LLM makes this mistake:** With a full grid, a missing bounds check often crashes, so the check is a habit there. With a dictionary, a lookup of a missing id is safe, and the check looks redundant. The model drops it to make the loop shorter.

**Bug 2:** `minutes_until_all_rotten`, line 164. The counter starts at -1, and the loop adds one for each layer, including the starting layer.

- **What is wrong:** The offset is right only when the grid has at least one rotten orange. When no orange is rotten, the loop never runs and the counter stays at -1. If no orange is fresh either, the answer must be 0, because nothing is left to rot.
- **Minimal input:** `minutes_until_all_rotten([[0]])` returns `-1`. The right output is `0`. The empty grid `[]` has the same problem.
- **Caught by:** `RottenTests.test_nothing_fresh` fails on `[[0, 0]]`, `[[0]]`, `[[]]` and `[]`. `RottenTests.test_random` also fails. Both source examples pass, so they do not show this bug.
- **Fix:**

```diff
-    minutes = -1
-    while frontier:
+    minutes = 0
+    while fresh and frontier:
         minutes += 1
```

- **Why an LLM makes this mistake:** Starting at -1 is a common trick for layered search, and it gives the right answer on every normal example. The value -1 also means "impossible" here, so the wrong result looks like a deliberate one.

**Bug 3:** `IslandMap.largest`, line 92. The method scans the sizes of all islands on every call.

- **What is wrong:** The values are correct, but the cost is not. `largest_island_sizes` calls the method after each addition, so $k$ separate islands cost $1 + 2 + \dots + k = k(k+1)/2$ reads. That is $O(k^2)$ time in place of $O(k\,\alpha(k))$. With $k = 2 \cdot 10^5$ it is about $2 \cdot 10^{10}$ reads.
- **Minimal input:** Use land cells that never touch, such as `largest_island_sizes(1, 2 * k, [(0, 2 * i) for i in range(k)])`. The output is `[1] * k`, which is right. The wrong part is the time: doubling `k` makes the run about four times longer, and it should take about twice as long. One long line of land does not show the problem, because it always forms one island.
- **Caught by:** `LimitTests.test_largest_stays_fast_with_many_islands` is the only test that catches it, because it is the only one that checks the time. The test with 200,000 cells calls only `num_islands2`, and the other tests of `largest_island_sizes` use small inputs.
- **Fix:** Only the island of the new cell can grow, and no island ever shrinks. Keep a running maximum.

```diff
         self._count = 0
+        self._largest = 0
```

```diff
                 self._count -= 1
+        self._largest = max(self._largest, self._size[self._find(cell)])
         return self._count
```

```diff
-        return max(self._size.values(), default=0)
+        return self._largest
```

- **Why an LLM makes this mistake:** The sizes are already in a dictionary, so `max` over the values is one short and correct line. The model states the cost of an addition and does not add up the cost of the calls that the variant makes.
- **The test:** This is the method in `LimitTests`. It measures processor time, so other programs on a busy machine hardly change the result. The limit of 1 second leaves a wide margin on both sides. In measured runs on Python 3.14.6, the candidate took 7 to 8 seconds and the reference solution took about 0.05 seconds.

```python
    def test_largest_stays_fast_with_many_islands(self):
        k = 30_000
        positions = [(0, 2 * i) for i in range(k)]
        start = time.process_time()
        self.assertEqual(largest_island_sizes(1, 2 * k, positions), [1] * k)
        self.assertLess(time.process_time() - start, 1.0)
```

**Scoring:** Give up to 3 points for each bug, for 9 points in total.

- **Find:** 1 point for naming the function and the exact reason.
- **Prove:** 1 point for a small failing input with the wrong and the right output. For Bug 3, the input shape and the quadratic step count earn this point.
- **Fix:** 1 point for a small fix that keeps the other tests green.

A score of 8 or 9 is a strong pass. A score of 6 or 7 is a pass if Bug 3 was at least found. With any other result, repeat the card after a week. Take away 1 point for each correct piece of code that you report as a bug and cannot prove. Finding Bug 3 before you run the tests is the best sign of a senior reviewer, because every value that the code returns for it is correct. Some other tests that call `largest_island_sizes` also fail here, such as `test_corner_touch_does_not_join`. They fail only because of Bug 1, and they pass once Bug 1 is fixed.
