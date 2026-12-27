# q004 AI review answers

The candidate has three planted bugs. Two of them fail existing tests, and one is silent.

**Bug 1:** `find_matches`, the loop `for c, column in enumerate(zip(*board))` and the missing sort after it.

- **What is wrong:** The loop finds column matches one column at a time, so they come out ordered by column. The contract orders each group by start row and then by start column. The code never sorts the `"V"` group.
- **Minimal input:** `find_matches([[1, 6], [5, 6], [5, 6], [5, 2]])`
- **Wrong output:** `[(1, 0, "V", 3), (0, 1, "V", 3)]`
- **Right output:** `[(0, 1, "V", 3), (1, 0, "V", 3)]`
- **Caught by:** `MatchTests.test_positions_order_vertical_starts_by_row`. `RandomTests.test_against_brute_force` also catches it once Bug 2 is fixed. Before that, the random test stops earlier on Bug 2.
- **Fix:** Sort after the column loop, while the list holds only `"V"` matches.

```diff
     for c, column in enumerate(zip(*board)):
         for start, length in _scan_line(column):
             matches.append((start, c, "V", length))
+    matches.sort()
     for r, row in enumerate(board):
```

- **Why an LLM makes this mistake:** The scan order looks like a natural output order, and it is the right order for columns in `match_summary`. The model copies that loop into a function with a different ordering rule. The source example has only one column match, so it cannot show the error.

**Bug 2:** `crush_until_stable`, the line `if following == current:`.

- **What is wrong:** The loop stops when a round changes nothing. The contract says that a board is stable when it has no match. A tile above a gap makes the two rules differ, because the round still lets the tile fall. The fall can also create a match that the function then clears.
- **Minimal input:** `crush_until_stable([[1], [0]])`
- **Wrong output:** `[[0], [1]]`
- **Right output:** `[[1], [0]]`
- **Worse input:** `crush_until_stable([[1], [0], [1], [1]])` returns `[[0], [0], [0], [0]]`, but the right output is the given board. `crush_until_stable_in_place` handles both inputs correctly, so the two functions disagree.
- **Caught by:** `RoundTests.test_stable_keeps_a_board_without_a_match` and `RandomTests.test_against_brute_force`.
- **Fix:** Test for a match before each round.

```diff
-    while True:
-        following = _next_board(current)
-        if following == current:
-            return current
-        current = following
+    while _matched_cells(current):
+        current = _next_board(current)
+    return current
```

- **Why an LLM makes this mistake:** "Repeat until nothing changes" is a common loop pattern, and it sounds the same as "repeat until stable". The two agree on every board that has no gap under a tile, so the usual examples pass. The special case appears only in the assumptions of the question.

**Bug 3:** `_next_board`, the test `(r, c) not in matched`, where `matched` is the list from `_matched_cells`.

- **What is wrong:** A membership test on a list reads the list from the front. A board with `mn` cells can have about `mn` matched cells or more, so one round can take `O((mn)^2)` time. The module docstring promises `O(m * n)`. The returned board is still correct. The function `crush_until_stable` has the same slow step, because it calls `_next_board`.
- **Minimal input:** `crush_once([[1] * 200 for _ in range(200)])`
- **Wrong behavior:** The call took about 8 seconds on the machine that built this card. Doubling the side from 100 to 200 raised the time from about 0.5 to 8.4 seconds, which is about 16 times for 4 times as many cells.
- **Right behavior:** The same call returns the same all-zero board in about 0.01 seconds after the fix.
- **Caught by:** silent: no existing test catches it. The largest full board in the tests has 9 cells, and the 600-row board clears only three cells per round.
- **Fix:** Store the positions in a set. A boolean grid also works.

```diff
-    matched = _matched_cells(board)
+    matched = set(_matched_cells(board))
```

- **Why an LLM makes this mistake:** The helper returns a list, which is a natural type for "every cell that belongs to a match". The cost appears in another function, where `not in matched` looks the same for a list and a set. The model then states the complexity of the intended algorithm without checking the code that it wrote.

This test method catches Bug 3. It needs `import time` at the top of the test file.

```python
def test_large_full_board_is_fast(self):
    size = 200
    board = [[1] * size for _ in range(size)]
    start = time.perf_counter()
    result = crush_once(board)
    elapsed = time.perf_counter() - start
    self.assertEqual(result, [[0] * size for _ in range(size)])
    self.assertLess(elapsed, 1.0)
```

The limit of 1 second is far from both measured times, so a slower machine should not change the verdict.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **1 point:** The candidate names the function and explains what is wrong.
- **1 point:** The candidate gives a concrete input with the actual and the expected result. A timing at two sizes counts for Bug 3.
- **1 point:** The fix is small and correct, and it breaks nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The candidate found the silent bug and proved it. |
| 6 to 7 | This is a good review. The candidate usually fixed both failing tests but missed or did not prove the slow step. |
| 3 to 5 | This is a partial review. The candidate followed the test output and did not read the code against the contract. |
| 0 to 2 | The candidate should repeat the card after a fresh read of `question.md`. |

Take away 1 point for each correct piece of code that the candidate reports as a bug without a failing input. The missing tests to name are a large board with many matches and a check that `crush_until_stable` and `crush_until_stable_in_place` agree on boards with gaps.
