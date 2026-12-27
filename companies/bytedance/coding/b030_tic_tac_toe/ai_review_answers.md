# b030 AI review card: answer key

Read this file only after your 30 minutes are over. The line numbers refer to the original `ai_candidate.py`. The unfixed candidate passes 26 of the 33 existing tests.

**Bug 1:** A mark on the centre cell never counts for the second diagonal (`TicTacToe._update_totals`, line 149).

- **What is wrong:** When $n$ is odd, the centre cell lies on both main diagonals. The candidate tests the second diagonal with `elif`, so it skips that test for every cell on the first diagonal. The total of the second diagonal can then reach only $n - 1$, and a win on that line is never reported. Boards with an even $n$ have no shared cell, so they work. A board with $n = 1$ also works, because its row total already reports the win.
- **Minimal input:** Use `TicTacToe(3)`. Call `move(0, 2, 2)`, `move(1, 1, 2)` and `move(2, 0, 2)`.
- **Wrong output:** The calls return `0`, `0`, `0`, and `is_over()` returns `False`.
- **Right output:** The calls return `0`, `0`, `2`, and `is_over()` returns `True`.
- **Caught by:** `TestTicTacToe.test_centre_cell_updates_both_diagonals` is the clearest test. Three other tests also fail because of this bug:
  - `TestTicTacToe.test_every_line_for_both_players`
  - `TestTicTacToe.test_random_games_match_full_scan`
  - `TestAdversarial.test_undo_after_a_draw_and_back_to_the_start`
- **Fix:**

```diff
         if row == col:
             self._main_total += step
-        elif row + col == self.n - 1:
+        if row + col == self.n - 1:
             self._anti_total += step
```

- **Why an LLM makes this mistake:** Two conditions about two diagonals look like two separate cases, and `if` with `elif` is the common shape for separate cases. The code is right for every cell except one, so a quick check on a row or a column does not show the problem.

**Bug 2:** The check for $k$ in a row misses a run when the last mark is not at its end (`wins_k_in_row`, lines 165 to 172).

- **What is wrong:** A run through the last move can extend on both sides of it. The candidate walks in eight directions and starts a new count for each one, so it never adds the two sides of the same axis. It finds a win only when one side alone, together with the last mark, holds $k$ equal marks. A move that joins two short runs is missed.
- **Minimal input:** Call `wins_k_in_row(["XXX", "   ", "   "], 0, 1, 3)`.
- **Wrong output:** `False`
- **Right output:** `True`. The same call with column 0 returns `True` even in the candidate, because that mark is at the end of the run.
- **Caught by:** `TestAdversarial.test_last_mark_joins_two_short_runs` is the clearest test. Two tests in `TestPracticeFollowUps` also fail because of this bug:
  - `test_k_in_row_cases`
  - `test_k_in_row_random`
- **Fix:** Use four axes, and keep one count for both sides of each axis.

```diff
-DIRECTIONS = ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1))
+AXES = ((0, 1), (1, 0), (1, 1), (1, -1))
```

```diff
-    for dr, dc in DIRECTIONS:
+    for dr, dc in AXES:
         run = 1
-        r, c = row + dr, col + dc
-        while run < k and 0 <= r < n and 0 <= c < n and board[r][c] == mark:
-            run += 1
-            r, c = r + dr, c + dc
+        for sign in (1, -1):
+            r, c = row + sign * dr, col + sign * dc
+            while run < k and 0 <= r < n and 0 <= c < n and board[r][c] == mark:
+                run += 1
+                r, c = r + sign * dr, c + sign * dc
         if run == k:
             return True
```

- **Why an LLM makes this mistake:** A list of eight directions is common in grid problems such as word search, where a word starts at the given cell. The model reuses that pattern here, but the last move can be anywhere in the run.

**Bug 3:** Each move searches the whole history to see whether the cell is taken (`TicTacToe.move`, line 115).

