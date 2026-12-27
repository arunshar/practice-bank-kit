# o001 AI review answers

This file is the answer key for `ai_candidate.py`. Finish your own review before you read it. The line numbers refer to the committed version of the candidate.

**Bug 1:** `time_to_stable_state`, line 131, misses the edge case `D = 1`.

- **What is wrong:** The function always returns the last infection day plus `D`. That formula needs each infected cell to be active for at least one spread. A source with `D = 1` becomes immune on day 1, and recovery comes before the spread of that day. The source therefore never infects anybody, and the outbreak ends on day 1.
- **Minimal input:** `time_to_stable_state([[1, 0]], 1)` returns `2`. The right output is `1`.
- **Caught by:** `PartThreeTests.test_examples` catches it with `[[1, 0, 0]]` and `D = 1`, where the code returns `3` and not `1`. `SharedTests.test_random_against_brute_force` also catches it.
- **Fix:**

```diff
     if not _sources(grid):
         return 0
+    if D == 1:
+        return 1
     last_infection, _ = _spread(grid, 1, diagonal)
     return last_infection + D
```

- **Why an LLM makes this mistake:** The closed form is short, and it is correct for every `D` of at least 2. A model tends to state such a formula with confidence and to skip the smallest value of the parameter, where the order inside a day matters.

**Bug 2:** `_simulate`, lines 236 to 243, processes the two timers in the wrong order, so `outbreak_with_countdown` breaks ties the wrong way.

- **What is wrong:** The code empties the recovery queue before the death queue. When both timers of a cell end on the same day, the cell becomes immune, and the death timer then finds no infected cell. The statement says that a tie is a death. The strict form is not affected, because it never uses the death queue.
- **Minimal input:** `outbreak_with_countdown([[1]], D=1, K=0, N=1)` returns `(1, 0)`. The right output is `(1, 1)`.
- **Caught by:** `PartFourDeathTests.test_tie_between_recovery_and_death_is_a_death` catches it directly. `PartFourDeathTests.test_countdown_examples` (the case `N = 3`), `AdversarialTests.test_sources_that_end_on_day_one_never_spread` and `SharedTests.test_random_against_brute_force` also catch it.
- **Fix:** Move the loop over the death queue above the loop over the recovery queue.

```diff
+        while death_queue and death_queue[0][0] == day:
+            _, cell = death_queue.popleft()
+            if state[cell[0]][cell[1]] == INFECTED:
+                finish(cell, DEAD)
         while recovery_queue and recovery_queue[0][0] == day:
             _, cell = recovery_queue.popleft()
             if state[cell[0]][cell[1]] == INFECTED:
                 finish(cell, DEAD if cell in doomed else IMMUNE)
-        while death_queue and death_queue[0][0] == day:
-            _, cell = death_queue.popleft()
-            if state[cell[0]][cell[1]] == INFECTED:
-                finish(cell, DEAD)
```

- **Why an LLM makes this mistake:** Part 3 introduces recovery first, and the model adds death below the code that already exists. The tie rule is one short sentence in the assumptions, and both orders look equally natural in the code.

**Bug 3:** `best_single_burn`, lines 383 and 387, stops the simulation after `rows + cols + D` days.

- **What is wrong:** The bound assumes that the disease reaches every cell within `rows + cols` days. That holds on an open grid. Immune walls can force a longer path, and the outbreak then continues after the loop has stopped. Later deaths are not counted, so the total can be too low, and a wrong choice can win.
- **Minimal input:** The grid below has 3 rows and 5 columns, with `D = 2` and `K = 2`.

```python
grid = [[0, 0, 0, 0, 0],
        [0, 0, 0, 2, 0],
        [0, 0, 2, 1, 0]]
best_single_burn(grid, 2, 2)  # returns (2, None), and the right output is (3, None)
```

  The disease must walk around the wall, so it infects cell `(2, 0)` on day 9. Three cells have two infected neighbors when they are infected: `(1, 1)`, `(1, 0)` and `(2, 0)`. They die on days 9, 10 and 11. The code stops after day 10 and misses the last death. Any burn kills at least 3 cells, because a column has 3 living cells and a row has 5, so no burn still wins the tie.
- **Caught by:** silent: no existing test catches it. The random tests of part 5 use at most 3 rows and 3 columns, where no path is longer than the bound.
- **Fix:** Run until no infected cell remains. The loop always ends, because no cell is infected twice.

```diff
-    horizon = simulator.rows + simulator.cols + D
     results: list[tuple[int, Choice]] = []
     for choice, burned in [(None, ()), *simulator.lines]:
         state = simulator.advance(simulator.start, burned)
-        for _ in range(horizon - 1):
-            if not simulator.is_active(state):
-                break
+        while simulator.is_active(state):
             state = simulator.advance(state)
```

- **Why an LLM makes this mistake:** Models like to replace an open `while` loop with a bounded one, because it looks safer. The usual bound for a grid is the Manhattan distance between two corners, and the model does not check it again after immune cells enter the problem.
- **Missing test:** This method catches the bug. Add it to `PartFiveTests`.

```python
def test_single_burn_follows_a_long_path_to_the_end(self):
    # Walls make the last infection happen on day 9, which is more than rows + cols.
    grid = [[0, 0, 0, 0, 0], [0, 0, 0, 2, 0], [0, 0, 2, 1, 0]]
    self.assertEqual(best_single_burn(grid, 2, 2), (3, None))
```

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- Give 1 point for the right location and a correct explanation.
- Give 1 point for a failing input with the correct expected output.
- Give 1 point for a small and correct fix.

| Points | Reading |
|---|---|
| 8 to 9 | Strong: you found the silent bug and proved it. |
| 6 to 7 | Good: you handled both bugs that the tests catch, and perhaps part of the silent one. |
| 3 to 5 | Mixed: you relied on the test output, or you gave no proof. |
| 0 to 2 | Weak: read the assumptions in `question.md` again and repeat the card. |

Take away 1 point for each false alarm that you defend as a bug without a failing input. A strong answer also names the missing test, which is a part 5 grid with walls and a path longer than `rows + cols`.
