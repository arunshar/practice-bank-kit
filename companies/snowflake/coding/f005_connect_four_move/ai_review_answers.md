# f005 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 31 of the 41 tests. The ten failing tests come from Bugs 1 and 2, and Bug 3 is silent.

Bugs 1 and 2 can hide each other. On the board `.aaa` with the target (0, 0), Bug 2 skips the last cell, but Bug 1 wraps around the edge and finds the same pieces again. The answer is `True`, which is right by accident. Some tests therefore start to fail only after Bug 1 is fixed, and all tests pass once both bugs are fixed.

## The bugs

**Bug 1:** `_holds`, lines 39 to 42, accepts negative row and column numbers.

- **What is wrong:** The function relies on `IndexError` to detect a cell outside the board. Python raises that error only past the far end. A negative index such as `board[0][-1]` reads the last cell of the row, so lines wrap around the top and left edges. The question says that lines do not wrap and that a negative index is never read from the end.
- **Minimal input:** `can_play_win([[".", "b", "a", "a", "a"]], 0, 0, "a")`
- **Wrong output:** `True`
- **Right output:** `False`
- **Caught by:** `BaseMove.test_no_wrap_around_edges`, `BaseMove.test_diagonals_that_stop_at_the_edge`, `BaseMove.test_small_boards`, `BaseMove.test_counts_on_two_axes_do_not_add_up`, `BaseMove.test_line_does_not_turn`, `AnyLength.test_lengths`, `AnyLength.test_length_longer_than_the_board` and `RandomizedAgainstBruteForce.test_random_boards`
- **Fix:**

```diff
-    try:
-        return board[row][col] == player
-    except IndexError:
-        return False
+    return (0 <= row < len(board) and 0 <= col < len(board[0])
+            and board[row][col] == player)
```

- **Why an LLM makes this mistake:** Asking for forgiveness with `try` and `except` is a common Python style, and it looks shorter than four comparisons. The same idea is correct in languages that raise an error for a negative index.

**Bug 2:** `_completes_line`, line 55, stops the window one cell too early.

- **What is wrong:** The window must cover the steps from `-(length - 1)` to `length - 1`, with both ends included. `range` leaves out its end value, so the last step is never read. The function misses a win when the target is the first cell of the line and no further piece stands before it. With `length` 1 the range is empty, so no move ever wins.
- **Minimal input:** `can_play_win([[".", "a", "a", "a", "."]], 0, 0, "a")`
- **Wrong output:** `False`
- **Right output:** `True`
- **Second input:** `can_play_win_k([["."]], 0, 0, "a", 1)` returns `False`, and the right output is `True`.
- **Caught by:** `BaseMove.test_each_position_on_each_axis`, `AnyLength.test_length_one` and `RandomizedAgainstBruteForce.test_random_boards`. After Bug 1 is fixed, `BaseMove.test_full_board_around_the_target` and `FallingPieces.test_lands_on_the_stack` catch it too.
- **Fix:**

```diff
-        for step in range(-(length - 1), length - 1):
+        for step in range(-(length - 1), length):
```

- **Why an LLM makes this mistake:** The two bounds look symmetric, and the docstring describes a symmetric window. The model writes the closed interval from its explanation straight into a half-open `range`.

**Bug 3:** `drop_wins`, lines 124 to 127, never checks the player.

- **What is wrong:** The other public functions call `_validate`, but `drop_wins` has no row to pass, so it repeats only the board and column checks. The question says that an unknown player raises ValueError. Here an unknown player gets a normal answer. The player `"."` even wins, because the empty cells match it.
- **Minimal input:** `drop_wins([[".", ".", ".", "."]], 3, ".")`
- **Wrong output:** `True`
- **Right output:** The call raises `ValueError`.
- **Caught by:** silent: no existing test catches it. The tests for unknown players call only `can_play_win` and the two numeric functions.
- **Fix:** Row 0 exists on every board that is not empty, so it can stand in for the missing row.

```diff
-    if not board or not board[0]:
-        raise ValueError("board must not be empty")
-    if not 0 <= y < len(board[0]):
-        raise ValueError(f"column {y} is outside the board")
+    _validate(board, 0, y, player, PLAYERS)
```

- **Missing test:** Add this method to the `FallingPieces` class.

```python
    def test_unknown_player(self):
        for player in (".", "", "c", None):
            with self.subTest(player=player):
                with self.assertRaises(ValueError):
                    drop_wins(grid("...."), 3, player)
```

- **Why an LLM makes this mistake:** The shared helper does not fit the shorter signature, so the model writes the checks again by hand and drops one. The docstring still promises that invalid input raises ValueError, which makes the gap easy to overlook.

**Not a planted bug:** The window scan in `_completes_line` takes O(k) steps even when `k` is far larger than the board, while the reference walks stop at the edge. The answers are still right after the fixes, so accept this as a valid performance remark. It earns no points and loses none.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each function with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
