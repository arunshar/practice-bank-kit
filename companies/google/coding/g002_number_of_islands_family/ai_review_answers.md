# g002 AI review card: answer key

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## Bug 1: the diagonal Union-Find rewrite misses the anti-diagonal neighbor

**Bug 1:** `num_islands_uf`, line 97. With `diagonal=True` the scan adds only the up-left neighbor `(-1, -1)` to its list of already-scanned neighbors. It forgets the up-right neighbor `(-1, 1)`, which is also scanned before the current cell in row-major order. So cells that touch only through an up-right corner are never merged.

**Failing input:** `num_islands_uf([[0, 1], [1, 0]], diagonal=True)` returns `2`. The right answer is `1`, because (0,1) and (1,0) touch at a corner.

**Caught by:** `TestEdgeCases.test_checkerboard`, `TestRandomized.test_static_against_brute`, and `TestAdversarialReview.test_large_uf_and_streaming`. The diagonal examples do not catch it, because both of them run along the main diagonal, where `(-1, -1)` is enough.

**Fix:**

```diff
     neighbors = [(-1, 0), (0, -1)]
     if diagonal:
-        neighbors.append((-1, -1))
+        neighbors.extend([(-1, -1), (-1, 1)])
```

**Why an LLM makes this mistake:** The "look only backward" trick is usually taught for four-way grids, where up and left are the whole story. When the model extends it to eight directions, it adds the one diagonal that points "back and left" and stops there. The examples it pattern-matches on (a main-diagonal chain) pass, so nothing pushes it to check the fourth backward neighbor.

## Bug 2: a duplicate add-land counts a new island

**Bug 2:** `IslandCounter.add_land`, line 128. The method sets `is_land[idx] = True` and adds one to the count without first checking whether the cell is already land. On a repeated position the count goes up by one, and no union can bring it back down, because every neighbor is already in the same set. The assumptions say that a duplicate add is legal and leaves the count unchanged.

**Failing input:** `num_islands_streaming(1, 1, [[0, 0], [0, 0]])` returns `[1, 2]`. The right answer is `[1, 1]`.

**Caught by:** `TestStreaming.test_duplicate_add`, `TestAdversarialReview.test_one_by_one_streaming`, and `TestRandomized.test_streaming_against_brute`.

**Fix:**

```diff
         idx = r * self.n + c
+        if self.is_land[idx]:
+            return self.count
         self.is_land[idx] = True
         self.count += 1
```

**Why an LLM makes this mistake:** The standard textbook version of "Number of Islands II" often assumes distinct positions, so the model reproduces the happy path. Setting a boolean twice looks harmless, and the model does not notice that the `count += 1` beside it is not idempotent.

## Bug 3: a negative coordinate is accepted in the satellite query

**Bug 3:** `region_at`, line 170. The bounds check tests only the upper bounds, `r >= rows or c >= cols`. A negative coordinate passes the check, and Python's negative indexing silently reads a cell from the far end of the grid. The BFS then starts from a cell with a negative row, so it can also step into row 0 and glue the bottom row to the top row. The specification says an out-of-range coordinate raises `ValueError`.

**Failing input:** With `img = parse_image(["X.", "XX"])`, the call `region_at(img, -1, 0)` returns `{(-1, 0), (0, 0)}`, and `island_size_at(img, -1, 0)` returns `2`. The right behavior is to raise `ValueError`.

**Caught by:** No existing test catches it, so this bug is silent. `TestSatellite.test_out_of_bounds` only tries `(10, 0)`, which is past the upper bound.

**Fix:**

```diff
     rows, cols = _shape(grid)
-    if r >= rows or c >= cols:
+    if not (0 <= r < rows and 0 <= c < cols):
         raise ValueError(f"coordinate {(r, c)} is outside the image")
```

**Missing test:** Add this method to `TestSatellite` in `test_solution.py`. It fails on the candidate and passes on the reference solution.

```python
    def test_negative_coordinate_raises(self):
        img = parse_image(["X.", "XX"])
        for r, c in [(-1, 0), (0, -1), (-2, -2)]:
            with self.assertRaises(ValueError):
                region_at(img, r, c)
            with self.assertRaises(ValueError):
                island_size_at(img, r, c)
```

**Why an LLM makes this mistake:** In most languages a negative index throws, so a check on the upper bound feels complete. Python indexing wraps instead of failing, and the model carries over the habit from other languages. The common test inputs are all "too big", so the gap stays hidden.

## Scoring

**Scoring:** Count one point for each bug that you found, proved with a concrete input and the right expected output, and fixed. Add half a point for each correct "what test was missing" answer, including the new test for Bug 3.

1. **3 bugs:** strong hire signal. You read the code against the specification and did not stop when the tests went green.
2. **2 bugs:** lean hire. Most people who stop at two find Bugs 1 and 2 because the tests point at them, and they miss Bug 3 because the suite passes once those two are fixed.
3. **1 bug:** lean no hire. You probably fixed whichever test failed first and did not review the rest.
4. **0 bugs:** no hire for this round.

A bug that you name without a failing input, or fix without explaining the cause, earns half credit at most. Bug 3 is the one that separates a careful reviewer from someone who relies on the test suite.
