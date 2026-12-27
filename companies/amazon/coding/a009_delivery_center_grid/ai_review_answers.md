# a009 AI review answers

The candidate has 3 bugs. The existing tests catch two of them, and one is silent. `practicebank test a009 --target candidate` passes 16 of 22 tests before any fix.

**Bug 1:** `best_placement`, line 39, returns the wrong cell when several cells are equally good.

- **What is wrong:** The code returns the middle of the box around the far cells. That cell is valid, but the assumptions in `question.md` ask for the valid cell with the smallest row, and then the smallest column. The docstring also leaves this rule out.
- **Minimal input:** `best_placement([[1, 0, 0, 0, 0, 0]])` returns `(2, (0, 4))`. The right output is `(2, (0, 3))`. At limit 2 the far cells are columns 3 to 5, and a center at column 3 already reaches column 5.
- **Caught by:** `test_one_span_is_one_too_wide`. The two brute-force tests, `test_every_small_grid` and `test_random_sparse_grids`, also catch it.
- **Fix:**

```diff
-    return limit, ((r_min + r_max) // 2, (c_min + c_max) // 2)
+    return limit, (max(0, r_max - limit), max(0, c_max - limit))
```

- **Why an LLM makes this mistake:** The center of a box is the natural answer to "where should the new center go". The value stays right, so the code looks finished, and the tie-break rule sits in a separate assumptions list that is easy to skip.

**Bug 2:** `_fits`, line 121, ignores parity in the Manhattan variant.

- **What is wrong:** The code uses the same span test for `(r, c)` and for the rotated coordinates `u = r + c`, `v = r - c`. A real cell needs `u` and `v` of equal parity. When both spans equal `2 * limit`, only one point `(u, v)` fits, and that point may not be a cell. The function then returns a limit that no cell can reach.
- **Minimal input:** `min_inconvenience_manhattan([[0, 0], [0, 0]])` returns `1`. The right output is `2`, because every cell has a diagonal partner at distance 2.
- **Caught by:** `test_manhattan_parity_blocks_an_exact_fit`. The tests `test_source_grid_manhattan`, `test_largest_size_without_center`, `test_every_small_grid` and `test_random_sparse_grids` also catch it.
- **Fix:** Pass `rotated` to `_fits`, and check parity when there is no slack on either axis.

```diff
-        if _fits(_far_box(dist, middle, rotated), middle):
+        if _fits(_far_box(dist, middle, rotated), middle, rotated):

-def _fits(box: Optional[Box], limit: int) -> bool:
+def _fits(box: Optional[Box], limit: int, rotated: bool) -> bool:

-    return a_max - a_min <= 2 * limit and b_max - b_min <= 2 * limit
+    a_slack = 2 * limit - (a_max - a_min)
+    b_slack = 2 * limit - (b_max - b_min)
+    if a_slack < 0 or b_slack < 0:
+        return False
+    return not rotated or a_slack > 0 or b_slack > 0 or (a_max - b_max) % 2 == 0
```

- **Why an LLM makes this mistake:** The rotation trick is well known, and it is often stated as "Manhattan becomes Chebyshev". That is true for distances between points. It does not promise that every integer point `(u, v)` is a cell, and the shared helper hides the difference.

**Bug 3:** `_distances`, line 81, takes cells from the front of a list with `pop(0)`.

- **What is wrong:** `pop(0)` moves every remaining item, so one call costs time in proportion to the queue length. The BFS queue starts with every center. On a grid with many centers the total becomes quadratic in the number of cells, which breaks the `O(n * m * log(n + m))` claim in the module docstring. The returned values stay correct.
- **Minimal input:** `min_inconvenience([[1] * 500 for _ in range(500)])` returns the right value, `0`, but it took about 4.6 seconds on the machine that built this card. The right behavior is the same `0` in linear BFS time, and the fixed code took about 0.15 seconds. At 250 x 250 the slow code took about 0.3 seconds, so four times as many cells cost about 14 times as much.
- **Caught by:** silent: no existing test catches it. The two large tests use zero centers or one center, so the queue stays empty or short.
- **Fix:**

```diff
+from collections import deque
-    queue: List[Cell] = []
+    queue = deque()
-        r, c = queue.pop(0)
+        r, c = queue.popleft()
```

- **Why an LLM makes this mistake:** `pop(0)` reads like a queue, and it appears in many short BFS examples where the input is small. The complexity claim is written from the algorithm, and nobody checks it against the container.
- **Missing test:** Add `import time` at the top of `test_solution.py`, and add this method to `SizeTests`. The 1.5 second limit leaves a wide margin on both sides of the times above, but adjust it for a much slower or faster machine.

```python
    def test_largest_size_with_many_centers(self):
        grid = [[1] * 500 for _ in range(500)]
        start = time.perf_counter()
        self.assertEqual(min_inconvenience(grid), 0)
        self.assertLess(time.perf_counter() - start, 1.5)
```

**How the fixes interact:** With only Bug 1 fixed, `test_one_span_is_one_too_wide` passes and the five tests of Bug 2 still fail. With only Bug 2 fixed, the three tests of Bug 1 still fail. With only Bug 3 fixed, the same six tests fail as before. All 22 tests pass once Bugs 1 and 2 are fixed, even though Bug 3 is still there.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the bug and its line.
- Give 1 point for a proof, which is a concrete input with the actual and the expected output. For Bug 3, a timing at two sizes or a clear cost argument counts as the proof.
- Give 1 point for a correct and small fix that breaks no other test.

A score of 8 or 9 is strong, and it needs Bug 3. A score of 5 to 7 is a pass with gaps, and it usually means that the review stopped when the tests turned green. A score of 4 or less means that you should repeat the card after a few days. Take away 1 point for each correct line that you report as a bug without a failing input.
