# a007 AI review answers

Finish the review before you read this file. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent.

**Bug 1:** `minutes_to_rot`, line 123, counts one minute too many.

- **What is wrong:** The loop runs while the frontier is not empty. The last oranges to rot form one more frontier, so the loop runs again, rots nothing and still adds a minute. A grid with rotten oranges and no fresh ones also reports 1.
- **Minimal input:** `minutes_to_rot([[2]])` returns 1, and the right output is 0. In the same way, `minutes_to_rot([[2, 1]])` returns 2, and the right output is 1.
- **Caught by:** Four tests in `RottingOranges` fail. They are `test_examples`, `test_no_fresh_orange`, `test_two_starts_and_input_unchanged` and `test_random_against_simulation`.
- **Fix:** Stop as soon as no fresh orange is left.

```diff
-    while frontier:
+    while fresh and frontier:
```

- **Why an LLM makes this mistake:** `while queue` is the usual BFS loop, and it is right when the search only marks cells. Counting levels needs a different stop rule, and the usual loop hides that difference.

**Bug 2:** `_find_cells`, line 54, lists cells in column-major order, which breaks the tie rule in `nearest_warehouse_by_drop_off`.

- **What is wrong:** The outer loop of the comprehension runs over columns. The search keeps the source that is listed first when two are equally near, so ties go to the smallest column. Assumption 8 in `question.md` asks for the smallest row first and then the smallest column. The distances and the total stay right, so only the report shows the error.
- **Minimal input:** `nearest_warehouse_by_drop_off([".W", "WD"])` returns `{(1, 1): (1, (1, 0))}`. The right output is `{(1, 1): (1, (0, 1))}`.
- **Caught by:** Two tests in `PerDropOffReport` fail. They are `test_tie_prefers_smallest_row_then_column` and `test_random_against_brute_force`.
- **Fix:** Scan the rows in the outer loop.

```diff
-    return [(r, c) for c in range(cols) for r in range(rows) if grid[r][c] == symbol]
+    return [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == symbol]
```

- **Why an LLM makes this mistake:** The helper looks like a plain lookup whose order does not matter. The tie rule depends on that order, but the two pieces of code are far apart. The docstring of the public function states the right rule, so the code looks checked.

**Bug 3:** `_search`, lines 67 and 69, uses a list as the queue, so the search is no longer linear.

- **What is wrong:** `queue.pop(0)` moves every remaining item one place to the left. One pop costs time in proportion to the queue length. With many warehouses the queue holds a large share of the grid, so the time grows toward $O((MN)^2)$. The docstring promises $O(MN)$, and `question.md` allows a 1000 by 1000 grid.
- **Minimal input:** Use a checkerboard of `W` and `D` cells. The returned total is right, and the running time is the wrong output. One run on one laptop gave these times:

| Grid | Total | Candidate | With the fix |
|---|---|---|---|
| 400 by 400 | 80,000 | 1.53 s | 0.13 s |
| 800 by 800 | 320,000 | 23.09 s | 0.66 s |
| 1000 by 1000 | 500,000 | 56.52 s | 1.06 s |

  From 400 to 800, the grid has 4 times as many cells. The candidate takes about 15 times as long, and the fixed code takes about 5 times as long.
- **Caught by:** silent: no existing test catches it. The largest tests use a 250 by 250 grid with one warehouse or one row of warehouses, so the queue stays short.
- **Fix:** Use a deque, which removes the first item in constant time.

```diff
+from collections import deque
 from collections.abc import Iterable, Iterator, Sequence
...
-    queue = list(reached)
+    queue = deque(reached)
     while queue:
-        cell = queue.pop(0)
+        cell = queue.popleft()
```

- **Why an LLM makes this mistake:** `list.pop(0)` reads like a queue operation and gives right answers on every small example. Many short tutorials use it, and nothing in the output shows the cost.
- **Missing test:** This method fails on the candidate and passes after the fix. Add `import time` at the top of the test file. The failing run took about 23 seconds, and the passing run took less than 1 second. The limit of 8 seconds leaves room for a slower machine.

```python
    def test_wide_frontier_stays_linear(self):
        size = 800
        grid = [
            "".join("WD"[(r + c) % 2] for c in range(size)) for r in range(size)
        ]
        start = time.perf_counter()
        total = total_delivery_distance(grid)
        elapsed = time.perf_counter() - start
        self.assertEqual(total, size * size // 2)
        self.assertLess(elapsed, 8.0)
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and saying what is wrong.
- Give 1 point for a concrete failing input with the actual and the expected output. For Bug 3, a timing or a clear cost argument with a wide frontier counts.
- Give 1 point for a small fix that breaks nothing else.

A score of 8 or 9 is strong, and it needs the silent bug. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should practice again. Take away 1 point for each reported problem that is not real. For example, `total_delivery_distance` may return -1 at the first unreachable drop-off, because the search has already finished by then.
