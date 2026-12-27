# a014 AI review answers

Do not read this file before you try the card. The candidate has three planted bugs. Two of them fail existing tests, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `explore` inside `count_and_largest_area`, line 90, marks a cell when it leaves the stack and not when it enters.

- **What is wrong:** Two neighbors can both push the same unmarked cell before it is popped. The cell then comes off the stack twice, and each pop adds one to the area. The island count stays right, because every cell is still marked by the end of the search. Only islands that contain a loop of land, such as a 2 by 2 block, show the error.
- **Minimal input:** `count_and_largest_area(["11", "11"])` returns `(1, 5)`, and the right answer is `(1, 4)`.
- **Caught by:** `BatchTests.test_cases`, `test_grid_is_not_modified`, `test_large_maps` and `test_random_against_brute_force` fail only because of this bug. So does `StreamTests.test_nested_rings_and_late_joins`. `StreamTests.test_every_small_map` and `test_wide_rows_match_the_batch_answer` also catch it, but Bug 2 makes them fail too.
- **Fix:**

```diff
         area = 0
+        visited[start_r][start_c] = True
         stack = [(start_r, start_c)]
         while stack:
             r, c = stack.pop()
-            visited[r][c] = True
             area += 1
```

```diff
                 if grid[nr][nc] == LAND and not visited[nr][nc]:
+                    visited[nr][nc] = True
                     stack.append((nr, nc))
```

- **Why an LLM makes this mistake:** The recursive version marks a cell on entry, and that is correct there. The model copies the pattern into a loop, where "entry" looks like the pop. The count is still right, so the code passes the basic question and only the area follow-up breaks.

**Bug 2:** `IslandStream.add_row`, line 199, takes the largest area from the islands that touch the last row only.

- **What is wrong:** `_areas` holds only the islands on the last row, because the code drops the finished ones to save memory. The line overwrites `_largest` with the best of those. A finished island that was the largest is forgotten, so the answer can go down.
- **Minimal input:** Create `IslandStream(1)` and add the rows `1` and `0`. `largest_area()` returns 0, and the right answer is 1. With the rows `111`, `000` and `100`, the code reports the areas 3, 0 and 1, and the right answers are 3, 3 and 3.
- **Caught by:** `StreamTests.test_traces` and `test_every_prefix_against_brute_force` fail only because of this bug. `test_every_small_map` and `test_wide_rows_match_the_batch_answer` also catch it, but Bug 1 makes them fail too.
- **Fix:**

```diff
-        self._largest = max(self._areas, default=0)
+        self._largest = max(self._largest, max(self._areas, default=0))
```

- **Why an LLM makes this mistake:** The model treats the stored areas as the full state, because they look like the list of all islands. It handles the memory rule and the "so far" rule in separate steps, and it does not check that the first one breaks the second.

**Bug 3:** `IslandStream.add_row`, lines 193 to 195, searches a list to renumber the islands, so one row can cost quadratic time.

- **What is wrong:** `root not in roots` and `roots.index(root)` both scan the list. A row with $k$ separate islands costs $O(k^2)$, and $k$ can reach $n/2$ for a row of width $n$. The module docstring promises near-linear time per row. The answers are not affected. At the reported limit of 300 columns the delay is small, so the bug shows only on wide rows.
- **Minimal input:** Add the single row `"10" * (width // 2)`. The wrong behavior is the growth in running time. In one local run, going from width 2,000 to width 16,000 made the row about 60 times slower, and the row of width 16,000 took about 0.38 seconds. With the fix, the same step made it about 8 times slower, and the wide row took about 0.002 seconds. The count for width 16,000 is 8,000 in both versions.
- **Caught by:** This bug is silent: no existing test catches it. The widest stream test has 200 columns, and no test measures the time.
- **Fix:** Use a dictionary from each root to its new number. The later line that builds `_areas` still works, because a dictionary keeps its insertion order.

```diff
-        roots: list[int] = []
+        roots: dict[int, int] = {}
```

```diff
             if root not in roots:
-                roots.append(root)
-            labels[c] = roots.index(root)
+                roots[root] = len(roots)
+            labels[c] = roots[root]
```

- **Why an LLM makes this mistake:** The `in` and `index` calls are short and read well, so they look like constant work. The model spends its attention on union-find, which is the famous part, and does not check the cost of the cleanup loop.

This test catches Bug 3. It compares two widths, so the speed of the machine matters little. The width grows 8 times, so linear work gives a ratio near 8 and quadratic work gives a ratio near 64. Add `import time` at the top of `test_solution.py`, and add the method to `StreamTests`:

```python
    def test_row_cost_grows_linearly_with_the_width(self):
        def cost(width):
            best = float("inf")
            for _ in range(3):
                stream = IslandStream(width)
                start = time.perf_counter()
                stream.add_row("10" * (width // 2))
                best = min(best, time.perf_counter() - start)
            return best

        self.assertLess(cost(16_000) / cost(2_000), 24)
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the bug and its line.
- Give 1 point for proof. Bugs 1 and 2 need a failing input with the wrong and the right output. Bug 3 needs a cost argument or a measurement.
- Give 1 point for a correct small fix that keeps the other tests green.

A score of 8 or 9 is strong, and it needs Bug 3. A score of 5 to 7 is a pass if Bugs 1 and 2 are both fixed. A score below 5 means that you should practice this card again. Take off 1 point for each false alarm that you insist on after checking it. A candidate who only makes the failing tests pass can earn at most 6 points, because the tests do not show Bug 3.
