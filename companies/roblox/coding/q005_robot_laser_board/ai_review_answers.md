# q005 AI review answers

Open this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`. The candidate as shipped fails 9 of the 36 tests.

**Bug 1:** The covered-line flags act on the wrong axis. The bug is in `_longest_move`, lines 181 and 182.

- **What is wrong:** A laser on the start row makes the other cells of that row unsafe, so it blocks the moves left and right. The code sets the vertical gap to 0 instead. It makes the mirror mistake for a covered start column. The helper is shared, so both `solution` and `max_safe_steps_many` return wrong answers.
- **Minimal input:** `solution(2, 2, 1, 1, [[1, 2]])` returns 0, and the right answer is 1. Row 1 and column 2 are unsafe, so the robot can still step down to (2, 1).
- **Caught by:** Seven existing tests fail because of this bug.
  - `TestSolution.test_own_examples`
  - `TestSolution.test_unsafe_start_row_blocks_only_horizontal`
  - `TestSolution.test_unsafe_start_column_blocks_only_vertical`
  - `TestSolution.test_every_small_board_with_up_to_two_lasers`
  - `TestSolution.test_random_against_brute_force`
  - `TestMany.test_source_board`
  - `TestMany.test_random_against_brute_force`
- **Fix:**

```diff
-    vertical = 0 if row_covered else max(row - up, down - row) - 1
-    horizontal = 0 if col_covered else max(col - left, right - col) - 1
+    vertical = 0 if col_covered else max(row - up, down - row) - 1
+    horizontal = 0 if row_covered else max(col - left, right - col) - 1
```

- **Why an LLM makes this mistake:** The vertical line already uses `row`, `up` and `down`, so `row_covered` looks like the matching name. The correct line mixes row and column names, which reads like a typo. The source example has no laser on the start row or column, so it still passes.

**Bug 2:** The grid variant drops the protection of the start cell. The bug is in `max_safe_steps_grid`, lines 100 and 101.

- **What is wrong:** The function returns 0 as soon as a laser covers the start row or the start column. That is the rule for the unprotected variant. The grid variant protects the start, so a covered row still leaves the moves up and down, and a covered column still leaves the moves left and right.
- **Minimal input:** `max_safe_steps_grid(["SL", ".."])` returns 0, and the right answer is 1. The robot can step down.
- **Caught by:** `TestGrid.test_protected_start` and `TestGrid.test_random_against_brute_force` fail because of this bug. The two source examples for the grid still pass.
- **Fix:** Delete the early return. The walk never tests the start cell, so it already gives the right answer.

```diff
-    if start_row in laser_rows or start_col in laser_cols:
-        return 0
-
     best = 0
```

- **Why an LLM makes this mistake:** The unprotected variant sits just above this function and ends with the same check. A model tends to repeat a nearby pattern, and an early return looks like a harmless shortcut. The docstring calls S "the start" and never says that it is protected, so the rule was already lost there.

**Bug 3:** The many-starts variant scans a whole list for every start. The bug is in `max_safe_steps_many`, lines 156 and 157.

- **What is wrong:** `laser_rows` and `laser_cols` are sorted lists, so `row in laser_rows` is a linear scan. Each start costs O(K) time, and the total is O(K log K + QK) for K lasers and Q starts. The docstring promises O(K log K + Q log K). The answers are correct.
- **Minimal input:** This bug gives no wrong output, so the proof is a count. Use a 1000 by 1000 board with lasers at (i, i) and starts at (i, i) for every i from 1 to 1000. The candidate makes 1,022,954 comparisons on the laser numbers, and the fixed code makes 21,954. Both return a list of 1000 zeros. The test below counts these comparisons. The exact counts can change with the Python version, but the gap stays large.
- **Caught by:** silent: no existing test catches it. The boards in `TestMany` have at most 9 rows, 9 columns and 4 lasers.
- **Fix:** The two binary searches already give the answer, because a line lies on the position exactly when `i != j`. Return that flag from `_nearest_lines` and use it.

```diff
-        up, down = _nearest_lines(laser_rows, row, num_rows)
-        left, right = _nearest_lines(laser_cols, col, num_cols)
+        up, down, row_covered = _nearest_lines(laser_rows, row, num_rows)
+        left, right, col_covered = _nearest_lines(laser_cols, col, num_cols)
         answers.append(
             _longest_move(
                 (up, row, down),
                 (left, col, right),
-                row in laser_rows,
-                col in laser_cols,
+                row_covered,
+                col_covered,
             )
         )
@@
-def _nearest_lines(lines: list[int], position: int, size: int) -> tuple[int, int]:
+def _nearest_lines(lines: list[int], position: int, size: int) -> tuple[int, int, bool]:
@@
-    return before, after
+    return before, after, i != j
```

- **Why an LLM makes this mistake:** In `max_safe_steps_grid` the names `laser_rows` and `laser_cols` hold sets, and `in` is fast there. Here the same names hold lists. The `in` test looks the same in both places, and the docstring states the intended cost with confidence.
- **Missing test:** Add this method to `TestMany`. It counts comparisons, so it does not depend on the speed of the machine.

```python
    def test_each_start_uses_few_comparisons(self):
        class CountedInt(int):
            comparisons = 0
            __hash__ = int.__hash__

            def __eq__(self, other):
                CountedInt.comparisons += 1
                return int(self) == int(other)

            def __lt__(self, other):
                CountedInt.comparisons += 1
                return int(self) < int(other)

        size = 1000
        lasers = [[CountedInt(i), CountedInt(i)] for i in range(1, size + 1)]
        starts = [[i, i] for i in range(1, size + 1)]
        self.assertEqual(max_safe_steps_many(size, size, lasers, starts), [0] * size)
        self.assertLess(CountedInt.comparisons, 100 * size)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find:** Give 1 point for naming the function and the rule or the cost that it breaks.
- **Prove:** Give 1 point for a small input with the wrong and the right output. For Bug 3, a comparison count or a timing at two sizes earns the point.
- **Fix:** Give 1 point for a small correct change that adds no new failure.
- **8 to 9 points:** This is a strong result. The candidate found all 3 bugs, including the silent one, and proposed a test for it.
- **5 to 7 points:** This is a passing result. The candidate fixed both bugs that the tests catch, and may have missed the cost of the list scan.
- **0 to 4 points:** This needs more practice. Read `question.md` again, and check each variant against its start rule.
- **False alarms:** Take off 1 point for each correct piece of code that the candidate reports as a bug and cannot prove.
