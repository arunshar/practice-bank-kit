# t004 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `TicTacToe._place`, lines 132 to 139, checks for a draw before it checks for a win.

- **What is wrong:** The mark that fills the board can also complete a line. The function sees that no empty cell is left, prints `Draw` and returns before it looks for the line. Assumption 1 in `question.md` says that a win on the last empty cell is a win. `LargeTicTacToe.move` uses the right order, so the two classes disagree on the same game.
- **Failing input:** Create `TicTacToe(3, 3, 3)` and play `(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 1), (2, 0), (2, 2)`. The last mark completes the main diagonal for X.
- **Wrong output:** The last call prints `Draw` and returns `-1`.
- **Right output:** The last call prints `Player 1 won` and returns `1`.
- **Caught by:** `BaseGame.test_last_cell_can_win`, `BaseGame.test_random_games_match_a_full_scan` and `ComputerPlayer.test_no_reply_after_the_human_ends_the_game`.
- **Fix:** Move the win check above the draw check.

```diff
-        if self._empty_left == 0:
-            print("Draw")
-            self.game_over = True
-            return DRAW
         if _is_winning(_reader(self.board), i, j, player, self.k):
             print(f"Player {player} won")
             self.game_over = True
             return player
+        if self._empty_left == 0:
+            print("Draw")
+            self.game_over = True
+            return DRAW
```

- **Why an LLM makes this mistake:** Both checks look like independent early exits, and the draw check is the cheaper one. A model often puts the cheap exit first and does not ask whether both conditions can hold at once.

**Bug 2:** `win_still_possible`, line 212, has an off-by-one error at the right edge of the board.

- **What is wrong:** `last_col` is already the index of the last column, but the test `0 <= pc < last_col` treats it as a length. The scan ignores the run that ends at a previous cell in the last column. Column runs in the last column and anti-diagonal runs that start there never grow, so the function can report a dead board too early.
- **Failing input:** The smallest case is `win_still_possible([[0], [0]], 2)`, which is an empty board with one column. A case on the classic board is `win_still_possible([[2, 1, 0], [1, 0, 2], [0, 2, 1]], 3)`, where only the anti-diagonal is still open.
- **Wrong output:** Both calls return `False`.
- **Right output:** Both calls return `True`.
- **Caught by:** `EarlyDraw.test_matches_brute_force`. The hand-written cases in `EarlyDraw.test_small_boards` and `EarlyDraw.test_turn_count_is_ignored` still pass.
- **Fix:** Include the last column.

```diff
-                    if pr >= 0 and 0 <= pc < last_col:
+                    if pr >= 0 and 0 <= pc <= last_col:
```

- **Why an LLM makes this mistake:** The pattern `0 <= x < cols` is very common in grid code. When the variable holds the last index and not the length, the model keeps the familiar `<` sign.

**Bug 3:** `TicTacToe._computer_turn`, lines 149 to 159, reports a block only at the `"basic"` level.

- **What is wrong:** Assumption 11 says that the program prints `AI blocks at` when the cell stops an immediate human win and does not win for the computer. The rule depends on the cell and not on the level. The candidate runs this test only in the branch for the basic player, so the random and perfect players always print `AI plays at`. The chosen cell and the returned value are still right.
- **Failing input:** Create `TicTacToe(3, 3, 3, True, "perfect")`, then call `move(0, 0)` and `move(0, 1)`. The computer takes the center first, and then it must stop the top row.
- **Wrong output:** The second call prints `AI plays at (0, 2)`.
- **Right output:** The second call prints `AI blocks at (0, 2)`.
- **Caught by:** silent: no existing test catches it. The only test that reads this line uses the basic level.
- **Fix:** Move the test out of the last branch, so that it runs for every level.

```diff
         else:
             r, c = choose_basic_cell(self.board, self.k, me, self._rng)
-            mark_at = _reader(self.board)
-            if (_is_winning(mark_at, r, c, human, self.k)
-                    and not _is_winning(mark_at, r, c, me, self.k)):
-                action = "blocks"
+        mark_at = _reader(self.board)
+        if (_is_winning(mark_at, r, c, human, self.k)
+                and not _is_winning(mark_at, r, c, me, self.k)):
+            action = "blocks"
```

- **Why an LLM makes this mistake:** The word "block" appears in the description of the basic player, so the model ties the message to that branch. When it adds the other levels later, it changes how the cell is chosen and does not check the printed text again.

This test method catches the bug at both levels. Add it to the class `ComputerPlayer` in `test_solution.py`.

```python
    def test_every_level_reports_a_block(self):
        game = TicTacToe(3, 3, 3, True, "perfect")
        quiet(game.move, 0, 0)
        _, lines = quiet(game.move, 0, 1)
        self.assertIn("AI blocks at (0, 2)", lines)

        blocks = 0
        for seed in range(200):
            game = TicTacToe(3, 3, 3, True, "random", random.Random(seed))
            quiet(game.move, 0, 0)
            if game.board[0] != [1, 0, 0]:
                continue  # the first reply already took a cell in the top row
            _, lines = quiet(game.move, 0, 1)
            if game.board[0][2] == 2:
                self.assertIn("AI blocks at (0, 2)", lines)
                blocks += 1
        self.assertGreater(blocks, 0)
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the function and the rule that it breaks.
- Give 1 point for a concrete failing input with the wrong output and the right output.
- Give 1 point for a small fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The candidate found the silent bug by comparing the code with the statement. |
| 5 to 7 | This is a solid review. The candidate probably relied on the failing tests and missed the silent bug. |
| 0 to 4 | Practice again. Read each assumption in `question.md` and look for the line of code that meets it. |

Take away 1 point for each reported problem that is not a real one, because false alarms cost the team time. A candidate who also writes a test for the silent bug has shown the most useful skill in this round.
