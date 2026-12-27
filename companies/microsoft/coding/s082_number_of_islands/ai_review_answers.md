# s082 AI review answers

This is the answer key. Do not read it before you finish the card. Line numbers refer to the original `ai_candidate.py`. The original candidate passes 34 of the 42 tests.

## Bugs

**Bug 1:** `count_islands_with_grouping`, lines 135 to 139, subtracts 1 for every neighboring pair of land cells.

- **What is wrong:** The code ignores the return value of `union`. Only a call that really merges two groups may lower the count. When land forms a cycle, the last pair is already in one group, and the code still subtracts 1.
- **Minimal input:** `count_islands_with_grouping([["1","1"],["1","1"]])` returns `0`. The right answer is `1`, because the block has 4 cells and 4 pairs but only 3 merges.
- **Caught by:** `GridTests.test_source_example`, `test_several_shapes`, `test_block_with_a_cycle`, `test_island_inside_a_lake`, `test_full_grid_at_the_size_limit` and `test_random_against_brute_force`.
- **Fix:**

```diff
             if row > 0 and grid[row - 1][col] == LAND:
-                groups.union(cell, cell - cols)
-                islands -= 1
+                islands -= groups.union(cell, cell - cols)
             if col > 0 and grid[row][col - 1] == LAND:
-                groups.union(cell, cell - 1)
-                islands -= 1
+                islands -= groups.union(cell, cell - 1)
```

- **Why an LLM makes this mistake:** The sentence "each join removes one island" sounds right, and it holds for every island without a cycle. The model writes the union call and the subtraction as a familiar pair and does not check whether the call merged anything.

**Bug 2:** `counts_as_land_appears`, lines 171 to 173, joins the end of one row to the start of the next.

- **What is wrong:** The code finds neighbors with the flat index alone. The check `0 <= neighbor < total` protects the top and bottom of the map, but it does not protect the left and right sides. The cell after the last cell of a row is the first cell of the next row, and the code treats the two as neighbors.
- **Minimal input:** `counts_as_land_appears(2, 2, [(0, 1), (1, 0)])` returns `[1, 1]`. The right answer is `[1, 2]`, because the two cells touch only at a corner.
- **Caught by:** `LandAppearsTests.test_row_end_does_not_join_next_row_start` and `LandAppearsTests.test_random_against_brute_force`.
- **Fix:**

```diff
-            for neighbor in (cell - cols, cell + cols, cell - 1, cell + 1):
-                if 0 <= neighbor < total and is_land[neighbor]:
-                    islands -= groups.union(cell, neighbor)
+            for r, c in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)):
+                if 0 <= r < rows and 0 <= c < cols and is_land[r * cols + c]:
+                    islands -= groups.union(cell, r * cols + c)
```

- **Why an LLM makes this mistake:** Union-find works on flat indices, so index arithmetic looks shorter and cleaner. The range check looks like a complete bounds check, and the example in the statement does not expose the gap.

**Bug 3:** `counts_as_land_appears`, lines 155 and 166, loops over `positions` twice.

- **What is wrong:** The signature accepts any `Iterable`, and a generator is an iterable that can be read only once. The validation loop uses it up. The counting loop then sees nothing, and the function returns an empty list without any error.
- **Minimal input:** `counts_as_land_appears(1, 1, iter([(0, 0)]))` returns `[]`. The right answer is `[1]`.
- **Caught by:** silent: no existing test catches it. Every existing test passes a list, and a list can be read twice.
- **Fix:** The smallest fix copies the input first. Moving the checks into the counting loop also works, and it keeps the function to a single pass.

```diff
+    positions = list(positions)
     for row, col in positions:
         if not _is_int(row) or not _is_int(col):
```

- **Why an LLM makes this mistake:** "Validate everything first, then compute" is a common clean-code habit. The model copies the `Iterable` type hint but reasons as if the input were always a list.
- **Missing test:** Add this method to `LandAppearsTests`.

```python
    def test_positions_may_be_a_generator(self):
        positions = [(0, 0), (0, 1), (1, 2), (2, 1), (1, 1)]
        self.assertEqual(
            counts_as_land_appears(3, 3, (p for p in positions)), [1, 1, 2, 3, 1]
        )
```

## Scoring

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a small failing input with both the wrong and the right output.
- Give 1 point for a correct fix that breaks nothing else.

**Bands:**

- **8 or 9 points:** This is a strong result. The candidate found the silent bug and proved it.
- **5 to 7 points:** This is a passing result. The candidate fixed both bugs that the tests expose, and the review of the silent one was missing or incomplete.
- **4 points or fewer:** Practice again. Read each loop and ask what it assumes about its input.

**Deductions:** Take away 1 point for each false bug report that the candidate cannot prove with an input. Take away 1 point if the candidate rewrites a whole function when a small change is enough.