- **What is wrong:** The history is a list, and the candidate compares the new cell with every earlier move. After $m$ moves, the next move takes $O(m)$ time, and $m$ can be close to $n^2$. The docstring promises $O(1)$ time for each move, and follow-up 1 asks for a constant-time check. A whole game costs $O(n^4)$ steps where $O(n^2)$ is enough. The returned values are all correct.
- **Minimal input:** Take a game with $n = 100$ and play all 10,000 cells of a full board that has no winner. The function `draw_board(100)` in `test_solution.py` builds such a board.
- **Wrong output:** The moves make $0 + 1 + \dots + 9999 = 49{,}995{,}000$ cell comparisons. The game took about 2.1 seconds on one laptop.
- **Right output:** The moves make 10,000 set lookups. The same game took about 0.005 seconds after the fix. Both versions return the same winners.
- **Caught by:** This bug is silent: no existing test catches it. The longest game in the tests has 200 moves, and no test compares the cost of an early move with the cost of a late one.
- **Fix:** Keep a set of taken cells beside the history. Import `Set` from `typing` as well.

```diff
         self._history: List[Tuple[int, int, int]] = []
+        self._taken: Set[Tuple[int, int]] = set()
```

```diff
-        if any((r, c) == (row, col) for r, c, _ in self._history):
+        if (row, col) in self._taken:
             raise ValueError("the cell is already taken")

         self._history.append((row, col, player))
+        self._taken.add((row, col))
```

```diff
         row, col, player = self._history.pop()
+        self._taken.remove((row, col))
```

The last part matters. If `undo` does not free the cell, nobody can play there again. A single dictionary from cell to player also works, because it keeps insertion order and so it is also the history.

- **Why an LLM makes this mistake:** The model adds the history list for `undo`, and then it reuses the list for the taken check because the data is already there. The line totals really do take $O(1)$ time, so the model repeats the usual claim and does not count the cost of the check above them.

This test method catches the silent bug. Add it to `TestTicTacToe`, and add `import timeit` at the top of the test file.

```python
    def test_taken_cell_check_does_not_slow_down_with_more_moves(self):
        n = 80
        marks = draw_board(n)
        moves = [
            (r, c, 1 if marks[r][c] == "X" else 2)
            for r in range(n) for c in range(n)
        ][:-1]  # One cell stays empty, so the game is still open.

        def refused_move_time(count):
            """Best time of 50 refused repeats of the last of `count` moves."""
            game, _ = self.play(n, moves[:count])

            def repeat():
                with self.assertRaises(ValueError):
                    game.move(*moves[count - 1])

            return min(timeit.repeat(repeat, number=50, repeat=5))

        self.assertLess(refused_move_time(len(moves)), 10 * refused_move_time(10))
```

The test compares two times from the same machine, so it does not depend on the speed of that machine. In repeated measurements on one laptop, the late refusal took more than 100 times as long as the early one with the bug, and about the same time after the fix.

**Correct code that can look wrong:** Do not report these as bugs.

- `game_over` returns `True` for a full board before it looks for a winner. The function does not say who won, so the order does not matter.
- `undo` always sets the winner to 0. The class accepts no move after a win, so nobody had won before the move that it takes back.
- `move` compares the totals of both diagonals even when the cell is on neither of them. Those totals did not change, and they were not complete before.

**Scoring:** Give up to 3 points for each bug, for a total of 9. Award 1 point for naming the broken rule and the place, 1 point for a failing input with the wrong and right results, and 1 point for a correct small fix. For bug 3, a count of the steps or a timing is a valid proof.

- **8 or 9 points:** This is a strong result. You found the silent bug, and you checked the complexity claim as well as the answers.
- **5 to 7 points:** This is a passing result. You probably fixed the two bugs that the tests show, and you missed all or part of the silent one.
- **0 to 4 points:** Practice more. Start from the first failing test, reduce it to the shortest input, and trace the totals or the counts by hand.

Add 1 bonus point if you said which test was missing, namely one that compares the cost of a move early in a game with the cost of a move late in a game. Take away 1 point for each correct piece of code that you reported as a bug and could not support with a failing input.
